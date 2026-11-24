#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 split.db 的切分结果转成 morphology_qc.py 要的三张表，并调用质检。

  words.csv      词表（word / lemma_norm / rank）
  morphemes.csv  词元库（词元 / 类型 / 分析状态 / 核验备注 / 数据性质）
  analyses.csv   切分结果（word / analysis_id / parts / analysis_type / status /
                 evidence_source / evidence_note / semantic_check）

关键映射
  parts[].form       用实际词面（surface），保证 "".join(forms) == word，E02 不误报
  parts[].canonical  用词元的规范词面（去掉连字符），只有与 surface 不同才需要 relation
  parts[].relation   正字法规则（E_DROP/Y_TO_I/GEMINATE）或 VAR:表面>规范
  analysis_type      inflectional / orthographic / allomorphic / compound / synchronic /
                     not_analyzable
  semantic_check     单段（整词即词元）标 pass——没有组合就没有语义断言；
                     多段一律 not_checked——本流程确实没有做语义校验，不假装
"""
import argparse
import csv
import json
import os
import re
import sqlite3
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "split.db")
LEX = os.path.join(HERE, "out", "lexicon.db")
QC = r"\\tsclient\D\morphology_qc.py"
OUT = os.path.join(HERE, "out", "qc")

CAT = {"prefix": "prefix", "suffix": "suffix", "inflection": "inflection",
       "root": "root", "bound_root": "bound_root", "combining_form": "combining_form",
       "free_base": "free_morpheme", "free_morpheme": "free_morpheme",
       "compound_member": "compound_member", "stem": "stem"}
FREEW = ("free_base", "free_morpheme", "compound_member", "combining_form")


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def status_of(r):
    """词元库的「分析状态」——决定 E04 会不会触发"""
    if r["review_status"] == "historical":
        return "historical"
    if r["auto_match"] == 0:
        return "quarantined"
    if r["note_zh"] and "历史" in r["note_zh"]:
        return "historical"
    if r["gloss_filled"]:
        return "revised"
    return "verified"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default="min_morpheme_v03")
    ap.add_argument("--tag", default="v03")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)

    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row

    # ---------------------------------------------------------------- words
    rank = {}
    for r in csv.DictReader(open(os.path.join(HERE, "input", "candidates_50k.csv"),
                                 encoding="utf-8-sig")):
        rank[r["word"]] = r["rank"]
    words = []
    lx = sqlite3.connect(LEX)
    for wid, lemma in lx.execute("select id, lemma from words order by id"):
        words.append(dict(word=lemma, lemma_norm=lemma, rank=rank.get(lemma, "")))
    wpath = os.path.join(OUT, "words.csv")
    with open(wpath, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["word", "lemma_norm", "rank"])
        w.writeheader()
        w.writerows(words)

    # ---------------------------------------------------------------- morphemes
    inv = [dict(r) for r in db.execute("select * from %s" % a.table)]
    mpath = os.path.join(OUT, "morphemes.csv")
    with open(mpath, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["词元", "类型", "分析状态", "核验备注", "数据性质"])
        w.writeheader()
        for r in inv:
            w.writerow({"词元": r["form"], "类型": r["mtype"],
                        "分析状态": status_of(r),
                        "核验备注": (r["note_zh"] or "")[:120],
                        "数据性质": r["src"]})
    BY_ID = {r["id"]: r for r in inv}

    # ---------------------------------------------------------------- analyses
    rows = db.execute("""select id, word_id, lemma, method, n_parts, segmentation,
                                confidence, status, reason
                         from word_split order by id""").fetchall()
    parts = {}
    for p in db.execute("""select split_id, part_index, surface, morpheme_id, role,
                                  is_variant, orth_rule, gloss_zh, start_offset, end_offset
                           from split_part order by split_id, part_index"""):
        parts.setdefault(p["split_id"], []).append(dict(p))

    out = []
    for r in rows:
        ps = parts.get(r["id"], [])
        jp = []
        for p in ps:
            m = BY_ID.get(p["morpheme_id"]) if p["morpheme_id"] else None
            surf = p["surface"] or ""
            if m is None:                       # 原子段：没有词元
                jp.append({"form": surf, "canonical": surf, "category": "", "relation": ""})
                continue
            canon = norm(m["form"])
            rel = p["orth_rule"] or ("VAR:%s>%s" % (surf, canon) if norm(surf) != canon else "")
            jp.append({"form": surf, "canonical": canon,
                       "category": CAT.get(m["mtype"], m["mtype"]), "relation": rel})
        # analysis_type
        types = {BY_ID[p["morpheme_id"]]["mtype"] for p in ps
                 if p["morpheme_id"] in BY_ID}
        hist = any(BY_ID[p["morpheme_id"]]["review_status"] == "historical"
                   or "历史" in (BY_ID[p["morpheme_id"]]["note_zh"] or "")
                   for p in ps if p["morpheme_id"] in BY_ID)
        if r["method"] in ("function", "atomic"):
            atype, st = "not_analyzable", "unresolved"
        elif hist:
            # for- / dif- / twi- 这类是历史词元，只能给历史分析，不能冒充共时
            atype, st = "diachronic", "historical"
        elif r["method"] == "whole":
            atype, st = "synchronic", "supported"
        elif "inflection" in types:
            atype, st = "inflectional", "supported"
        elif any(p["orth_rule"] for p in ps):
            atype, st = "orthographic", "supported"
        elif any(p["is_variant"] for p in ps):
            atype, st = "allomorphic", "supported"
        elif len(ps) >= 2 and all(BY_ID[p["morpheme_id"]]["mtype"] in FREEW
                                  for p in ps if p["morpheme_id"] in BY_ID):
            atype, st = "compound", "supported"
        else:
            atype, st = "synchronic", "supported"
        note = "切分方式=%s；段数=%d；正字法=%s" % (
            r["method"], r["n_parts"],
            ",".join(sorted({p["orth_rule"] for p in ps if p["orth_rule"]})) or "无")
        out.append({
            "word": r["lemma"],
            "analysis_id": "S%06d" % r["id"],
            "parts": json.dumps(jp, ensure_ascii=False),
            "analysis_type": atype,
            "status": st,
            "evidence_source": "%s@split.db" % a.table,
            "evidence_note": note,
            "semantic_check": "pass" if len(ps) <= 1 else "not_checked",
            "engine_version": "split_words.py/DP-C1C8",
            "ruleset_version": a.tag,
        })
    apath = os.path.join(OUT, "analyses.csv")
    with open(apath, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    print("words %d　morphemes %d　analyses %d" % (len(words), len(inv), len(out)))
    print("写出 %s" % OUT)

    if not os.path.exists(QC):
        print("找不到质检脚本：%s" % QC)
        return

    base = [sys.executable, QC, "--words", wpath, "--morphemes", mpath,
            "--analyses", apath, "--sample-500"]

    # ① 原始口径：用脚本内置 blocklist 原样跑一遍，留作对照
    raw_out = os.path.join(HERE, "out", "qc_raw")
    cmd = base + ["--out", raw_out]
    print("\n[1/2 原始 blocklist] $ " + " ".join(cmd))
    subprocess.run(cmd, check=False)

    # ② 修正口径：blocklist 按「完整错误切分串」给出，消除词基内部子串误命中
    bl = os.path.join(HERE, "qc_blocklist_override.json")
    cmd = base + ["--out", OUT, "--blocklist", bl]
    print("\n[2/2 修正 blocklist] $ " + " ".join(cmd))
    subprocess.run(cmd, check=False)

    adjudicate(raw_out, OUT)


# ---------------------------------------------------------------- E03 复核
def seg_match(pattern, forms):
    """pattern 是否为 forms 的一段连续切片（blocklist 的原意：错误切分模式）

    morphology_qc.py 用 `bad in "+".join(forms)` 做子串判断，
    会把词基内部的字母串当成词元（fer ⊂ differ、ist ⊂ exist），
    这里按段重新判一次，用于区分「真误切」和「子串误命中」。
    """
    toks = [t for t in pattern.split("+") if t]
    if not toks:
        return False
    n = len(toks)
    return any(forms[i:i + n] == toks for i in range(len(forms) - n + 1))


def adjudicate(raw_out, fixed_out):
    """把原始口径里 E03『Known false-positive pattern』逐条按段复核"""
    rp = os.path.join(raw_out, "error_report.csv")
    if not os.path.exists(rp):
        return
    analyses = {}
    for r in csv.DictReader(open(os.path.join(OUT, "analyses.csv"), encoding="utf-8-sig")):
        try:
            analyses[r["word"]] = [str(p["form"]).lower() for p in json.loads(r["parts"])]
        except Exception:
            analyses[r["word"]] = []
    rows = []
    for e in csv.DictReader(open(rp, encoding="utf-8-sig")):
        msg = e.get("message") or ""
        if e.get("code") != "E03" or "false-positive pattern" not in msg:
            continue
        pat = msg.split("pattern:", 1)[-1].strip().lower()
        w = (e.get("word") or "").lower()
        forms = analyses.get(w, [])
        real = seg_match(pat, forms)
        rows.append({
            "word": w,
            "blocklist_pattern": pat,
            "current_parts": "+".join(forms),
            "segment_level_hit": "YES" if real else "NO",
            "verdict": "真实误切（需改切分）" if real else "子串误命中（切分正确，工具口径问题）",
        })
    p = os.path.join(OUT, "blocklist_adjudication.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["word", "blocklist_pattern", "current_parts",
                                          "segment_level_hit", "verdict"])
        w.writeheader()
        w.writerows(rows)
    real = sum(1 for r in rows if r["segment_level_hit"] == "YES")
    print("\nE03 blocklist 复核：命中 %d 条，其中真实误切 %d 条，子串误命中 %d 条"
          % (len(rows), real, len(rows) - real))
    print("写出 %s" % p)


if __name__ == "__main__":
    main()
