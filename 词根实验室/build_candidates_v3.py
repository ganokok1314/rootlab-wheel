#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
候选表 v3：ECDICT 语义过滤 + wordfreq 现代使用度排序

为什么换排序依据
----------------
v1 用 ECDICT 的 frq/bnc（COCA + BNC 词频顺序）。问题是这两个语料库
只收录了 48,101 个词，按 50% 可拆率最多做出 2.2 万可拆词，够不到 3 万。

wordfreq 覆盖 10.5 万个有释义的非屈折词形，但它的 zipf 值掺了 Wikipedia
和字幕语料，专名（zod / zanuck）、缩写（xlviii）能拿到 2.4 的高分，
不能单独当排序依据。

所以这里两个信号叠用：
  ① ECDICT 释义过滤 —— 挡掉专名、地名、缩写、专业术语、废弃词
  ② wordfreq zipf  —— 确认这个词在现代英语里真的在用，并给出相对名次

输出 candidates_v3.csv，rank 按 zipf 降序重新编号。
与已有抓取结果按 word 对齐，已抓过的词不需要重抓。
"""
import csv, re, os, json
from wordfreq import zipf_frequency

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
csv.field_size_limit(10 * 1024 * 1024)

WORD_RE = re.compile(r"^[a-z]{3,18}$")
# 专名/地名/品牌/网站：ECDICT 释义里会带这些标记，有的用半角括号
NOISE_ZH = re.compile(
    r"[（(][^）)]{0,12}(名|姓|人名|地名)[）)]|人名|地名|姓氏|城市名|国名|州名|郡名|"
    r"商标|品牌|网站|公司名|集团|译名|河|山脉|岛屿|半岛|海峡|首都|省份"
)
ABBR_ZH = re.compile(r"^\s*abbr\.|缩写|简称|协会|联盟|公司|大学|研究所|基金会|集团|有限公司")
DOMAIN_ZH = re.compile(r"[\[【]\s*(化|医|药|法|计|农|机|生|数|物|经|矿|冶|纺|印|电|航海|军|体|音|美|建|测|气|地|天|动|植|微|遗|心|哲|逻|语|修|诗|神|圣|律|商|财|会|统|管|营|广|教|船|航|渔|猎|烹|纺|宗|史)\s*[\]】]")
# 只认「首行去掉词性前缀后直接以专业标记开头」的才算专业词。
# ECDICT 的释义常把专业义项附在通用义项后面（receive: "vt. 收到…\n[计] 接收"），
# 整段匹配会把 receive / democratic / abacus 这类常用词全部误杀。
DOMAIN_HEAD = re.compile(r"^[\[【]\s*(化|医|药|法|计|农|机|生|数|物|经|矿|冶|纺|印|电|航海|军|体|音|美|建|测|气|地|天|动|植|微|遗|心|哲|逻|语|修|诗|神|圣|律|商|财|会|统|管|营|广|教|船|航|渔|猎|烹|纺|宗|史)\s*[\]】]")
POS_HEAD = re.compile(r"^\s*(?:[a-z]+\.\s*)+")
ARCHAIC_ZH = re.compile(r"古语|废语|罕用|生僻|废弃|旧时|方言|俚语")
# 屈折形式漏网的：ECDICT 的 exchange 字段没标，但释义自己写着「的复数/的过去式」
INFLECT_ZH = re.compile(r"的复数|的过去式|的过去分词|的第三人称单数|的比较级|的最高级|的现在分词")
CONS4 = re.compile(r"[bcdfghjklmnpqrstvwxz]{4,}")
REPEAT3 = re.compile(r"(.)\1\1")
CJK_OK = re.compile(r"[\u4e00-\u9fa5]")

# 功能词与口语缩写：wordfreq 里 zipf 很高，但不是学习词条
STOPWORD = {
    "the", "a", "an", "and", "or", "but", "if", "of", "at", "by", "for", "with",
    "about", "against", "between", "into", "through", "during", "before", "after",
    "above", "below", "to", "from", "up", "down", "in", "out", "on", "off", "over",
    "under", "again", "further", "then", "once", "here", "there", "when", "where",
    "why", "how", "all", "any", "both", "each", "few", "more", "most", "other",
    "some", "such", "no", "nor", "not", "only", "own", "same", "so", "than",
    "too", "very", "can", "will", "just", "should", "now", "am", "is", "are",
    "was", "were", "be", "been", "being", "have", "has", "had", "having", "do",
    "does", "did", "doing", "would", "could", "ought", "i", "you", "he", "she",
    "it", "we", "they", "them", "his", "her", "its", "our", "their", "this",
    "that", "these", "those", "what", "which", "who", "whom", "whose", "as",
    "until", "while", "because", "though", "although", "unless", "since",
    "wanna", "gonna", "gotta", "lemme", "gimme", "kinda", "sorta", "outta",
    "dunno", "cannot", "yes", "yeah", "okay", "hmm", "uh", "um", "oh", "ah",
}


def main():
    MIN_ZIPF = float(os.environ.get("MIN_ZIPF", "1.5"))
    rows = []
    dropped = {"屈折": 0, "无释义": 0, "专名": 0, "缩写": 0, "专业术语": 0,
               "废弃/方言": 0, "异常拼写": 0, "功能词": 0, "屈折释义": 0,
               "zipf=0": 0, "低于阈值": 0}

    for r in csv.DictReader(open(os.path.join(DATA, "ecdict.csv"), encoding="utf-8")):
        w = r["word"]
        if not WORD_RE.match(w):
            continue
        # exchange 里的 `0:原型` 只在本词不是原型时才算屈折形式。
        # become 的 exchange 是 `p:became/d:become/0:become/1:d` —— 它既是过去分词
        # 又是原型，`0:become` 指回自己，不该当屈折形式排除；
        # went 的 `0:go` 指回别的词，才是真正的屈折形式。
        ex = r.get("exchange") or ""
        if "0:" in ex:
            proto = ex.split("0:")[1].split("/")[0].strip()
            if proto and proto != w:
                dropped["屈折"] += 1
                continue
        if w in STOPWORD:
            dropped["功能词"] += 1
            continue
        zh = (r.get("translation") or "").strip()
        if len(zh) < 4 or not CJK_OK.search(zh):
            dropped["无释义"] += 1
            continue
        if INFLECT_ZH.search(zh):
            dropped["屈折释义"] += 1
            continue
        if NOISE_ZH.search(zh):
            dropped["专名"] += 1
            continue
        if ABBR_ZH.search(zh):
            dropped["缩写"] += 1
            continue
        head = POS_HEAD.sub("", zh.split("\n")[0]).strip()
        if DOMAIN_HEAD.match(head):
            dropped["专业术语"] += 1
            continue
        if ARCHAIC_ZH.search(zh):
            dropped["废弃/方言"] += 1
            continue
        if CONS4.search(w) or REPEAT3.search(w):
            dropped["异常拼写"] += 1
            continue
        z = zipf_frequency(w, "en")
        if z <= 0:
            dropped["zipf=0"] += 1
            continue
        if z < MIN_ZIPF:
            dropped["低于阈值"] += 1
            continue
        rk = [int(x) for x in (r.get("frq") or "0", r.get("bnc") or "0")
              if x.isdigit() and int(x) > 0]
        rows.append({
            "word": w, "zipf": round(z, 3), "coca": min(rk) if rk else 0,
            "pos": r.get("pos") or "", "zh": zh[:60].replace("\n", " "),
        })

    rows.sort(key=lambda x: (-x["zipf"], x["word"]))
    for i, x in enumerate(rows, 1):
        x["rank"] = i
        x["rank_src"] = "coca" if x["coca"] else "wordfreq"

    dst = os.path.join(OUT, "candidates_v3.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=["word", "rank", "pos", "zh",
                                           "zipf", "coca", "rank_src"])
        wr.writeheader()
        wr.writerows(rows)

    print(f"通过全部过滤 {len(rows):,} 词（MIN_ZIPF={MIN_ZIPF}）")
    print(f"丢弃：{dropped}")
    n_coca = sum(1 for x in rows if x["coca"])
    print(f"其中带 COCA 排名 {n_coca:,} / 仅 wordfreq {len(rows)-n_coca:,}")
    print(f"\n已写入 {dst}")

    print("\n按 zipf 排名抽样（每 1 万一个点）：")
    for pos in (1, 5000, 15000, 30000, 45000, 60000, 75000):
        if pos <= len(rows):
            x = rows[pos - 1]
            print(f"  #{pos:<6d} {x['word']:18s} zipf={x['zipf']:.2f}  {x['zh'][:30]}")

    # 与已有抓取结果的重合度：决定还要抓多少
    seen = set()
    for fn in os.listdir(os.path.join(HERE, "stage0")):
        if fn.startswith("stage0_results_") and fn.endswith(".csv"):
            for r in csv.DictReader(open(os.path.join(HERE, "stage0", fn), encoding="utf-8-sig")):
                seen.add(r["word"])
    have = sum(1 for x in rows if x["word"] in seen)
    print(f"\n已抓取过 {len(seen):,} 词，其中在本表里 {have:,}，还需新抓 {len(rows)-have:,}")


if __name__ == "__main__":
    main()
