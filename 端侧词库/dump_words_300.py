# -*- coding: utf-8 -*-
"""按词名 dump result JSON 原文。用法：python dump_words_300.py word1 word2 ..."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch300")
TARGET = set(w.lower() for w in sys.argv[1:])
seen = set()
for i in range(1, 9):
    rf = os.path.join(D, "result_%d.json" % i)
    if not os.path.exists(rf):
        continue
    for x in json.load(open(rf, encoding="utf-8")):
        w = str(x.get("word", "")).lower()
        if w in TARGET and w not in seen:
            seen.add(w)
            print("==== %s (组%d) ====" % (w, i))
            print(json.dumps(x, ensure_ascii=False, indent=1))
for w in TARGET - seen:
    print("!! 未找到", w)
