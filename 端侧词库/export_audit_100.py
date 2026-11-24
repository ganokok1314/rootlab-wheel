# -*- coding: utf-8 -*-
"""导出前 100 词审计表（md + csv），数据全部取自数据库，不重复维护。

    python export_audit_100.py
    -> out/audit_100.md
    -> out/audit_100.csv
"""
import sqlite3, csv, io

lx = sqlite3.connect('out/lexicon.db')
lx.row_factory = sqlite3.Row

rows = lx.execute("""
    select a.rule_seq, a.lemma, a.script_seg, a.audit_seg, a.verdict,
           e.kind, e.synthesis, e.narrative
      from word_audit a
      join word_explanation e on e.rule_seq = a.rule_seq
     order by a.rule_seq
""").fetchall()

cnt = {'pass': 0, 'fix': 0, 'whole': 0}
for r in rows:
    cnt[r['verdict']] = cnt.get(r['verdict'], 0) + 1

head = ('判定：pass %d / fix %d / whole %d。讲解按背单词场景：整词只讲基本义；'
        '可分拆词「词元义＋…→合成义；引申」，每条 ≤30 字，配合词元合成动画。'
        % (cnt['pass'], cnt['fix'], cnt['whole']))

# ---- markdown ----
buf = io.StringIO()
buf.write('# 前 100 词大模型逐词审计表（v2）\n\n%s\n\n' % head)
buf.write('| # | 词 | 原切分 | 审计后 | 判定 | 讲解 |\n|---:|---|---|---|---|---|\n')
for r in rows:
    tag = '整词' if r['kind'] == 'whole' else '词元'
    buf.write('| %d | %s | %s | %s | %s | 【%s】%s |\n' % (
        r['rule_seq'], r['lemma'], r['script_seg'], r['audit_seg'],
        r['verdict'], tag, r['narrative']))
io.open('out/audit_100.md', 'w', encoding='utf-8').write(buf.getvalue())

# ---- csv ----
with io.open('out/audit_100.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['seq', 'word', 'script_seg', 'audit_seg', 'verdict', 'kind', 'synthesis', 'narrative'])
    for r in rows:
        w.writerow([r['rule_seq'], r['lemma'], r['script_seg'], r['audit_seg'],
                    r['verdict'], r['kind'], r['synthesis'], r['narrative']])

lens = [len(r['narrative']) for r in rows]
print('导出 %d 条：pass %d / fix %d / whole %d' % (len(rows), cnt['pass'], cnt['fix'], cnt['whole']))
print('讲解长度 最长 %d / 平均 %.1f / 超 30 字 %d' % (
    max(lens), sum(lens) / len(lens), sum(1 for x in lens if x > 30)))
