#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""阶段0 · 结构分析：统计 etymology_templates 的模板类型、参数形态、可拆解性"""
import json, os, re, glob
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")

AFFIX_TPL = {"prefix", "suffix", "affix", "compound", "confix", "circumfix",
             "blend", "pre", "suf"}   # pre/suf 是部分条目用的简写
BORROW_TPL = {"bor", "borrowed", "der", "derived", "inh", "inherited", "cal", "calque", "sl"}

def load_all():
    items = []
    for fn in sorted(glob.glob(os.path.join(PAGES, "English__*.jsonl"))):
        w = os.path.basename(fn)[len("English__"):-len(".jsonl")]
        for line in open(fn, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("word", "").lower() != w.lower():
                continue          # 跳过同页其它语言/变体
            items.append(d)
    return items

def analyze(d):
    """返回该词条的拆解诊断"""
    word = d["word"]
    tpls = d.get("etymology_templates") or []
    names = [t.get("name", "") for t in tpls]
    affix = [t for t in tpls if t.get("name") in AFFIX_TPL]
    borrow = [t for t in tpls if t.get("name") in BORROW_TPL]
    # allomorph 参数：alt1/alt2/alt3，或 1= 带连字符/变体
    alt_args = []
    for t in tpls:
        a = t.get("args") or {}
        for k, v in a.items():
            if k.startswith("alt") and v:
                alt_args.append((t.get("name"), k, v))
    # etymology_text 里的散文拆解："from X + Y"
    et = d.get("etymology_text") or ""
    prose_plus = bool(re.search(r"\bfrom\b[^.;]{0,80}\+", et))
    return {
        "word": word, "pos": d.get("pos"),
        "n_tpl": len(tpls), "names": names,
        "has_affix": bool(affix), "affix": affix,
        "has_borrow": bool(borrow), "borrow": borrow,
        "alts": alt_args, "prose_plus": prose_plus,
        "etym_len": len(et),
        "etym": et[:300],
    }

if __name__ == "__main__":
    items = load_all()
    print(f"载入词条 {len(items)} 条（去重后 {len(set(d['word'].lower() for d in items))} 个词）\n")

    rows = [analyze(d) for d in items]
    # 一个词可能有多个 pos，按词聚合
    byword = defaultdict(list)
    for r in rows:
        byword[r["word"].lower()].append(r)

    tpl_counter = Counter()
    for r in rows:
        for n in r["names"]:
            tpl_counter[n] += 1

    print("=== 模板名频次 Top 25 ===")
    for n, c in tpl_counter.most_common(25):
        print(f"  {n:14s} {c}")

    print("\n=== 每个词的拆解诊断 ===")
    print(f"{'word':32s} {'pos':6s} {'tpl':>3s} {'affix':6s} {'borrow':7s} {'alt':4s} {'prose+':6s} 模板")
    for w, rs in byword.items():
        r = rs[0]
        aff = ",".join(t["name"] for t in r["affix"]) or "-"
        bor = ",".join(t["name"] for t in r["borrow"]) or "-"
        print(f"{w[:32]:32s} {str(r['pos'])[:6]:6s} {r['n_tpl']:3d} {aff[:6]:6s} {bor[:7]:7s} "
              f"{len(r['alts']):4d} {str(r['prose_plus'])[:5]:6s} {','.join(r['names'][:6])}")

    # 汇总率
    n = len(byword)
    has_affix = sum(1 for rs in byword.values() if any(r["has_affix"] for r in rs))
    has_borrow = sum(1 for rs in byword.values() if any(r["has_borrow"] for r in rs))
    has_prose = sum(1 for rs in byword.values() if any(r["prose_plus"] for r in rs))
    has_alt = sum(1 for rs in byword.values() if any(r["alts"] for r in rs))
    print(f"\n=== 汇总（{n} 个词）===")
    print(f"  有 affix/compound 模板（可直接拆）: {has_affix} ({has_affix/n*100:.0f}%)")
    print(f"  只有借词模板（需回溯）          : {has_borrow} ({has_borrow/n*100:.0f}%)")
    print(f"  etymology_text 有 'from X + Y'  : {has_prose} ({has_prose/n*100:.0f}%)")
    print(f"  带 alt 变体参数                  : {has_alt} ({has_alt/n*100:.0f}%)")
