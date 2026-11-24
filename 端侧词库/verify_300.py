# -*- coding: utf-8 -*-
"""核验 300 词（W005850–W006149）各表对齐与讲解字段口径。"""
import os
import re
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
LX = os.path.join(HERE, "out", "lexicon.db")
SP = os.path.join(HERE, "out", "split.db")
D = os.path.join(HERE, "out", "dispatch300")

lx = sqlite3.connect(LX)
sp = sqlite3.connect(SP)

# 收集本批 word_id
wids = []
for i in range(1, 9):
    for line in open(os.path.join(D, "group_%d.txt" % i), encoding="utf-8"):
        m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*(W\d+)", line)
        if m:
            wids.append(m.group(2))
assert len(wids) == 300, len(wids)
ph = ",".join("?" * 300)

def cnt(sql, params):
    return lx.execute(sql, params).fetchone()[0] if "lexicon" in sql or True else sp.execute(sql, params).fetchone()[0]

# lexicon.db 各表
n_audit = lx.execute("select count(*) from word_audit where word_id in (%s)" % ph, wids).fetchone()[0]
n_expl = lx.execute("select count(*) from word_explanation where word_id in (%s)" % ph, wids).fetchone()[0]
n_ana = lx.execute("select count(*) from word_analyses where word_id in (%s) and source_id='SRC:LLM_AUDIT'" % ph, wids).fetchone()[0]
n_parts = lx.execute("""select count(*) from analysis_parts where analysis_id in
    (select id from word_analyses where word_id in (%s) and source_id='SRC:LLM_AUDIT')""" % ph, wids).fetchone()[0]
# 讲解字段口径：narrative 应等于 basic_meaning（暂不加引申讲解）
n_expl_bad = lx.execute("""select count(*) from word_explanation
    where word_id in (%s) and (narrative is null or narrative<>basic_meaning or extensions<>'[]')""" % ph, wids).fetchone()[0]
# split.db
n_split = sp.execute("select count(*) from word_split where word_id in (%s)" % ph, wids).fetchone()[0]
n_split_parts = sp.execute("""select count(*) from split_part where split_id in
    (select id from word_split where word_id in (%s))""" % ph, wids).fetchone()[0]
n_split_ok = sp.execute("select count(*) from word_split where word_id in (%s) and status='ok'" % ph, wids).fetchone()[0]
# verdict 分布
verdicts = dict(lx.execute("select verdict,count(*) from word_audit where word_id in (%s) group by verdict" % ph, wids).fetchall())

print("词数(派发):", len(wids))
print("word_audit:", n_audit)
print("word_explanation:", n_expl, "| 讲解口径异常:", n_expl_bad)
print("word_analyses(SRC:LLM_AUDIT):", n_ana)
print("analysis_parts:", n_parts)
print("word_split:", n_split, "| status=ok:", n_split_ok)
print("split_part:", n_split_parts)
print("verdict 分布:", verdicts)

ok = (n_audit == n_expl == n_ana == n_split == 300 and n_expl_bad == 0 and n_split_ok == 300)
print("核验:", "全部对齐 PASS" if ok else "存在不一致 FAIL")

lx.close()
sp.close()
