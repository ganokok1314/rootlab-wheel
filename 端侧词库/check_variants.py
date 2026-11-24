#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
变体规则校验：用 variants_rules.json 检查 lexicon.db 是否守规矩。

查五件事：
  V1 类型闸门   段 role 与词元类型不符
  V2 槽位闸门   prefix 不在词首 / suffix 不在词尾
  V3 环境闸门   同化变体出现，但后继首音不满足条件
  V4 唯一闸门   同一个 (form,type) 指向多个词元
  V5 语义闸门   已被判定为「同源非变体」的条目仍在变体表里
"""
import csv, os, re, json, sqlite3, collections

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "lexicon.db")
RULES = json.load(open(os.path.join(HERE, "variants_rules.json"), encoding="utf-8"))

conn = sqlite3.connect(DB)

# 规则索引：(form, type) -> canonical
VAR2CANON = {}
CANON2VAR = {}
for r in RULES["rules"]:
    if not r.get("canonical"):
        continue
    for v in r.get("variants", []):
        form = v["form"]
        if ">" in form:          # 正字法规则不是形态变体
            continue
        VAR2CANON[(form, r["type"])] = (r["canonical"], r["code"], v.get("env", ""))
        CANON2VAR.setdefault((r["canonical"], r["type"]), []).append((form, v.get("env", "")))

REJECT = {(x["morpheme"], x["variant"]) for x in RULES.get("rejected", [])}

# ---------------------------------------------------------------- 取数
MORPH = {r[0]: dict(form=r[1], mtype=r[2], gloss=r[3], src=r[4])
         for r in conn.execute(
             "select id, form_norm, morpheme_type, gloss_zh, source_id from morphemes")}

PARTS = conn.execute(
    """select p.id, p.analysis_id, p.part_index, p.surface_form, p.role,
              p.morpheme_id, w.lemma, a.segmentation
       from analysis_parts p
       join word_analyses a on a.id = p.analysis_id
       join words w on w.id = a.word_id""").fetchall()

NPARTS = dict(conn.execute(
    "select analysis_id, count(*) from analysis_parts group by 1"))

def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())

# ---------------------------------------------------------------- 校验
findings = []

# V1 / V2：role 与类型不符
for pid, aid, pi, surf, role, mid, lemma, seg in PARTS:
    if not mid:
        continue
    m = MORPH.get(mid)
    if not m:
        continue
    mt, n = m["mtype"], NPARTS.get(aid, 1)
    if role in ("prefix", "suffix") and role != mt:
        findings.append(dict(kind="V1 类型不符", word=lemma, seg=seg,
                             surface=surf, role=role, morpheme=mid,
                             detail=f"段是 {role}，词元是 {mt}"))
    elif mt == "prefix" and pi != 0:
        findings.append(dict(kind="V2 槽位不符", word=lemma, seg=seg,
                             surface=surf, role=role, morpheme=mid,
                             detail=f"prefix 出现在第 {pi} 段（共 {n} 段）"))
    elif mt == "suffix" and pi != n - 1:
        findings.append(dict(kind="V2 槽位不符", word=lemma, seg=seg,
                             surface=surf, role=role, morpheme=mid,
                             detail=f"suffix 出现在第 {pi} 段（共 {n} 段）"))

# V3：同化变体的后继首音不满足（只查字母型 env；vowel/consonant 单独处理）
VOWEL = set("aeiou")
CLASS_ENV = {"vowel", "consonant", "latin", "participle", "unstressed", "noun",
             "adj", "french", "english", "greek", "latin_stem"}

def env_ok(env, nxt):
    if not nxt:
        return True
    if env == "vowel":
        return nxt[0] in VOWEL
    if env == "consonant":
        return nxt[0] not in VOWEL
    return any(nxt.startswith(e) for e in env.split("|"))

for pid, aid, pi, surf, role, mid, lemma, seg in PARTS:
    if not mid or role != "prefix":
        continue
    f = norm(surf)
    hit = VAR2CANON.get((f, "prefix"))
    if not hit:
        continue
    canon, code, env = hit
    if not env or env in CLASS_ENV:
        continue
    nxt = ""
    for _p, _a, pj, s2, _r, _m, _w, _s in PARTS:
        if _a == aid and pj == pi + 1:
            nxt = norm(s2)
            break
    if not env_ok(env, nxt):
        findings.append(dict(kind="V3 环境不符", word=lemma, seg=seg,
                             surface=surf, role=role, morpheme=mid,
                             detail=f"{code} 要求后继 ∈ {env}，实际 {nxt}"))

# V4：同一 (form,type) 多个词元
for (form, mt), ids in collections.Counter().items():
    pass
dup = collections.defaultdict(list)
for mid, m in MORPH.items():
    dup[(m["form"], m["mtype"])].append(mid)
for (form, mt), ids in dup.items():
    if len(ids) > 1:
        findings.append(dict(kind="V4 同形重复词元", word="", seg="",
                             surface=form, role=mt, morpheme=" | ".join(ids),
                             detail=f"{len(ids)} 个 {mt} 共用形式 {form}"))

# V4b：变体表里一个 variant 指向多个词元
for vn, ids in conn.execute(
        """select variant_norm, group_concat(mid, ' | ') from (
             select distinct variant_norm, morpheme_id as mid from morpheme_variants
           ) group by 1 having count(*) > 1"""):
    findings.append(dict(kind="V4 变体多指向", word="", seg="",
                         surface=vn, role="", morpheme=ids,
                         detail="同一变体形指向多个词元"))

# V5：已判死的变体仍在表里
for mid, vf in conn.execute("select morpheme_id, variant_norm from morpheme_variants"):
    if (mid, vf) in REJECT:
        findings.append(dict(kind="V5 应废弃变体", word="", seg="",
                             surface=vf, role="", morpheme=mid,
                             detail="同源非变体 / 错切产物"))

# 额外：段的 surface 既不是规范形也不是已登记变体 —— 说明变体表漏登记
UNREG = collections.Counter()
for pid, aid, pi, surf, role, mid, lemma, seg in PARTS:
    if not mid:
        continue
    m = MORPH.get(mid)
    if not m or m["mtype"] not in ("prefix", "suffix", "root"):
        continue
    f, cf = norm(surf), m["form"]
    if f == cf:
        continue
    if (f, m["mtype"]) in VAR2CANON:
        continue
    UNREG[(m["mtype"], cf, f)] += 1
for (mt, cf, f), c in UNREG.most_common(40):
    findings.append(dict(kind="未登记变体", word="", seg="", surface=f, role=mt,
                         morpheme=cf, detail=f"{c} 次：{cf} ← {f}"))

# V7：规范形与高频词面不符（-al 被写成 ad、-e 被写成 ex 这类）
SURF = collections.defaultdict(collections.Counter)
for mid, s in conn.execute(
        "select morpheme_id, surface_form from analysis_parts where morpheme_id is not null"):
    SURF[mid][norm(s)] += 1
for mid, cnt in SURF.items():
    m = MORPH.get(mid)
    if not m or not cnt:
        continue
    top, n = cnt.most_common(1)[0]
    if top and top != m["form"] and n >= 2:
        findings.append(dict(kind="V7 规范形不符", word="", seg="",
                             surface=top, role=m["mtype"], morpheme=mid,
                             detail=f"form_norm={m['form']}，实际词面 {top} {n}/{sum(cnt.values())}"))

# ---------------------------------------------------------------- 输出
out = os.path.join(HERE, "out", "variant_violations.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["kind", "word", "seg", "surface",
                                       "role", "morpheme", "detail"])
    w.writeheader()
    w.writerows(findings)

print(f"段总数 {len(PARTS)}　规则 {len(RULES['rules'])} 条　问题 {len(findings)}\n")
print("== 按类型 ==")
for k, c in collections.Counter(f["kind"] for f in findings).most_common():
    print(f"  {k:16s} {c:5d}")

print("\n== V1/V2 样例（段类型与词元类型不符）==")
for f in [x for x in findings if x["kind"].startswith(("V1", "V2"))][:12]:
    print(f"  {f['word']:14s} {f['seg'][:26]:26s} {f['surface']:6s} {f['detail']}")

print("\n== V3 样例（同化环境不符）==")
for f in [x for x in findings if x["kind"] == "V3 环境不符"][:12]:
    print(f"  {f['word']:14s} {f['surface']:6s} {f['detail']}")

print("\n== V4 同形重复（按类型）==")
v4 = [x for x in findings if x["kind"].startswith("V4")]
print(f"  共 {len(v4)} 组")
for f in v4[:10]:
    print(f"  {f['surface']:12s} {f['detail']}")

print("\n== V5 应废弃 ==")
for f in [x for x in findings if x["kind"].startswith("V5")]:
    print(f"  {f['morpheme']:26s} ← {f['surface']:10s} {f['detail']}")

print("\n== 未登记变体 TOP 12（变体表漏登记）==")
for f in [x for x in findings if x["kind"] == "未登记变体"][:12]:
    print(f"  {f['role']:7s} {f['morpheme']:12s} ← {f['surface']:10s} {f['detail']}")

print(f"\n写出 {out}")
