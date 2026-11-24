# -*- coding: utf-8 -*-
"""检查 dispatch300 各 result 文件：JSON 是否有效、词数、对应 group 词数、字段完整性。"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch300")

def group_words(path):
    out = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*(W\d+)", line)
        if m:
            out.append((m.group(1).lower(), m.group(2)))
    return out

for i in range(1, 9):
    gf = os.path.join(D, "group_%d.txt" % i)
    rf = os.path.join(D, "result_%d.json" % i)
    gw = [w for w, _ in group_words(gf)] if os.path.exists(gf) else []
    if not os.path.exists(rf):
        print("组%d：group %d词 | result 缺失" % (i, len(gw)))
        continue
    try:
        rows = json.load(open(rf, encoding="utf-8"))
    except Exception as e:
        print("组%d：group %d词 | result JSON 解析失败: %s" % (i, len(gw), e))
        continue
    rw = [str(x.get("word", "")).lower() for x in rows]
    miss = set(gw) - set(rw)
    extra = set(rw) - set(gw)
    bad_field = []
    for x in rows:
        for k in ("word", "gloss_zh", "status", "split", "morphemes", "reason"):
            if k not in x:
                bad_field.append((x.get("word"), k))
    print("组%d：group %d词 | result %d词 | 缺%s | 多%s | 缺字段%s" %
          (i, len(gw), len(rows), sorted(miss), sorted(extra), bad_field[:5]))
