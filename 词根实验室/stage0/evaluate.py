#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 质量分层评估
核心判断：拆解的价值取决于「成分能否映射到现代英语词素」。
  A 级 英语内部构词（surf/prefix/suffix/compound）        → 直接可用
  B 级 回溯到拉丁/法语/希腊，成分可对齐现代词面            → 可用，标注语源
  C 级 回溯到中古英语/古英语（成分是现代英语已消失的形式）  → 教学价值低，降级
  D 级 含 * 重构形式（原始日耳曼/印欧）                    → 不可用
"""
import csv, re, os, sys
from collections import Counter, defaultdict
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("al", os.path.join(HERE, "align_surface.py"))
al = importlib.util.module_from_spec(spec); spec.loader.exec_module(al)

# 祖先语言的教学价值分级
HIGH_VALUE_LANG = {"Latin", "French", "Ancient Greek", "Old French", "Middle French",
                   "Italian", "Spanish", "German", "Dutch", "Old Norse"}
LOW_VALUE_LANG = {"Middle English", "Old English", "Middle Dutch", "Old Dutch",
                  "Old High German", "Middle High German", "Old Saxon"}

def hit_lang(chain):
    """从链路里取最终命中语言"""
    m = re.findall(r"([A-Z][A-Za-z\- ]+?):[^\[]*\[(HIT|atom)\]", chain)
    if m:
        return m[-1][0].strip()
    m2 = re.findall(r"([A-Z][A-Za-z\- ]+?):", chain)
    return m2[-1].strip() if m2 else ""

def split_parts(s):
    """把 'un- + believable' 拆成 [{form, role}]。
    Wiktionary 用 `-` 明确标记词缀，裸词一律是词根/词基。"""
    raw = [x.strip() for x in s.split("+") if x.strip()]
    out = []
    for f in raw:
        if f.endswith("-") and not f.startswith("-"):
            role = "prefix"
        elif f.startswith("-") and not f.endswith("-"):
            role = "suffix"
        elif f.startswith("-") and f.endswith("-"):
            role = "circumfix"
        else:
            role = "root"
        out.append({"form": f, "role": role})
    return out

def grade(r):
    """返回 (等级, 对齐结果, 备注)"""
    if r["status"] not in ("local", "ancestor") or not r["parts"]:
        return "D", None, r["status"]
    if r["has_star"] in (True, "True"):
        return "D", None, "含重构形式"
    parts = split_parts(r["parts"])
    res = al.align(parts, r["word"])
    if r["status"] == "local":
        return ("A" if res else "A-"), res, "英语内部构词"
    lang = hit_lang(r["chain"])
    if lang in LOW_VALUE_LANG:
        return "C", res, f"经由{lang}"
    if lang in HIGH_VALUE_LANG or not lang:
        return ("B" if res else "B-"), res, f"经由{lang or '未知'}"
    return "C", res, f"经由{lang}"

if __name__ == "__main__":
    IN_CSV = os.environ.get("IN_CSV", "stage0_results.csv")
    OUT_GRADED = os.environ.get("OUT_GRADED", "stage0_graded.csv")
    rows = list(csv.DictReader(open(os.path.join(HERE, IN_CSV), encoding="utf-8-sig")))
    n = len(rows)
    stats = Counter()
    lang_stats = Counter()
    by_bucket = defaultdict(Counter)
    detail = []

    for r in rows:
        g, res, note = grade(r)
        stats[g] += 1
        by_bucket[r["bucket"]][g] += 1
        if r["status"] == "ancestor":
            lang_stats[hit_lang(r["chain"])] += 1
        detail.append((r, g, res, note))

    print(f"=== 分层评估（{n} 词）===")
    label = {"A": "A 英语内部构词·对齐成功", "A-": "A- 英语内部构词·对齐失败",
             "B": "B 回溯拉丁/法语·对齐成功", "B-": "B- 回溯·对齐失败",
             "C": "C 回溯中古/古英语（低价值）", "D": "D 不可用（原子/重构/断链）"}
    for k in ("A", "A-", "B", "B-", "C", "D"):
        c = stats[k]
        print(f"  {label[k]:32s} {c:4d} ({c/n*100:5.1f}%)")

    usable = stats["A"] + stats["B"]
    print(f"\n>>> 高价值可用（A+B，能对齐词面）: {usable} ({usable/n*100:.1f}%)")
    print(f">>> 含降级（A+B+A-+B-）        : {sum(stats[k] for k in ('A','A-','B','B-'))} "
          f"({sum(stats[k] for k in ('A','A-','B','B-'))/n*100:.1f}%)")

    print("\n=== 按频段 ===")
    print(f"{'频段':10s} {'A':>4s} {'B':>4s} {'A-':>4s} {'B-':>4s} {'C':>4s} {'D':>4s} {'A+B率':>7s}")
    # 频段名随抓取范围变化（RANGE=1-3000 时是 "1-3000"），按实际出现顺序输出
    def _bk(s):
        m = re.match(r"(\d+)", s or "")
        return int(m.group(1)) if m else 10 ** 9
    for b in sorted(by_bucket, key=_bk):
        c = by_bucket[b]
        tot = sum(c.values()) or 1
        print(f"{b:10s} {c['A']:4d} {c['B']:4d} {c['A-']:4d} {c['B-']:4d} {c['C']:4d} {c['D']:4d} "
              f"{(c['A']+c['B'])/tot*100:6.1f}%")

    print("\n=== 回溯命中语言分布 ===")
    for k, c in lang_stats.most_common(12):
        tag = "高价值" if k in HIGH_VALUE_LANG else ("低价值" if k in LOW_VALUE_LANG else "其它")
        print(f"  {k or '(未知)':22s} {c:4d}  {tag}")

    # 写明细
    outp = os.path.join(HERE, OUT_GRADED)
    with open(outp, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["word", "rank", "bucket", "grade", "status", "kind", "parts",
                    "align", "note", "zh", "chain"])
        for r, g, res, note in detail:
            al_txt = ""
            if res:
                spans, notes = res
                al_txt = " | ".join(f"{r['word'][s:e]}[{s},{e})" for s, e, _t in spans)
            w.writerow([r["word"], r["rank"], r["bucket"], g, r["status"], r["kind"],
                        r["parts"], al_txt, note, r["zh"], r.get("chain", "")])
    print(f"\n明细已写入 {outp}")
