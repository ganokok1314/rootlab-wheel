#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
找出「有效词元」

问题：morphemes 表 6,179 行，混着大量自动切分的副产物。哪些是真词元？

五条判据，按优先级判定：
  ① 有引用    被至少一个词用过
  ② 能产      n_word ≥ 2（至少两个词共用）——这是唯一能从语料内部证明的东西
  ③ 有义      gloss 非空，或被外部词元表（词缀表/词根表/变体表）背书
  ④ 位正      类型与位置一致（prefix 恒在词首、suffix 恒在词尾）
  ⑤ 不是词干  单例 root 若能再切出已知词根，说明它是「词干」不是「词元」

输出六档：core / usable / bound_single / stem / free_word / junk
"""
import csv, os, re, sys, json, sqlite3, collections

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "lexicon.db")
sys.path.insert(0, os.path.join(HERE, "input"))

import wordparts as wp

conn = sqlite3.connect(DB)

# ---------------------------------------------------------------- 外部词元表
def _norm(s):
    return re.sub(r"[^a-z]", "", str(s).lower())

AFFIX, ROOTFORMS = set(), set()
for tbl in ("PREFIX", "SUFFIX", "GREEK", "LATIN_SUFFIX"):
    d = getattr(wp, tbl, {})
    AFFIX |= {_norm(k) for k in d}
for k in getattr(wp, "ROOT_ZH", {}):
    ROOTFORMS.add(_norm(k))

WR = {}
try:
    WR = json.load(open(os.path.join(HERE, "input", "wordroot.txt"), encoding="utf-8"))
except Exception:
    pass
for k, v in WR.items():
    for f in [k] + (v.get("synonyms") or "").split(","):
        for one in re.split(r"[,/]", f):
            n = _norm(one)
            if len(n) >= 2:
                ROOTFORMS.add(n)

VARIANTS = collections.defaultdict(set)
for mid, vf in conn.execute("select morpheme_id, variant_norm from morpheme_variants"):
    VARIANTS[mid].add(_norm(vf))

BACKED = AFFIX | ROOTFORMS
BACKED.discard("")
# 词根形式里去掉纯词缀，避免 -ate 这类把词干误判成「含已知词根」
ROOTS_ONLY = {r for r in ROOTFORMS if len(r) >= 3 and r not in AFFIX}

# 前缀同化变体（切分时常被当成独立词元）
ASSIM = {"ab", "ad", "ac", "af", "ag", "al", "an", "ap", "ar", "as", "at",
         "con", "com", "col", "cor", "in", "im", "il", "ir",
         "sub", "suc", "suf", "sup", "sus", "ob", "oc", "of", "op",
         "ex", "ef", "e", "de", "di", "dis", "dif", "per", "pro", "pre",
         "re", "se", "trans", "en", "em"}

FREE = {r["word"] for r in csv.DictReader(
    open(os.path.join(HERE, "input", "candidates_50k.csv"), encoding="utf-8-sig"))}

FUNC = set("""a am an and are as at be been being but by can could did do does doing for
from had has have having he her here hers him his how i if in into is it its just me
might more most must my no nor not now of on once only or other our out over own same
she should so some such than that the their them then there these they this those
through to too under up us very was we were what when where which while who whom why
will with would you your""".split())

# ---------------------------------------------------------------- 语料统计
MORPH = {r[0]: dict(id=r[0], form=r[1], canon=r[2], mtype=r[3], sense=r[4],
                    gloss=r[5], status=r[6], prod=r[7], origin=r[8])
         for r in conn.execute(
             """select id, form_norm, canonical_form, morpheme_type, sense_no,
                       gloss_zh, status, productivity, origin_lang from morphemes""")}

occ = collections.defaultdict(list)
by_analysis = collections.defaultdict(set)
for mid, wid, pi, aid in conn.execute(
        """select p.morpheme_id, a.word_id, p.part_index, p.analysis_id
           from analysis_parts p join word_analyses a on a.id = p.analysis_id
           where p.morpheme_id is not null"""):
    occ[mid].append((wid, pi, aid))
    by_analysis[aid].add(mid)

n_parts_of = dict(conn.execute(
    "select analysis_id, count(*) from analysis_parts group by 1"))

neighbors = collections.defaultdict(set)
for aid, mids in by_analysis.items():
    for m in mids:
        neighbors[m] |= (mids - {m})


def pos_consistency(mid, mtype):
    o = occ.get(mid) or []
    if not o:
        return None
    ok = 0
    for _w, pi, aid in o:
        n = n_parts_of.get(aid, 1)
        if mtype == "prefix":
            ok += (pi == 0)
        elif mtype == "suffix":
            ok += (pi == n - 1)
        elif mtype == "infix":
            ok += (0 < pi < n - 1)
        else:
            ok += 1
    return ok / len(o)


def recut(form):
    """单例 root 能否再切出「已知词根 + 词缀」。能切 = 它是词干不是词元。"""
    for k in sorted(ROOTS_ONLY, key=len, reverse=True):
        if k != form and k in form:
            pre, suf = form.split(k, 1)
            pre_ok = pre == "" or pre in AFFIX or pre in ASSIM
            suf_ok = suf == "" or suf in AFFIX or len(suf) <= 3
            if pre_ok and suf_ok and len(k) >= 3:
                return k
    return ""


rows = []
for mid, m in MORPH.items():
    f = m["form"] or ""
    o = occ.get(mid) or []
    n_word = len({w for w, _p, _a in o})
    n_use = len(o)
    pcons = pos_consistency(mid, m["mtype"])
    has_gloss = bool((m["gloss"] or "").strip())
    backed = f in BACKED or bool(VARIANTS.get(mid))
    is_free = f in FREE
    len_ok = (len(f) >= 1 if m["mtype"] in ("prefix", "suffix") else len(f) >= 3)

    flag = ""
    if not len_ok:
        tier, why = "junk", "形态过短"
    elif n_word == 0:
        tier, why = "junk", "零引用（没有词用它）"
    elif f in FUNC:
        tier, why = "junk", "功能词当词元"
    elif n_word >= 3:
        tier, why = "core", f"{n_word} 词共用"
    elif n_word == 2:
        tier, why = "usable", "两词共用"
    elif m["mtype"] == "free_base":
        tier, why = "free_word", "自由词基，只在一个词里出现（非词元）"
    elif m["mtype"] == "root":
        rk = recut(f)
        if rk:
            tier, why = "stem", f"词干，可再切为 {rk} + 词缀"
        elif backed:
            tier, why = "bound_single", "单例但词元表背书"
        else:
            tier, why = "stem", "单例且无背书（疑似词干/碎片）"
    else:
        if backed or has_gloss:
            tier, why = "bound_single", "单例但词元表背书"
        else:
            tier, why = "junk", "单例词缀且无背书"

    if pcons is not None and pcons < 0.8 and tier in ("core", "usable"):
        flag = f"位置不一致 {pcons:.0%}（类型可疑）"
    if m["mtype"] == "root" and is_free and n_word >= 2:
        flag = flag or "自由词，宜标 free_base"

    rows.append(dict(id=mid, form=f, canon=m["canon"], mtype=m["mtype"],
                     sense=m["sense"], gloss=(m["gloss"] or "")[:40],
                     n_word=n_word, n_use=n_use, n_neighbor=len(neighbors.get(mid, ())),
                     pos_cons="" if pcons is None else round(pcons, 2),
                     has_gloss=int(has_gloss), backed=int(backed),
                     is_free=int(is_free), variants=len(VARIANTS.get(mid, ())),
                     tier=tier, reason=why, flag=flag))

ORDER = {"core": 0, "usable": 1, "bound_single": 2, "stem": 3, "free_word": 4, "junk": 5}
rows.sort(key=lambda r: (ORDER[r["tier"]], -r["n_word"], r["form"]))

out = os.path.join(HERE, "out", "morpheme_validity.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

N = len(rows)
print(f"词元总数 {N}\n")
print("== 分档 ==")
for t, c in sorted(collections.Counter(r["tier"] for r in rows).items(),
                   key=lambda x: ORDER[x[0]]):
    print(f"  {t:13s} {c:5d}  {c/N*100:5.1f}%")

print("\n== 降级/成立原因 ==")
for k, c in collections.Counter(r["reason"] for r in rows).most_common(12):
    print(f"  {k:40s} {c:5d}  {c/N*100:5.1f}%")

print("\n== 有效性分层 ==")
eff = sum(1 for r in rows if r["tier"] in ("core", "usable", "bound_single"))
print(f"  有效词元 {eff} ({eff/N*100:.1f}%)  = core {sum(1 for r in rows if r['tier']=='core')}"
      f" + usable {sum(1 for r in rows if r['tier']=='usable')}"
      f" + bound_single {sum(1 for r in rows if r['tier']=='bound_single')}")
print(f"  非词元 {N-eff} ({(N-eff)/N*100:.1f}%)")

print("\n== 被引用词数分布 ==")
h = collections.Counter(min(r["n_word"], 10) for r in rows)
for k in sorted(h):
    print(f"  {k}{'+' if k==10 else ' '} 词: {h[k]:5d}")

print("\n== 类型可疑 ==")
for k, c in collections.Counter(r["flag"] for r in rows if r["flag"]).most_common(6):
    print(f"  {k:34s} {c:5d}")

print("\n== core TOP 25 ==")
for r in [x for x in rows if x["tier"] == "core"][:25]:
    print(f"  {r['form']:9s} {r['mtype']:8s} 词{r['n_word']:4d} 搭档{r['n_neighbor']:4d}  {r['gloss'][:26]}")

print("\n== stem 样例（词干被当成词元）==")
for r in [x for x in rows if x["tier"] == "stem"][:16]:
    print(f"  {r['form']:14s} {r['reason']}")

print("\n== free_word 样例 ==")
print("  " + ", ".join(r["form"] for r in [x for x in rows if x["tier"] == "free_word"][:24]))

print(f"\n写出 {out}")
