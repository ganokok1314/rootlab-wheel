#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把最小词元表(min_morpheme_v03)的全部词元,一一到 kaikki.org / Wiktionary
English 词典比对,拉下全部「解读」(senses glosses)与「词源说明」
(etymology_text + etymology_templates),入库 split.db::morpheme_dict。

映射规则:
  prefix        -> canonical (in-)
  suffix/inflex -> canonical (-ly)
  combining_form-> canonical 中带连字符的一端
  root/free_*   -> form 直查

用法:
  LIMIT=20 python fetch_morpheme_dict.py     # 小样本验证
  python fetch_morpheme_dict.py              # 全量
"""
import json, os, sys, sqlite3, time, urllib.parse, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
DB = os.path.join(BASE, "out", "split.db")
PAGES = os.path.join(ROOT, "词根实验室", "stage0", "pages")
UA = {"User-Agent": "Mozilla/5.0 (research; morpheme-dict)"}


def query_word(mt, form, canon):
    if mt == "prefix":
        return canon if canon.endswith("-") else form + "-"
    if mt in ("suffix", "inflection"):
        return canon if canon.startswith("-") else "-" + form
    if mt == "combining_form":
        cands = [x for x in canon.replace("/", "|").split("|") if "-" in x]
        return cands[0] if cands else form
    return form


def url(word):
    w = word.lower()
    a = urllib.parse.quote(w[0], safe="")
    b = urllib.parse.quote(w[:2], safe="")
    c = urllib.parse.quote(w, safe="")
    return f"https://kaikki.org/dictionary/English/meaning/{a}/{b}/{c}.jsonl"


def cache_path(word):
    return os.path.join(PAGES, f"English__{word.replace('/', '_')}.jsonl")


def fetch(word, retries=3):
    fn = cache_path(word)
    if os.path.exists(fn) and os.path.getsize(fn) > 2:
        return "cache"
    u = url(word)
    for i in range(retries):
        try:
            req = urllib.request.Request(u, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read()
            if data and len(data) > 2:
                with open(fn, "wb") as f:
                    f.write(data)
                return "ok"
            return "empty"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return "404"
            time.sleep(1.0 + i)
        except Exception:
            time.sleep(1.0 + i)
    return "fail"


def parse_entries(fn):
    entries = []
    with open(fn, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except Exception:
                continue
            senses = []
            for s in d.get("senses", []):
                senses.append({
                    "glosses": s.get("glosses", []),
                    "raw_glosses": s.get("raw_glosses", []),
                    "tags": s.get("tags", []),
                })
            entries.append({
                "word": d.get("word"),
                "pos": d.get("pos"),
                "lang": d.get("lang"),
                "senses": senses,
                "etymology_text": d.get("etymology_text") or "",
                "etymology_templates": d.get("etymology_templates") or [],
            })
    return entries


DDL = """
CREATE TABLE IF NOT EXISTS morpheme_dict (
  morpheme_id TEXT PRIMARY KEY,
  form TEXT, mtype TEXT, query_word TEXT, fetch_status TEXT,
  n_entries INTEGER, senses_json TEXT, gloss_en_all TEXT,
  etymology_text TEXT, etymology_templates_json TEXT,
  source_url TEXT, fetched_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_md_status ON morpheme_dict(fetch_status);
CREATE INDEX IF NOT EXISTS ix_md_mtype ON morpheme_dict(mtype);
"""


def main():
    limit = int(os.environ.get("LIMIT", "0"))
    c = sqlite3.connect(DB)
    c.executescript(DDL)
    rows = c.execute(
        "SELECT id,form,canonical,mtype FROM min_morpheme_v03"
    ).fetchall()
    if limit:
        rows = rows[:limit]
    tasks = [(i, f, cn, mt, query_word(mt, f, cn)) for i, f, cn, mt in rows]

    uniq = sorted(set(t[4] for t in tasks))
    need = [w for w in uniq
            if not (os.path.exists(cache_path(w)) and os.path.getsize(cache_path(w)) > 2)]
    print(f"词元 {len(rows)} / 唯一查询词 {len(uniq)} / 需新抓 {len(need)}", flush=True)

    status_map = {}
    if need:
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(fetch, w): w for w in need}
            done = 0
            for fu in as_completed(futs):
                w = futs[fu]
                try:
                    status_map[w] = fu.result()
                except Exception:
                    status_map[w] = "fail"
                done += 1
                if done % 50 == 0 or done == len(need):
                    print(f"  抓取 {done}/{len(need)}", flush=True)

    now = datetime.now().isoformat(timespec="seconds")
    batch, stat = [], Counter()
    for i, form, cn, mt, q in tasks:
        fn = cache_path(q)
        entries = []
        if os.path.exists(fn) and os.path.getsize(fn) > 2:
            try:
                entries = parse_entries(fn)
            except Exception:
                entries = []
            st = "ok" if entries else "empty"
        else:
            st = status_map.get(q, "404")

        senses_json = json.dumps([e["senses"] for e in entries], ensure_ascii=False)
        glosses, etys, templates = [], [], []
        for e in entries:
            for s in e["senses"]:
                for g in s["glosses"]:
                    glosses.append(g)
            if e["etymology_text"]:
                etys.append(e["etymology_text"])
            templates.extend(e["etymology_templates"])
        gloss_all = " || ".join(dict.fromkeys(glosses))
        ety_text = "\n---\n".join(dict.fromkeys(etys))
        batch.append((i, form, mt, q, st, len(entries), senses_json,
                      gloss_all, ety_text, json.dumps(templates, ensure_ascii=False),
                      url(q), now))
        stat[st] += 1

    c.execute("DELETE FROM morpheme_dict")
    c.executemany("INSERT INTO morpheme_dict VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", batch)
    c.commit()

    total = len(batch)
    n_gloss = sum(1 for b in batch if b[7])
    n_ety = sum(1 for b in batch if b[8])
    print(f"入库 {total} 条: {dict(stat)}", flush=True)
    print(f"有解读 {n_gloss}/{total} ({n_gloss/total:.1%}) / "
          f"有词源 {n_ety}/{total} ({n_ety/total:.1%})", flush=True)
    by = Counter()
    for b in batch:
        by[(b[2], "gloss" if b[7] else "no_gloss")] += 1
    for mt in sorted(set(b[2] for b in batch)):
        g = by[(mt, "gloss")]
        ng = by[(mt, "no_gloss")]
        print(f"  {mt:16s} 解读 {g:5d}/{g+ng:5d} ({g/(g+ng):.0%})", flush=True)


if __name__ == "__main__":
    main()
