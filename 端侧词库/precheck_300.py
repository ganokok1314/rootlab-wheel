# -*- coding: utf-8 -*-
"""预检已完成的 result：拼回存疑词、rule_gap 词、source=权威词源缺 evidence。"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "out", "dispatch300")

def norm(s):
    return (s or "").lower().strip("-")

def forms_join(ms):
    return "".join(norm(m.get("form", "")) for m in ms)

groups = [int(a) for a in sys.argv[1:]] or [1, 4, 7]
gap_words = []
form_suspect = []
ev_missing = []
stat = {"ANALYZED": 0, "non": 0}
for i in groups:
    rf = os.path.join(D, "result_%d.json" % i)
    if not os.path.exists(rf):
        continue
    rows = json.load(open(rf, encoding="utf-8"))
    for x in rows:
        w = str(x.get("word", "")).lower()
        st = x.get("status")
        ms = x.get("morphemes", [])
        if st == "ANALYZED":
            stat["ANALYZED"] += 1
        else:
            stat["non"] += 1
        rg = x.get("rule_gap")
        if rg:  # 非空才算 gap
            gap_words.append((w, st, (rg.get("why_cannot_split") or "")[:50], (rg.get("suggestion") or "")[:40]))
        if st == "ANALYZED" and ms:
            joined = forms_join(ms)
            if joined != norm(w):
                form_suspect.append((w, joined, "+".join(m.get("form", "") for m in ms)))
        for m in ms:
            if m.get("source") == "权威词典词源":
                ev = m.get("evidence") or {}
                if not (ev.get("dictionary") and ev.get("entry") and ev.get("note")):
                    ev_missing.append((w, m.get("form")))

print("统计:", stat)
print("\n拼回存疑词 (%d):" % len(form_suspect))
for w, j, f in form_suspect:
    print("  %-16s joined=%-18s forms=%s" % (w, j, f))
print("\nrule_gap 词 (%d):" % len(gap_words))
for w, st, why, sug in gap_words:
    print("  %-16s %-14s why=%s | sug=%s" % (w, st, why, sug))
print("\n权威词源缺 evidence (%d):" % len(ev_missing))
for w, f in ev_missing:
    print("  ", w, f)
