# -*- coding: utf-8 -*-
"""生成后续 500 词分组文件（接在 200 词 W005349 之后，从 W005350 起）。
按每代理 40 词分组：12 组 x 40 + 1 组 20 = 500 词。
格式与 out/dispatch200/group_N.txt 一致。
"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
LX = os.path.join(HERE, "out", "lexicon.db")
SP = os.path.join(HERE, "out", "split.db")
OUTDIR = os.path.join(HERE, "out", "dispatch500")
START = "W005350"
N = 500
PER = 40


def defs_of(lx, wid):
    rows = lx.execute(
        "select definition from definitions where word_id=? and definition is not null "
        "order by sense_no,id", (wid,)).fetchall()
    out = []
    for (d,) in rows:
        d = " ".join(str(d).split())
        if d and d not in out:
            out.append(d)
    return " | ".join(out) if out else "—"


def seg_of(sp, wid):
    r = sp.execute("select segmentation from word_split where word_id=?", (wid,)).fetchone()
    return r[0] if r and r[0] else "—"


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    lx = sqlite3.connect(LX)
    sp = sqlite3.connect(SP)
    rows = lx.execute(
        "select id,lemma from words where id>=? order by cast(substr(id,2) as int) limit ?",
        (START, N)).fetchall()
    assert len(rows) == N, "取词数 %d != %d" % (len(rows), N)
    words = []
    for wid, lemma in rows:
        words.append((wid, lemma, seg_of(sp, wid), defs_of(lx, wid)))

    groups = [words[i:i + PER] for i in range(0, len(words), PER)]
    for gi, grp in enumerate(groups, 1):
        path = os.path.join(OUTDIR, "group_%d.txt" % gi)
        with open(path, "w", encoding="utf-8") as f:
            f.write("# 第%d组 %d词\n" % (gi, len(grp)))
            for i, (wid, lemma, seg, gloss) in enumerate(grp, 1):
                f.write("%d. %s | %s | 现切分:%s | 词义:%s\n" % (i, lemma, wid, seg, gloss))
        print("生成", os.path.basename(path), len(grp), "词")
    print("合计", len(words), "词，", len(groups), "组 | 范围", words[0][0], "-", words[-1][0])
    lx.close()
    sp.close()


if __name__ == "__main__":
    main()
