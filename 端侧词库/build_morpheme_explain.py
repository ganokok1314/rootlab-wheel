# -*- coding: utf-8 -*-
"""最小语义词元表（489 行）的词典对齐 + 语义详解生成。

    python build_morpheme_explain.py           # 用已固化的现场抓取结果，秒级重算
    python build_morpheme_explain.py --live    # 重新现场抓取（并发，结果写入缓存）

数据源
  现场：kaikki.org/dictionary/English/meaning/<a>/<ab>/<word>.jsonl
        —— Wiktionary English 词条的机器可读导出（pos / senses / etymology_text）。
        Wiktionary 官方 api.php 在本环境返回 429、隧道 502，故用同源接口。
        每条结果都留「词典来源」URL 可回溯；结果固化在 out/morpheme_live_result.json。
  本地：out/split.db :: morpheme_dict（同为 Wiktionary 数据，补词源全文）
        out/split.db :: word_split / split_part（取真实例词）

输出
  out/最小语义词元表.csv   489 行 + 来源语 / 例词 / 语义详解 / 对齐状态 …
  out/最小语义词元表.md    按类型分组的可读版
"""
import csv
import io
import json
import os
import re
import sqlite3
import sys
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"\\tsclient\D\min_morpheme_core_v0.3_cleaned.csv"
DB = os.path.join(HERE, "out", "split.db")
LIVE = os.path.join(HERE, "out", "morpheme_live_result.json")
CACHE = os.path.join(HERE, "out", "kaikki_cache.json")
OUT_CSV = os.path.join(HERE, "out", "最小语义词元表.csv")
OUT_MD = os.path.join(HERE, "out", "最小语义词元表.md")
UA = {"User-Agent": "Mozilla/5.0 (morpheme research; educational)"}

TYPE_CN = [("prefix", "前缀"), ("suffix", "后缀"), ("root", "词根"),
           ("combining_form", "组合形式"), ("compound_member", "复合成分"),
           ("free_morpheme", "自由词元")]

# 教学上最值得说的一层：古典语 > 古英语 > 中古/古法语 > 原始语
ORIGIN_RULES = [
    (r"\bLatin\b", "拉丁语"),
    (r"\bAncient Greek\b|\bKoine Greek\b|\bGreek\b", "古希腊语"),
    (r"\bOld English\b|\bAnglo-Saxon\b", "古英语"),
    (r"\bOld French\b|\bAnglo-Norman\b", "古法语"),
    (r"\bFrench\b", "法语"),
    (r"\bMiddle English\b", "中古英语"),
    (r"\bOld Norse\b", "古诺斯语"),
    (r"\bProto-Germanic\b|\bGermanic\b", "原始日耳曼语"),
    (r"\bProto-Indo-European\b", "原始印欧语"),
    (r"\bItalian\b", "意大利语"),
    (r"\bSpanish\b", "西班牙语"),
    (r"\bArabic\b", "阿拉伯语"),
]


def url_of(word):
    w = word.lower()
    return ("https://kaikki.org/dictionary/English/meaning/%s/%s/%s.jsonl"
            % (urllib.parse.quote(w[0], safe=""),
               urllib.parse.quote(w[:2], safe=""),
               urllib.parse.quote(w, safe="")))


def fetch(word):
    try:
        req = urllib.request.Request(url_of(word), headers=UA)
        with urllib.request.urlopen(req, timeout=12) as f:
            lines = f.read().decode("utf-8").strip().splitlines()
        return word, [json.loads(x) for x in lines if x.strip()]
    except Exception:
        return word, []


def query_candidates(r):
    """按优先级生成查询形；第一个命中的即为权威词条。"""
    form, canon, mt = r["form"], r["canonical"] or r["form"], r["mtype"]
    out = []
    if mt == "prefix":
        out += [canon if canon.endswith("-") else form + "-", form]
    elif mt in ("suffix", "inflection"):
        out += [canon if canon.startswith("-") else "-" + form, form]
    elif mt == "combining_form":
        out += [x.strip() for x in canon.replace("/", "|").split("|") if "-" in x]
        out += [form + "-", "-" + form, form]
    else:
        out += [form, "-" + form + "-", form + "-", "-" + form]
    seen, uniq = set(), []
    for w in out:
        w = w.strip()
        if w and w not in seen:
            seen.add(w)
            uniq.append(w)
    return uniq


def origin_of(ety_text):
    t = ety_text or ""
    # kaikki 常先给 "Etymology tree"（列出祖语，含 Latin/PIE），再给一句
    # From/Inherited from/Borrowed from 散文。只认散文句，否则 -er 会被误判拉丁语。
    if t.startswith("Etymology tree"):
        m = re.search(r"(?m)^(?:Inherited from|Borrowed from|Learned borrowing from|From)\b.*", t)
        t = m.group(0) if m else ""
    # 旁证（同源词、「通常认为借自…」）不是来源语
    t = re.split(r"\b(?:Cognate|Doublet|Related|Compare|See also|whence|"
                 r"usually thought|alternate theory|Reinforced by)\b", t)[0]
    for pat, cn in ORIGIN_RULES:
        if re.search(pat, t):
            return cn
    return ""


