#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
扩展包补位 v2：只收「高频词元派生 + 通用语义」的无词频词

v1 的问题：按派生词数量排序，把 man / son 这类词元的废弃派生词
（abman / sonly / preman）排到了最前面。数量多不等于有用。

v2 加了四道闸：
  1. 词元必须是**有 COCA 排名且排名 < 20000** 的高频词 —— 生僻词元的派生词一律不要
  2. 释义不得带专业领域标记（[化] [医] [法] [计] [农] [机] [生] …）
  3. 释义不得是「古语 / 废语 / 罕用」类标注
  4. 词形必须是规范英语拼写（3 连重复字母、4 个以上连续辅音都不收）

排序依据 = 词元的 COCA 排名（越常用越先出），再按词形长度。
输出单独文件，前端作为「扩展包」按需加载，不污染有词频依据的主库。
"""
import csv, re, os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
S0 = os.path.join(HERE, "stage0")
csv.field_size_limit(10 * 1024 * 1024)

WORD_RE = re.compile(r"^[a-z]{4,16}$")
NOISE_ZH = re.compile(r"[（(][^）)]{0,10}名[）)]|人名|地名|姓氏|城市名|国名|州名|郡名|商标")
ABBR_ZH = re.compile(r"^\s*abbr\.|缩写|简称|协会|联盟|公司|大学|研究所|基金会|集团")
DOMAIN_ZH = re.compile(r"[\[【]\s*(化|医|药|法|计|农|机|生|数|物|经|矿|冶|纺|印|电|航海|军|体|音|美|建|测|气|地|天|动|植|微|遗|心|哲|逻|语|修|诗|神|圣|律|商|财|会|统|管|营|广|教)\s*[\]】]")
ARCHAIC_ZH = re.compile(r"古语|废语|罕用|生僻|废弃|旧时|方言")
CONS4 = re.compile(r"[bcdfghjklmnpqrstvwxz]{4,}")

DERIV_SUF = sorted({
    "ization", "isation", "ational", "ability", "ibility", "ically", "ations",
    "ation", "ition", "ution", "ement", "ments", "lessly",
    "ingly", "ously", "ively", "fully", "ality", "ility", "ivity", "ous",
    "ive", "ity", "ism", "ist", "ize", "ise", "ify", "ment", "ance", "ence",
    "ant", "ent", "ary", "ory", "ial", "ual", "ic", "al", "ful",
    "less", "able", "ible", "er", "or", "ly", "ness", "ship", "hood",
    "ward", "wise", "en", "ed", "ing",
}, key=len, reverse=True)

DERIV_PREF = sorted({
    "counter", "inter", "trans", "super", "under", "over", "anti", "auto",
    "extra", "hyper", "infra", "intra", "macro", "micro", "multi", "non",
    "post", "pre", "pro", "semi", "sub", "tele", "ultra", "un", "re", "de",
    "dis", "in", "im", "il", "ir", "en", "em", "be", "co", "con", "com",
    "ex", "ef", "ob", "oc", "of", "op", "per", "ad", "ac", "af", "ag",
    "al", "an", "ap", "ar", "as", "at", "ab", "abs", "circum", "contra",
}, key=len, reverse=True)


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def load_ranked_words():
    """已入库词 + 它们的 COCA 排名（只有 rank<20000 的才当高频词元用）"""
    ranked = {}
    for fn in sorted(os.listdir(S0)):
        if not fn.startswith("stage0_graded_") or not fn.endswith(".csv"):
            continue
        for r in csv.DictReader(open(os.path.join(S0, fn), encoding="utf-8-sig")):
            if r.get("grade") not in ("A", "B", "A-", "B-"):
                continue
            try:
                rk = int(r["rank"] or 0)
            except ValueError:
                continue
            if rk > 0:
                ranked.setdefault(r["word"], rk)
    return ranked


def load_pool(ranked):
    out = {}
    for r in csv.DictReader(open(os.path.join(DATA, "ecdict.csv"), encoding="utf-8")):
        w = r["word"]
        if not WORD_RE.match(w) or w in ranked:
            continue
        rk = [int(x) for x in (r.get("frq") or "0", r.get("bnc") or "0")
              if x.isdigit() and int(x) > 0]
        if rk:
            continue
        if "0:" in (r.get("exchange") or ""):
            continue
        zh = (r.get("translation") or "").strip()
        if len(zh) < 4:
            continue
        if NOISE_ZH.search(zh) or ABBR_ZH.search(zh):
            continue
        if DOMAIN_ZH.search(zh) or ARCHAIC_ZH.search(zh):
            continue
        if CONS4.search(w) or re.search(r"(.)\1\1", w):
            continue
        out[w] = zh[:60]
    return out


def derive(w, ranked, limit=20000):
    """返回 (词元, 词元排名, 切分说明)"""
    for s in DERIV_SUF:
        if not w.endswith(s) or len(w) - len(s) < 4:
            continue
        base = w[: -len(s)]
        alts = [base]
        if base.endswith("i"):
            alts.append(base[:-1] + "y")
        if base.endswith("e"):
            alts.append(base[:-1])
        alts.append(base + "e")
        for alt in alts:
            if alt and alt in ranked and ranked[alt] < limit:
                return alt, ranked[alt], f"{alt}+-{s}"
    for p in DERIV_PREF:
        if not w.startswith(p) or len(w) - len(p) < 4:
            continue
        base = w[len(p):]
        if base in ranked and ranked[base] < limit:
            return base, ranked[base], f"{p}-+{base}"
    for p in DERIV_PREF:
        if not w.startswith(p) or len(w) - len(p) < 5:
            continue
        rest = w[len(p):]
        for s in DERIV_SUF:
            if not rest.endswith(s) or len(rest) - len(s) < 4:
                continue
            mid = rest[: len(rest) - len(s)]
            if mid in ranked and ranked[mid] < limit:
                return mid, ranked[mid], f"{p}-+{mid}+-{s}"
    return None


def main():
    ranked = load_ranked_words()
    print(f"已入库（A/B 级）{len(ranked):,}")
    pool = load_pool(ranked)
    print(f"通过形式与语义过滤的词池 {len(pool):,}")

    hits = []
    for w, zh in pool.items():
        r = derive(w, ranked)
        if r:
            hits.append((w, zh, r[0], r[1], r[2]))
    print(f"能由高频词元派生 {len(hits):,}")

    fam = Counter(h[2] for h in hits)
    hits.sort(key=lambda x: (x[3], len(x[0]), x[0]))

    out = os.path.join(HERE, "out", "candidates_derived.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=["word", "rank", "pos", "syllables",
                                           "zh", "root", "split", "is_base", "rank_src"])
        wr.writeheader()
        for i, (w, zh, key, krk, how) in enumerate(hits, 1):
            wr.writerow({"word": w, "rank": 200000 + i, "pos": "", "syllables": "",
                         "zh": zh, "root": key, "split": how, "is_base": "",
                         "rank_src": "derived"})
    print(f"\n已写入 {out}")
    print("\n派生最多的高频词元：")
    for k, c in fam.most_common(12):
        print(f"  {k:14s} COCA#{ranked.get(k,0):<7d} {c:3d} 个")
    print("\n补位样例（按词元常用度排序）：")
    for w, zh, key, krk, how in hits[:20]:
        print(f"  {w:18s} {how:24s} {zh[:26]}")


if __name__ == "__main__":
    main()
