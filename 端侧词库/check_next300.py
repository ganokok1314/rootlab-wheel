# -*- coding: utf-8 -*-
"""确认下一批 300 词的起止范围。"""
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
LX = os.path.join(HERE, "out", "lexicon.db")
SP = os.path.join(HERE, "out", "split.db")

lx = sqlite3.connect(LX)
sp = sqlite3.connect(SP)

rows = lx.execute(
    "select id,lemma from words where id>=? order by cast(substr(id,2) as int) limit ?",
    ("W005850", 301)).fetchall()
print("取到行数:", len(rows))
print("首词:", rows[0])
print("第300词:", rows[299])
print("第301词(应为下一批):", rows[300] if len(rows) > 300 else "NONE")
print("W005850之后总词数:", lx.execute(
    "select count(*) from words where id>=?", ("W005850",)).fetchone()[0])

# 确认这些词在 split.db 都有切分
missing = []
for wid, lemma in rows[:300]:
    r = sp.execute("select id from word_split where word_id=?", (wid,)).fetchone()
    if not r:
        missing.append((wid, lemma))
print("split.db 缺切分:", len(missing), missing[:10])

lx.close()
sp.close()
