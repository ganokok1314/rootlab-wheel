#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""语义旁证筛查：给 E05（语义校验未记录）分流，不替代人工语义复核。

morphology_qc.py 的 E05 说的是「semantic_check 没写 pass」——本流程确实没做
逐词语义校验，所以不能直接把 7,686 条标成 pass。但「没做语义校验」不等于
「无从判断」。本脚本做两类机器可判的旁证，把 7,686 条分成三档：

  ① 词性一致性（硬证据）
     后缀释义里自带词性（"名词后缀：…" / "形容词后缀：…" / "副词后缀：…"），
     与词库 pos 比对。名词化后缀却标成 adv. 的，基本可以断定切错了。

  ② 否定极性一致性
     前缀是 un-/in-/non-/dis-/anti- 这类否定词元，而中文释义里没有任何否定标记
     （不/无/非/未/否/反/没），或反过来——释义明显是否定义却没有否定词元，
     都说明可能漏切或错切。

输出 out/qc/semantic_screen.csv：
  word / parts / pos / suffix_pos / pos_check / neg_check / verdict / word_gloss
  verdict ∈ {机器自洽, 需复核, 疑似错切}

注意：本表只是复核工作单，不写回 semantic_check。
"""
import csv
import json
import os
import re
import sqlite3
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "split.db")
LEX = os.path.join(HERE, "out", "lexicon.db")
OUT = os.path.join(HERE, "out", "qc")

# 释义里的词性措辞 → 规范词性。注意要按关键词扫全串：
#   "形容词/名词后缀" 里 "形容词后缀" 并不是子串，按子串匹配会漏掉形容词
_POS_KW = (("动名词", "n."), ("名词", "n."), ("形容词", "adj."), ("分词", "adj."),
           ("副词", "adv."), ("动词", "v."), ("数词", "num."))
# 屈折后缀的释义（过去式/比较级…）：词性由词基决定，不该拿来判整词
INFL_MARK = ("过去式", "过去分词", "现在分词", "比较级", "最高级", "复数", "第三人称")
# 词库 pos → 归并后的类（ECDICT 用 a. 表示形容词、vt.vi. 表示及物兼不及物）
POS_MAP = {"n.": "n.", "adj.": "adj.", "a.": "adj.", "adv.": "adv.",
           "vt.": "v.", "vi.": "v.", "v.": "v.", "vt./vi.": "v.", "vt.vi.": "v."}
NEG_CHARS = "不无否非未反没"
NEG_GLOSS = re.compile(r"^(不|无|非|否|反)")


def suf_pos_of(gloss):
    """后缀要求的词性；屈折后缀或兼容多类（-ing/-ent/-al）时返回 None 不判"""
    if not gloss:
        return None
    if any(k in gloss for k in INFL_MARK):
        return None                     # 屈折：词性由词基决定
    hit = {p for kw, p in _POS_KW if kw in gloss}
    if len(hit) == 1:
        return hit.pop()
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    lex = sqlite3.connect(LEX)
    pos = dict(lex.execute("select lemma, pos from words"))
    # 词性取「全部义项」的集合：general 既是 n. 也是 adj.，只看主词性会误判
    posset = {}
    for lemma, p in lex.execute("""select w.lemma, d.pos from definitions d
                                     join words w on w.id=d.word_id
                                    where d.lang='zh-Hans'"""):
        k = POS_MAP.get((p or "").strip())
        if k:
            posset.setdefault(lemma, set()).add(k)
    gloss = {}
    for wid, lemma, d in lex.execute("""select w.lemma, w.lemma, d.definition
                                          from definitions d join words w on w.id=d.word_id
                                         where d.lang='zh-Hans' order by w.lemma, d.sense_no"""):
        gloss.setdefault(lemma, []).append(d or "")
    gloss = {k: "；".join(v[:4]) for k, v in gloss.items()}

    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    inv = {r["id"]: r for r in db.execute("select * from min_morpheme_v03")}
    parts = {}
    for p in db.execute("""select split_id, part_index, surface, morpheme_id, role
                             from split_part order by split_id, part_index"""):
        parts.setdefault(p["split_id"], []).append(dict(p))

    rows = []
    for r in db.execute("""select id, lemma, method, n_parts, segmentation
                             from word_split order by id"""):
        ps = parts.get(r["id"], [])
        if len(ps) < 2:                      # 单段没有组合，E05 不管这类
            continue
        if r["method"] in ("function", "atomic"):
            continue
        w = r["lemma"]
        wpos = posset.get(w, set())
        wgl = gloss.get(w, "")

        # ① 词性一致性：只看最后一个派生后缀（自由词基不当后缀判）
        last = ps[-1]
        m = inv.get(last["morpheme_id"]) if last["morpheme_id"] else None
        sp = suf_pos_of((m["gloss_zh"] or "")) if (m and m["mtype"] in ("suffix", "inflection")) else None
        if sp and wpos:
            pos_check = "一致" if sp in wpos else "冲突"
        elif sp and not wpos:
            pos_check = "词性缺失"
        else:
            pos_check = "不适用"

        # ② 否定极性
        neg_parts = [p["surface"] for p in ps
                     if p["morpheme_id"] in inv
                     and NEG_GLOSS.match(inv[p["morpheme_id"]]["gloss_zh"] or "")]
        word_neg = any(ch in wgl for ch in NEG_CHARS)
        if neg_parts and not word_neg:
            neg_check = "有否定词元但释义无否定标记"
        elif word_neg and not neg_parts:
            neg_check = "释义有否定但无否定词元"
        elif neg_parts and word_neg:
            neg_check = "双向一致"
        else:
            neg_check = "不适用"

        if pos_check == "冲突":
            verdict = "疑似错切"
        elif neg_check in ("有否定词元但释义无否定标记", "释义有否定但无否定词元"):
            verdict = "需复核"
        else:
            verdict = "机器自洽"

        rows.append({
            "word": w, "parts": r["segmentation"], "pos": pos.get(w) or "",
            "pos_set": "/".join(sorted(wpos)),
            "suffix_pos": sp or "", "pos_check": pos_check,
            "neg_check": neg_check, "verdict": verdict,
            "word_gloss": wgl[:80],
        })

    p = os.path.join(OUT, "semantic_screen.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    c = Counter(r["verdict"] for r in rows)
    pc = Counter(r["pos_check"] for r in rows)
    nc = Counter(r["neg_check"] for r in rows)
    print("参与筛查（多段分析）%d 条" % len(rows))
    print("  verdict :", dict(c))
    print("  pos_check:", dict(pc))
    print("  neg_check:", dict(nc))
    print("写出 %s" % p)

    bad = [r for r in rows if r["verdict"] == "疑似错切"]
    if bad:
        print("\n词性冲突样例（疑似错切）：")
        for r in bad[:15]:
            print("  %-18s %-24s pos=%-5s 后缀要=%s" %
                  (r["word"], r["parts"], r["pos"], r["suffix_pos"]))


if __name__ == "__main__":
    main()
