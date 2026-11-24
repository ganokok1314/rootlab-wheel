#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
未拆解词条归因分析

问题：lexicon.db 里 has_analysis=0 的 6,085 条，为什么没有拆解？
做法：把它们和上游阶段 0.5 的分级结果（grade / status / kind / chain）对上，
      再复算产品层过滤规则，得到每一条的真实原因。
"""
import csv, os, re, sys, json, sqlite3, collections

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
S0 = os.path.join(LAB, "词根实验室", "stage0")
DB = os.path.join(HERE, "out", "lexicon.db")

# ---- 上游分级 ----
G = {}
for fn in ("stage0_graded_base.csv", "stage0_graded_mid.csv", "stage0_graded_hi.csv"):
    for r in csv.DictReader(open(os.path.join(S0, fn), encoding="utf-8-sig")):
        G.setdefault(r["word"], r)

# ---- 词条 POS / 频段 ----
POS, RANK = {}, {}
for r in csv.DictReader(open(os.path.join(HERE, "input", "candidates_50k.csv"),
                             encoding="utf-8-sig")):
    POS[r["word"]] = (r["pos"] or "").strip()
    try:
        RANK[r["word"]] = int(r["rank"] or 0)
    except ValueError:
        RANK[r["word"]] = 0

conn = sqlite3.connect(DB)
UN = [r[0] for r in conn.execute("select lemma from words where has_analysis=0")]
N = len(UN)

def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())

# ---- 复算产品层过滤 ----
FUNC_POS = {"prep.", "prep", "pron.", "pron", "conj.", "conj", "art.", "art",
            "det.", "det", "aux.", "aux", "int.", "int", "abbr.", "num."}
LAT_INFL = {"tus", "tum", "tis", "ntis", "ans", "ens", "ius", "ia", "ii",
            "ae", "onis", "atus", "itus", "io", "eo", "us", "um"}

def parse_parts(s):
    out = []
    for x in (s or "").split("+"):
        x = x.strip()
        if not x:
            continue
        if x.endswith("-") and not x.startswith("-"):
            role = "prefix"
        elif x.startswith("-") and not x.endswith("-"):
            role = "suffix"
        elif x.startswith("-") and x.endswith("-"):
            role = "circumfix"
        else:
            role = "root"
        out.append({"form": x, "role": role})
    return out

def drop_reason(word, parts, pos):
    """复刻 build_data.py::is_product_worthy，返回丢弃原因或 None"""
    if pos in FUNC_POS:
        return "功能词"
    if len(word) <= 3:
        return "过短"
    for x in parts:
        b = norm(x["form"])
        if len(b) <= 1 and x["role"] != "prefix":
            return "单字母成分"
    for x in parts:
        if x["role"] != "root" and norm(x["form"]) in LAT_INFL:
            return "拉丁屈折词尾"
    return None

# ---- 归类 ----
def classify(w):
    r = G.get(w)
    if r is None:
        return "无上游记录", ""
    gr, st = r["grade"], r["status"]
    parts = parse_parts(r["parts"])
    if gr in ("A", "B"):
        why = drop_reason(w, parts, POS.get(w, ""))
        if why:
            return "可拆但被产品规则挡掉", why
        if len(parts) < 2:
            return "可拆但被产品规则挡掉", "段数不足"
        return "可拆但被产品规则挡掉", "对齐/区间失败"
    if gr == "D":
        if st == "atom":
            return "原子词（共时不可再分）", ""
        if st == "deadend":
            tail = re.findall(r"\[([a-z\-0-9]+)\]$", r["chain"] or "")
            t = tail[0] if tail else "nochain"
            return "断链（上游拿不到词源）", t
        if st == "ancestor":
            star = "*" in (r["parts"] or "")
            return "回溯到重构/古语（教学价值低）", "含*重构" if star else "无重构标记"
        return "回溯到重构/古语（教学价值低）", st
    if gr in ("A-", "B-"):
        return "有拆解但词面无法对齐", gr
    if gr == "C":
        return "回溯中古/古英语（教学价值低）", ""
    return "其他", gr

rows = []
for w in UN:
    cat, sub = classify(w)
    rows.append(dict(word=w, rank=RANK.get(w, 0), pos=POS.get(w, ""),
                     grade=(G.get(w) or {}).get("grade", ""),
                     status=(G.get(w) or {}).get("status", ""),
                     parts=(G.get(w) or {}).get("parts", ""),
                     chain=(G.get(w) or {}).get("chain", ""),
                     cat=cat, sub=sub))

def pct(n):
    return f"{n/N*100:.1f}%"

print(f"未拆解 {N} 条\n")
print("== 一级原因 ==")
for k, v in collections.Counter(r["cat"] for r in rows).most_common():
    print(f"{k:26s} {v:5d}  {pct(v)}")

print("\n== 二级原因 ==")
for k, v in collections.Counter((r["cat"], r["sub"]) for r in rows).most_common():
    print(f"{k[0]:26s} {k[1]:12s} {v:5d}  {pct(v)}")

print("\n== 频段 × 原因 ==")
def band(w):
    k = RANK.get(w, 0)
    return "1-3k" if k <= 3000 else ("3-10k" if k <= 10000 else "10-20k")
for b in ("1-3k", "3-10k", "10-20k"):
    sub = [r for r in rows if band(r["word"]) == b]
    print(f"\n{b} 共 {len(sub)}")
    for k, v in collections.Counter(r["cat"] for r in sub).most_common():
        print(f"   {k:26s} {v:5d}  {v/len(sub)*100:.1f}%")

print("\n== 样本 ==")
by = collections.defaultdict(list)
for r in rows:
    by[(r["cat"], r["sub"])].append(r["word"])
for k, ws in sorted(by.items(), key=lambda x: -len(x[1])):
    print(f"{k[0]}/{k[1]} ({len(ws)}): {', '.join(ws[:14])}")

json.dump(rows, open(os.path.join(HERE, "out", "unanalyzed_reasons.json"), "w",
                     encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n写出 out/unanalyzed_reasons.json")
