#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 样本抓取：从 kaikki.org 按词条拉 JSONL（每词一条 JSON，字段与 wiktextract 全量一致）
URL 规则： /dictionary/{Lang}/meaning/{首字母}/{前两字母}/{word}.jsonl
"""
import json, os, sys, time, urllib.parse, urllib.request
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pages")
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (research; morpheme-feasibility)"}

def url(lang, word):
    w = word.lower()
    a = urllib.parse.quote(w[0], safe="")
    b = urllib.parse.quote(w[:2], safe="")
    c = urllib.parse.quote(w, safe="")
    return f"https://kaikki.org/dictionary/{lang}/meaning/{a}/{b}/{c}.jsonl"

def fetch(lang, word, retries=3):
    fn = os.path.join(OUT, f"{lang}__{word.replace('/','_')}.jsonl")
    if os.path.exists(fn) and os.path.getsize(fn) > 0:
        return fn, "cache"
    u = url(lang, word)
    for i in range(retries):
        try:
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read()
            if data and len(data) > 50:
                open(fn, "wb").write(data)
                return fn, f"ok {len(data)}B"
            return None, "empty"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, "404"
            time.sleep(1.5)
        except Exception as e:
            time.sleep(1.5)
    return None, "fail"

# 代表性词表：覆盖「借词 / 内部派生 / 同化前缀 / 合成词 / 词缀本身 / 多层」
GROUPS = {
    "borrowed": ["exist","consist","insist","persist","resist","assist","desist","subsist",
                 "inspire","expire","conspire","transport","transfer","submit","admit"],
    "derived":  ["unbelievable","disorganization","reconstruction","kindness","quickly",
                 "helpful","careless","happiness","nationalize","beautifully"],
    "assim":    ["illegal","impossible","irregular","collect","correct","communicate",
                 "arrive","attend","approve","support"],
    "compound": ["blackbird","sunflower","bookstore","notebook","earthquake",
                 "toothbrush","greenhouse","football","rainbow","firefighter"],
    "affix":    ["un-","re-","-ly","-ness","-tion","pre-","anti-","-able","-ism","-ize"],
    "multi":    ["antidisestablishmentarianism","uncharacteristically","internationalization",
                 "counterrevolutionary","indistinguishable"],
}

if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    total, okc = 0, 0
    for g, words in GROUPS.items():
        if only and g != only:
            continue
        print(f"\n===== {g} =====")
        for w in words:
            fn, st = fetch("English", w)
            total += 1
            if fn: okc += 1
            print(f"  {w:32s} {st}")
            time.sleep(0.25)
    print(f"\n抓取 {okc}/{total}")
