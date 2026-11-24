#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""用 v0.3 清理表重建词元库（min_morpheme_v03）。

输入
  \\tsclient\\D\\min_morpheme_core_v0.3_cleaned.csv   人工清理后的核心表（489 行）
  out/split.db :: min_morpheme                      v2 库存（提供自由词基 + 匹配策略列）
  v03_fix.json                                      补释义 / 合并重复 / 隔离裁定

三件事
  ① v0.3 表是**内容**的权威：词面、类型、槽位、释义、变体、义项拆分、类型改判
  ② v2 表是**策略**的权威：auto_match / match_scope / verified_words / variant_of
     —— v0.3 的列里没有这些，直接用它会把 -me / -le / for- 的裁定全部丢掉
  ③ 隔离原因若只是「释义缺失」，补释义后恢复；若为重复/同形/证据不足，保持隔离

输出
  out/split.db :: min_morpheme_v03
"""
import collections
import csv
import json
import os
import re
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "split.db")
V03 = r"\\tsclient\D\min_morpheme_core_v0.3_cleaned.csv"
FIX = os.path.join(HERE, "v03_fix.json")

ROOTISH = ("root", "combining_form", "free_morpheme", "compound_member", "free_base", "bound_root")


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def toi(x, d=0):
    try:
        return int(float(str(x).strip()))
    except (TypeError, ValueError):
        return d


def family(mtype):
    if mtype in ("prefix", "suffix", "inflection"):
        return mtype
    return "rootish"


RANK = {}
for r in csv.DictReader(open(os.path.join(HERE, "input", "candidates_50k.csv"),
                             encoding="utf-8-sig")):
    try:
        RANK[r["word"]] = int(r["rank"])
    except (TypeError, ValueError):
        pass

db = sqlite3.connect(DB)
db.row_factory = sqlite3.Row
prev = [dict(r) for r in db.execute("select * from min_morpheme")]
PREV_FAM = {(r["form"], family(r["mtype"])): r for r in prev}
PREV_FORM = collections.defaultdict(list)
for r in prev:
    PREV_FORM[r["form"]].append(r)

FIXJ = json.load(open(FIX, encoding="utf-8"))
GLOSS = FIXJ["gloss_fill"]
MERGE = FIXJ["merge_duplicate"]
KEEPQ = FIXJ["keep_quarantine"]
REVIVE = FIXJ["revive"]
PATCH = FIXJ.get("gloss_patch", {})

rows = list(csv.DictReader(open(V03, encoding="utf-8-sig")))
print("v0.3 原始行 %d" % len(rows))

# ---------------------------------------------------------------- ① 合并重复
dropped_dup = []
out_rows = []
for r in rows:
    f, t = r["form"], r["mtype"]
    m = MERGE.get(f)
    if m and t != m["into"]:
        dropped_dup.append("%s:%s（并入 %s）" % (t, f, m["into"]))
        continue
    out_rows.append(r)
rows = out_rows

# ---------------------------------------------------------------- ①b 新增词元
# v03_fix.json :: add_morpheme —— 审计发现缺口时补入（如 particular 拆到最小
# 需要的 -icul- / -ar）。补进来的行与 CSV 行同构，走同一条 auto_of 流程。
added_rows = []
for r in FIXJ.get("add_morpheme", []):
    if any(x["form"] == r["form"] and x["mtype"] == r["mtype"] for x in rows):
        continue
    rows.append(dict(r))
    added_rows.append("%s:%s" % (r["form"], r["mtype"]))
if added_rows:
    print("新增词元 %d 条：%s" % (len(added_rows), "、".join(added_rows)))

# ---------------------------------------------------------------- ② 补释义
filled = []
for r in rows:
    if (r["gloss_zh"] or "").strip():
        continue
    g = GLOSS.get(r["form"])
    if g:
        r["gloss_zh"] = g["zh"]
        r["gloss_en"] = g["en"]
        r["_filled"] = "1"
        filled.append(r["form"])

# ---------------------------------------------------------------- ②b 修正释义
# 覆盖式补丁：v0.3 有若干后缀只标了一种词性（-al 只写形容词），
# 会把 proposal / secretary 这类正确切分挡在词性闸门外。
patched = []
for r in rows:
    p = PATCH.get("%s:%s" % (r["form"], r["mtype"]))
    if not p:
        continue
    if (r["gloss_zh"] or "").strip() == p["zh"]:
        continue
    r["gloss_zh"] = p["zh"]
    r["gloss_en"] = p["en"]
    patched.append("%s:%s" % (r["form"], r["mtype"]))
print("释义修正 %d 条：%s" % (len(patched), "、".join(patched)))

# ---------------------------------------------------------------- ③ 定 auto_match
def auto_of(r):
    key_t = "%s:%s" % (r["form"], r["mtype"])
    if key_t in KEEPQ or r["form"] in KEEPQ:
        return 0, KEEPQ.get(key_t) or KEEPQ.get(r["form"])
    if r["id"] in REVIVE:
        return 1, REVIVE[r["id"]]
    p = PREV_FAM.get((r["form"], family(r["mtype"])))
    if p and p["auto_match"] == 0:
        return 0, p["note_zh"] or "v2 已停用"
    if r["wheel_ready"] == "1":
        return 1, ""
    note = r["review_note"] or ""
    if "释义" in note and (r["gloss_zh"] or "").strip():
        # v0.3 已经把释义补齐，但隔离标记没跟着翻——问题已消除，恢复
        return 1, "原隔离理由（释义缺失）已在 v0.3 补齐，恢复自动匹配"
    if r.get("_filled"):
        return 1, "原隔离理由为释义缺失，本轮已补释义"
    return 0, note


recs = []
for r in rows:
    am, why = auto_of(r)
    p = PREV_FAM.get((r["form"], family(r["mtype"])))
    if p is None and len(PREV_FORM.get(r["form"], [])) == 1:
        p = PREV_FORM[r["form"]][0]
    recs.append(dict(
        id=r["id"], form=r["form"], canonical=r["canonical"], mtype=r["mtype"],
        slot=r["slot"], gloss_zh=r["gloss_zh"], gloss_en=r["gloss_en"],
        sense_ids=r["sense_ids"], sense_ambiguous=toi(r["sense_ambiguous"]),
        n_word=toi(r["n_word"]), rank=RANK.get(r["form"]),
        productivity="", origin_lang="", variants=r["variants"],
        legacy_ids=r["legacy_ids"],
        free_standing=toi(r["free_standing"]), derived=0, derived_from="",
        auto_match=am, match_scope=(p or {}).get("match_scope", "any"),
        verified_words=(p or {}).get("verified_words", ""),
        etymon=(p or {}).get("etymon", ""),
        note_zh=why or (p or {}).get("note_zh", ""),
        review_status=r["review_status"], variant_of=(p or {}).get("variant_of", ""),
        src="v0.3", wheel_ready=toi(r["wheel_ready"], 1), v03_status=r["review_status"],
        v03_note=r["review_note"], gloss_filled=toi(r.get("_filled"), 0),
    ))

# ---------------------------------------------------------------- ③b 匹配范围修正
# 有些词元形态太短（it / ter），只在明确词例里认，不做通用匹配：
#   it（走）确实是 exit / transit / initial / ambition 的词根（拉丁 ire），
#   但 credit / profit / visit / edit / suit / limit 里的 -it 只是碰巧同形。
SCOPE_PATCH = FIXJ.get("scope_patch", {})
for r in recs:
    p = SCOPE_PATCH.get(r["id"])
    if not p:
        continue
    r["match_scope"] = p.get("scope", r["match_scope"])
    r["verified_words"] = p.get("words", r["verified_words"])
    if p.get("note"):
        r["note_zh"] = p["note"]
print("匹配范围修正 %d 条：%s" % (
    sum(1 for r in recs if r["id"] in SCOPE_PATCH),
    "、".join(sorted(SCOPE_PATCH))))

# ---------------------------------------------------------------- ③c 字段级修正
# 把「看着像独立词元、其实只是某个既有词元的变体」的条目改登记为变体：
#   -icul  = 拉丁指小后缀 -culus/-cula 的 -i- 扩展形，-i- 只是连接元音
#   -ar    = 拉丁 -alis 在含 l 词干后的异化形 -aris
# 只改元数据（variant_of / 释义 / 备注），不动 auto_match，所以切分结果不变。
FIELD_PATCH = FIXJ.get("field_patch", {})
patched = []
for r in recs:
    p = FIELD_PATCH.get(r["id"])
    if not p:
        continue
    for k, v in p.items():
        if k in r:
            r[k] = v
    patched.append("%s→%s" % (r["form"], p.get("variant_of", "-")))
if patched:
    print("字段级修正 %d 条：%s" % (len(patched), "、".join(patched)))

# ---------------------------------------------------------------- ④ 自由词基（v2 原样带过来）
core_forms = {(r["form"], r["mtype"]) for r in recs}
added_free = 0
for p in prev:
    if p["mtype"] != "free_base":
        continue
    recs.append(dict(
        id=p["id"], form=p["form"], canonical=p["canonical"], mtype="free_base",
        slot=p["slot"], gloss_zh=p["gloss_zh"], gloss_en=p["gloss_en"],
        sense_ids=p["sense_ids"], sense_ambiguous=p["sense_ambiguous"],
        n_word=p["n_word"], rank=p["rank"], productivity=p["productivity"],
        origin_lang=p["origin_lang"], variants=p["variants"],
        legacy_ids=p["legacy_ids"], free_standing=p["free_standing"],
        derived=p["derived"], derived_from=p["derived_from"],
        auto_match=p["auto_match"], match_scope=p["match_scope"],
        verified_words=p["verified_words"], etymon=p["etymon"],
        note_zh=p["note_zh"], review_status=p["review_status"],
        variant_of=p["variant_of"], src="v2_free", wheel_ready=1,
        v03_status="", v03_note="", gloss_filled=0))
    added_free += 1

# ---------------------------------------------------------------- ⑤ 屈折词尾（v0.3 表未含）
added_infl = 0
for p in prev:
    if p["mtype"] != "inflection":
        continue
    recs.append(dict(
        id=p["id"], form=p["form"], canonical=p["canonical"], mtype="inflection",
        slot=p["slot"], gloss_zh=p["gloss_zh"], gloss_en=p["gloss_en"],
        sense_ids=p["sense_ids"], sense_ambiguous=p["sense_ambiguous"],
        n_word=p["n_word"], rank=p["rank"], productivity=p["productivity"],
        origin_lang=p["origin_lang"], variants=p["variants"],
        legacy_ids=p["legacy_ids"], free_standing=p["free_standing"],
        derived=0, derived_from="", auto_match=p["auto_match"],
        match_scope=p["match_scope"], verified_words=p["verified_words"],
        etymon=p["etymon"], note_zh=p["note_zh"],
        review_status=p["review_status"], variant_of=p["variant_of"],
        src="v2_inflection", wheel_ready=1, v03_status="", v03_note="",
        gloss_filled=0))
    added_infl += 1

# ---------------------------------------------------------------- 落库
COLS = ["id", "form", "canonical", "mtype", "slot", "gloss_zh", "gloss_en",
        "sense_ids", "sense_ambiguous", "n_word", "rank", "productivity",
        "origin_lang", "variants", "legacy_ids", "free_standing", "derived",
        "derived_from", "auto_match", "match_scope", "verified_words", "etymon",
        "note_zh", "review_status", "variant_of", "src", "wheel_ready",
        "v03_status", "v03_note", "gloss_filled"]

db.executescript("""
DROP TABLE IF EXISTS min_morpheme_v03;
CREATE TABLE min_morpheme_v03 (
  id TEXT PRIMARY KEY, form TEXT NOT NULL, canonical TEXT, mtype TEXT NOT NULL,
  slot TEXT NOT NULL, gloss_zh TEXT, gloss_en TEXT, sense_ids TEXT,
  sense_ambiguous INTEGER DEFAULT 0, n_word INTEGER DEFAULT 0, rank INTEGER,
  productivity TEXT, origin_lang TEXT, variants TEXT, legacy_ids TEXT,
  free_standing INTEGER DEFAULT 0, derived INTEGER DEFAULT 0, derived_from TEXT,
  auto_match INTEGER DEFAULT 1, match_scope TEXT DEFAULT 'any',
  verified_words TEXT, etymon TEXT, note_zh TEXT, review_status TEXT,
  variant_of TEXT, src TEXT, wheel_ready INTEGER DEFAULT 1,
  v03_status TEXT, v03_note TEXT, gloss_filled INTEGER DEFAULT 0
);
CREATE INDEX ix_v03_form ON min_morpheme_v03(form, mtype);
CREATE INDEX ix_v03_auto ON min_morpheme_v03(auto_match);
""")
seen, uniq = set(), []
for r in recs:
    if r["id"] in seen:
        continue
    seen.add(r["id"])
    uniq.append(r)
db.executemany("insert into min_morpheme_v03 (%s) values (%s)"
               % (",".join(COLS), ",".join(":" + c for c in COLS)), uniq)
db.commit()

# ---------------------------------------------------------------- 报告
N = len(uniq)
print("合并重复 %d：%s" % (len(dropped_dup), "、".join(dropped_dup)))
print("补释义 %d 条：%s" % (len(filled), " ".join(filled)))
print("补入自由词基 %d　补入屈折 %d" % (added_free, added_infl))
print("\n== 按类型 ==")
for t, c in collections.Counter(r["mtype"] for r in uniq).most_common():
    print("  %-15s %5d" % (t, c))
print("\n== 按来源 ==")
for t, c in collections.Counter(r["src"] for r in uniq).most_common():
    print("  %-15s %5d" % (t, c))
core = [r for r in uniq if r["src"] == "v0.3"]
print("\n核心 %d 条：可自动匹配 %d　停用 %d" %
      (len(core), sum(1 for r in core if r["auto_match"]), sum(1 for r in core if not r["auto_match"])))
print("  停用清单：" + " ".join("%s(%s)" % (r["form"], r["mtype"]) for r in core if not r["auto_match"]))
print("  带白名单 %d　带词源 %d　带说明 %d" %
      (sum(1 for r in uniq if r["match_scope"] == "listed"),
       sum(1 for r in uniq if r["etymon"]), sum(1 for r in uniq if r["note_zh"])))
print("\n写出 %s :: min_morpheme_v03（%d 行 × %d 列）" % (DB, N, len(COLS)))
