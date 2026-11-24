#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""核对：用户给出的 69 条「最小含义词元」是否已在 min_morpheme 库存中。

对每条按 4 种方式查：
  1) form 精确匹配
  2) canonical 精确匹配（去连字符/斜杠）
  3) variants 字段包含
  4) 词表里是否存在该词（判断是自由词还是词根）
输出 out/root_coverage.csv + 控制台摘要。
"""
import csv
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "out", "split.db")
LEX = os.path.join(BASE, "out", "lexicon.db")
OUT = os.path.join(BASE, "out", "root_coverage.csv")

# (canonical, [variants], role, gloss_zh, gloss_en)
ROWS = [
    ("sist", [], "bound_root", "站立；使站立；安置", "to cause to stand, stand"),
    ("sign", [], "bound_root", "标记；记号", "to mark | mark | sign"),
    ("spect", [], "bound_root", "看", "look at"),
    ("vent", ["ven"], "bound_root", "来", "come | to come"),
    ("cline", [], "bound_root", "弯曲；倾斜", "to bend, to incline"),
    ("duc/duct", ["duce", "duct"], "bound_root", "引导；带领", "to lead, bring"),
    ("fer", [], "bound_root", "运送；携带", "to carry"),
    ("form", [], "bound_root", "形状；形式", "form, shape | form"),
    ("it", [], "bound_root", "走", "to go"),
    ("mand", [], "combining_form", "", ""),
    ("port", [], "bound_root", "运送；携带；传达", "to carry, bear, or convey; to bring"),
    ("scribe", [], "bound_root", "写", "write"),
    ("sum", [], "bound_root", "取；拿；消耗", "take; consume | to take"),
    ("vert", [], "bound_root", "转", "to turn"),
    ("agonist", [], "bound_root", "参与者；竞赛者", "combatant, participant"),
    ("aqu", [], "bound_root", "水", "water"),
    ("bel", [], "combining_form", "作战", "to wage war"),
    ("but", [], "bound_root", "目标；靶子", "aim, goal, end, target | mark, goal"),
    ("caffe", [], "bound_root", "咖啡", "coffee"),
    ("cern", [], "bound_root", "分辨；区分", "distinguish"),
    ("cor", [], "bound_root", "心；头脑", "heart; mind"),
    ("demic", [], "bound_root", "人民的；民众的", "of the people"),
    ("dic", [], "bound_root", "宣告；（本义）指向", "to declare, (originally) to point"),
    ("fic", [], "bound_root", "做；制作", "do, make"),
    ("file", [], "bound_root", "线；线条；线状物", "a line, stroke, thread | a thread"),
    ("flect", [], "bound_root", "弯曲", "to bend, to curve"),
    ("fort", [], "bound_root", "强壮的", "strong"),
    ("front", [], "bound_root", "前额；前面", "front, forehead"),
    ("fung", [], "bound_root", "蘑菇；真菌", "mushroom"),
    ("gage", [], "bound_root", "抵押；担保", "pledge"),
    ("gen", [], "bound_root", "种类；属", "genus, kind"),
    ("gust", [], "bound_root", "味；味道", "taste"),
    ("hap", [], "bound_root", "机会；偶然", "chance, coincidence"),
    ("labor", [], "bound_root", "劳动；辛劳", "work, toil, exertion"),
    ("lax", [], "bound_root", "松的；开放的；自由的", "open, free, loose"),
    ("licit", [], "bound_root", "被允许的", "allowed, permitted"),
    ("macule", [], "bound_root", "玷污；斑点；瑕疵", "to spot, stain; a blemish, spot"),
    ("mine", [], "bound_root", "突出；伸出", "jut, project"),
    ("nect", [], "bound_root", "绑；连接", "bind"),
    ("nocent", [], "bound_root", "有害的；有罪的", "harmful; guilty"),
    ("pand", [], "bound_root", "展开；散布", "to spread"),
    ("par", [], "bound_root", "相等的", "equal"),
    ("part", [], "bound_root", "分开；分割", "part, divide"),
    ("pati", [], "bound_root", "受苦", "to suffer"),
    ("pend", [], "bound_root", "悬挂；吊着", "to be suspended, hang"),
    ("pet", [], "bound_root", "寻求；争取", "to seek; to strive for"),
    ("plaud", [], "bound_root", "拍打；鼓掌", "to strike, clap"),
    ("plore", [], "bound_root", "哭；喊", "to cry"),
    ("prehend", [], "bound_root", "抓住", "to seize"),
    ("proli", [], "bound_root", "后代", "offspring"),
    ("pute", [], "bound_root", "估算；考虑", "to reckon, consider"),
    ("sec", [], "bound_root", "切", "to cut"),
    ("sent", [], "bound_root", "感觉", "to feel"),
    ("ser", [], "bound_root", "连接；交织", "join, bind together"),
    ("sol", [], "bound_root", "溶液", "solution"),
    ("somn", [], "bound_root", "睡眠", "sleep"),
    ("sorb", [], "bound_root", "吸入；吞入", "suck in, swallow"),
    ("spire", [], "bound_root", "呼吸", "breathe"),
    ("struct", [], "bound_root", "堆积；堆起", "to heap up, pile"),
    ("surd", [], "bound_root", "无声的；聋的", "silent, deaf"),
    ("terri", [], "bound_root", "使害怕；使惊恐", "to frighten, terrify"),
    ("torpe", [], "bound_root", "僵硬、麻木", "to be stiff, numb"),
    ("tribute", [], "bound_root", "给予；赋予", "to give, impart"),
    ("und", [], "bound_root", "涌起；淹没；波浪", "to surge, flood | a wave"),
    ("val", [], "bound_root", "栅栏；墙", "palisade, wall"),
    ("vest", [], "bound_root", "给……穿衣", "to clothe, dress"),
    ("vince", [], "bound_root", "征服；战胜", "to conquer"),
    ("vise", [], "bound_root", "察看；看见", "examine | see"),
    ("vive", [], "bound_root", "活着；生存", "to be alive, survive"),
]


def keys(canon, variants):
    out = []
    for c in [canon] + list(variants):
        for piece in c.split("/"):
            piece = piece.strip().strip("-")
            if piece:
                out.append(piece)
    return out


def main():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    lex = sqlite3.connect(LEX)
    lex.row_factory = sqlite3.Row

    rows = db.execute("select * from min_morpheme").fetchall()
    by_form = {}
    for r in rows:
        by_form.setdefault(r["form"], []).append(r)
        can = (r["canonical"] or "").strip().strip("-")
        if can:
            by_form.setdefault(can, []).append(r)

    lemmas = {r[0] for r in lex.execute("select lemma from words")}

    recs, miss = [], []
    for canon, variants, role, gzh, gen in ROWS:
        ks = keys(canon, variants)
        hit = None
        hit_by = ""
        want_t = ("root",) if role == "bound_root" else ("combining_form", "root")
        for k in ks:
            if k in by_form:
                cands = by_form[k]
                pref = [x for x in cands if x["mtype"] in want_t] or cands
                hit = pref[0]
                hit_by = "form/canonical"
                if len(cands) > 1:
                    hit_by += "（同形异义并存：" + "/".join(x["mtype"] for x in cands) + "）"
                break
        if hit is None:
            for r in rows:
                vv = (r["variants"] or "").split("|")
                if any(k in vv for k in ks):
                    hit, hit_by = r, "variants"
                    break
        free = [k for k in ks if k in lemmas]
        rec = dict(
            canonical=canon,
            variants="|".join(variants),
            role=role,
            gloss_zh=gzh,
            in_stock="YES" if hit else "NO",
            hit_by=hit_by,
            stock_id=hit["id"] if hit else "",
            stock_form=hit["form"] if hit else "",
            stock_canonical=hit["canonical"] if hit else "",
            stock_mtype=hit["mtype"] if hit else "",
            stock_gloss_zh=hit["gloss_zh"] if hit else "",
            n_word=hit["n_word"] if hit else "",
            free_word_in_lexicon="|".join(free),
        )
        recs.append(rec)
        if not hit:
            miss.append(rec)

    with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(recs[0].keys()))
        w.writeheader()
        w.writerows(recs)

    ok = len(recs) - len(miss)
    print("核对 %d 条　命中 %d　缺失 %d" % (len(recs), ok, len(miss)))
    print("\n== 缺失清单 ==")
    for r in miss:
        print("  %-12s role=%-14s free_in_lex=%s" % (r["canonical"], r["role"], r["free_word_in_lexicon"] or "-"))
    print("\n== 命中但类型不符 ==")
    want = {"bound_root": ("root",), "combining_form": ("combining_form", "root")}
    for r in recs:
        if r["in_stock"] == "YES" and r["stock_mtype"] not in want.get(r["role"], ()):
            print("  %-12s 期望 %-14s 实际 %-14s (id=%s)" % (r["canonical"], r["role"], r["stock_mtype"], r["stock_id"]))
    print("\n写出 " + OUT)


if __name__ == "__main__":
    main()