def condense_zh(zh, limit=18):
    """把长释义压成不截断词组的短串，去掉「名词后缀：」这类角色标签。"""
    parts = [p.strip() for p in re.split(r"[；;，,、]", zh or "") if p.strip()]
    parts = [re.sub(r"[（(].*?[)）]", "", p).strip() for p in parts]
    parts = [re.sub(r"^(?:名词|动词|形容词|副词|亦作|也可作)?[^：:]{0,6}后缀[：:]", "", p).strip()
             for p in parts]
    parts = [p for p in parts if p]
    out = []
    for p in parts:
        if len(p) > limit:
            p = p[:limit]
        if out and len("、".join(out + [p])) > limit:
            break
        out.append(p)
    return "、".join(out) if out else (zh or "")[:limit]


# ------------------------------------------------------------------ 现场抓取
def run_live(rows):
    cands = {r["id"]: query_candidates(r) for r in rows}
    words = sorted({w for v in cands.values() for w in v})
    cache = json.load(io.open(CACHE, encoding="utf-8")) if os.path.exists(CACHE) else {}
    todo = [w for w in words if w not in cache]
    print("待查词条形 %d，缓存 %d，本次现场抓取 %d…" % (len(words), len(cache), len(todo)))
    if todo:
        done = 0
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(fetch, w): w for w in todo}
            for fu in as_completed(futs):
                w, data = fu.result()
                cache[w] = data       # 空表也缓存，404 不重复打
                done += 1
                if done % 200 == 0:
                    print("  进度 %d/%d" % (done, len(todo)), flush=True)
        json.dump(cache, io.open(CACHE, "w", encoding="utf-8"),
                  ensure_ascii=False, separators=(",", ":"))

    result = []
    for r in rows:
        hit, data, poses, glosses, ety = "", [], [], [], ""
        for w in cands[r["id"]]:
            if cache.get(w):
                hit, data = w, cache[w]
                break
        primary = [d for d in data if d.get("etymology_number") in (None, 1, "1")] or data[:1]
        for d in primary:
            if d.get("pos"):
                poses.append(d["pos"])
            for s in d.get("senses", []):
                for g in s.get("glosses", []):
                    g = " ".join(g.split())
                    if g and g not in glosses:
                        glosses.append(g)
            if d.get("etymology_text") and not ety:
                ety = d["etymology_text"]
        want = r["mtype"]
        strict = want in ("prefix", "suffix", "inflection")
        pos_ok = (not strict) or (not poses) or any(want in p for p in poses)
        if not data:
            align = "词典未收录"
        elif not pos_ok and hit != (r["canonical"] or r["form"]):
            align = "词典未收录"      # 退化成裸形撞上了另一个同形词
        elif not pos_ok:
            align = "词性不一致"
        elif len(glosses) > 3:
            align = "词典多义"
        else:
            align = "一致"
        result.append(dict(
            id=r["id"], 词典查询形=hit, 词典来源=url_of(hit) if hit else "",
            对齐状态=align, 词典义项数=str(len(glosses)),
            词典核心义_英=" || ".join(glosses[:2])[:160],
            etymology_text=ety))
    json.dump(result, io.open(LIVE, "w", encoding="utf-8"), ensure_ascii=False)
    print("现场结果固化：%s（命中 %d/%d）"
          % (LIVE, sum(1 for x in result if x["词典查询形"]), len(rows)))
    return {x["id"]: x for x in result}


# ------------------------------------------------------------------ 主流程
def main():
    rows = list(csv.DictReader(io.open(SRC, encoding="utf-8-sig")))
    print("核定表 %d 行" % len(rows))

    if "--live" in sys.argv or not os.path.exists(LIVE):
        live = run_live(rows)
    else:
        live = {x["id"]: x for x in json.load(io.open(LIVE, encoding="utf-8"))}
        print("读取现场抓取结果 %s（%d 条）" % (LIVE, len(live)))

    db = sqlite3.connect(DB)
    for r in rows:
        lj = live.get(r["id"], {})
        # 词源全文优先用本地 Wiktionary 缓存（更完整），现场结果兜底
        ety = db.execute("select etymology_text from morpheme_dict where morpheme_id=?",
                         (r["id"],)).fetchone()
        ety = (ety[0] if ety and ety[0] else "") or lj.get("etymology_text", "")
        origin = origin_of(ety)
        canon = r["canonical"] or r["form"]
        zh = condense_zh(" ".join((r["gloss_zh"] or "").split()))

        examples = [x[0] for x in db.execute("""
            select w.lemma from split_part p join word_split w on w.id=p.split_id
             where p.morpheme_id=? and w.method='rule'
             order by w.word_id limit 4""", (r["id"],))]
        ex_words = [w for w in examples if w.lower() != r["form"].lower()][:2]

        head = ("%s 源自%s，表「%s」" % (canon, origin, zh)) if origin \
            else ("%s 表「%s」" % (canon, zh))
        text = head + ("；如 %s" % "、".join(ex_words) if ex_words else "")
        if len(text) > 50:
            text = head
        if len(text) > 50:
            short = condense_zh(r["gloss_zh"] or "", 10)
            text = ("%s 源自%s，表「%s」" % (canon, origin, short)) if origin \
                else ("%s 表「%s」" % (canon, short))
        if len(text) > 50:
            text = text[:49]

        r["来源语"] = origin or "未详"
        r["例词"] = "、".join(ex_words)
        r["语义详解"] = text
        r["词典查询形"] = lj.get("词典查询形", "")
        r["词典来源"] = lj.get("词典来源", "")
        r["对齐状态"] = lj.get("对齐状态", "未对齐")
        r["词典义项数"] = lj.get("词典义项数", "")
        r["词典核心义(英)"] = lj.get("词典核心义_英") or lj.get("词典核心义(英)", "")

    cols = ["id", "form", "canonical", "mtype", "slot", "gloss_zh", "n_word",
            "review_status", "来源语", "例词", "语义详解", "对齐状态",
            "词典义项数", "词典核心义(英)", "词典查询形", "词典来源"]
    with io.open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    buf = io.StringIO()
    buf.write("# 最小语义词元表（v0.3 核定版）· 词典对齐 + 语义详解\n\n")
    buf.write("489 行逐条现场核对 Wiktionary 词典数据（kaikki.org 同源接口，"
              "每行留「词典来源」URL）。新增「语义详解」字段，每条 <50 字。\n\n")
    buf.write("口径说明：\n\n"
              "- 现场接口负责「词条是否命中／义项数／词性判定」；词源全文取自本地 "
              "Wiktionary 缓存（同一数据源），用于判定来源语。\n"
              "- 来源语只认词源散文句里的传承链（From / Inherited from / Borrowed from），"
              "旁证（同源词、偶合词、「通常认为借自…」）不算；判不出记「未详」，不臆测。\n"
              "- 同形异源（如 `in-`、`un-`）取词典第一段词源，需人工复核。\n"
              "- 核定表 489 行但只有 488 个唯一 id（`MIN:prefix:milli` 重复出现两次），"
              "这两行共用同一条词典结果。\n\n")
    buf.write("| 类型 | 条数 |\n|---|---:|\n")
    for k, cn in TYPE_CN:
        buf.write("| %s | %d |\n" % (cn, sum(1 for r in rows if r["mtype"] == k)))
    buf.write("| **合计** | **%d** |\n\n" % len(rows))
    buf.write("| 对齐 | 条数 | 含义 |\n|---|---:|---|\n")
    ac = Counter(r["对齐状态"].split("／")[0] for r in rows)
    desc = {"一致": "词典收录，词性与义项吻合", "词典多义": "词典义项多于本表，可补义",
            "词典未收录": "Wiktionary 无该词形（多为拉丁/希腊黏着词根）",
            "词性不一致": "词典同形词属另一词性，需人工复核"}
    for k, n in ac.most_common():
        buf.write("| %s | %d | %s |\n" % (k, n, desc.get(k, "")))
    buf.write("\n")
    for k, cn in TYPE_CN:
        sub = [r for r in rows if r["mtype"] == k]
        sub.sort(key=lambda r: (-(int(r["n_word"]) if r["n_word"].isdigit() else -1), r["form"]))
        buf.write("## %s（%d 条）\n\n" % (cn, len(sub)))
        buf.write("| # | 形 | 原释义 | 语义详解（<50字） | 对齐 |\n|---:|---|---|---|---|\n")
        for i, r in enumerate(sub, 1):
            clean = lambda s: (s or "").replace("|", "／").strip()
            buf.write("| %d | `%s` | %s | %s | %s |\n" % (
                i, clean(r["canonical"] or r["form"]), clean(r["gloss_zh"]),
                clean(r["语义详解"]), clean(r["对齐状态"])))
        buf.write("\n")
    io.open(OUT_MD, "w", encoding="utf-8").write(buf.getvalue())

    print("对齐:", dict(ac))
    print("来源语:", dict(Counter(r["来源语"] for r in rows)))
    print("语义详解 超50字 %d / 空义 %d / 无例词 %d"
          % (sum(1 for r in rows if len(r["语义详解"]) > 50),
             sum(1 for r in rows if "「」" in r["语义详解"]),
             sum(1 for r in rows if not r["例词"])))
    print("写出", OUT_CSV)
    print("写出", OUT_MD)


if __name__ == "__main__":
    main()
