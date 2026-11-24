#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从「词根实验室」的既有产物构建端侧词库。

输入：
  ../词根实验室/out/candidates_50k.csv     词条 / 词性 / 中文释义 / 考试标签 / 词频
  ../词根实验室/product/data.json          3,984 条真实拆解（含词面区间 i）
  ../词根实验室/data/wordroot.txt          词根英文释义与来源语
  ../词根实验室/stage0/root_variants.json  拉丁词根 → 英语变体（带票数）
  ../词根实验室/product/wordparts.py       前后缀中文释义表
  curated.py                               人工精修样板

输出：
  out/lexicon.db   只读内容库（随包发布）
  out/user.db      用户库（可写，独立文件）
  out/build_report.md
"""
import csv, hashlib, json, os, re, shutil, sqlite3, sys, unicodedata
from datetime import datetime, timedelta, timezone

import curated as C

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, "..", "词根实验室"))
# 上游（词根实验室）仍在迭代，建库读 input/ 的快照，保证可复现
INPUT = os.path.join(HERE, "input") if os.path.isdir(os.path.join(HERE, "input")) else LAB
OUT = os.path.join(HERE, "out")
DB = os.path.join(OUT, "lexicon.db")
UDB = os.path.join(OUT, "user.db")
REPORT = os.path.join(OUT, "build_report.md")
TARGET_WORDS = 10000

sys.path.insert(0, INPUT if INPUT != LAB else os.path.join(LAB, "product"))
sys.path.insert(0, os.path.join(LAB, "stage0"))
import wordparts as wp  # noqa: E402


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s or "")
                if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z]", "", s)


def split_zh(zh):
    """ECDICT 释义按行拆义项，剥掉行首词性标记。"""
    out = []
    for line in re.split(r"\\n|\n", zh or ""):
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^((?:[a-z]{1,4}\.\s*)+)(.*)$", line)
        pos = m.group(1).strip() if m else None
        text = (m.group(2) if m else line).strip()
        if text:
            out.append((pos, text))
    return out[:6]


def seg_label(surface, role):
    if role == "prefix":
        return surface.rstrip("-") + "-"
    if role == "suffix":
        return "-" + surface.lstrip("-")
    return surface


def sha16(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# 外部数据
# ---------------------------------------------------------------------------
def load_words():
    rows = []
    with open(os.path.join(INPUT, "candidates_50k.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            w = (r["word"] or "").strip()
            if not re.fullmatch(r"[a-z][a-z'\-]*", w):
                continue
            rows.append(r)
            if len(rows) >= TARGET_WORDS:
                break
    return rows


def load_wordroot():
    try:
        return json.load(open(os.path.join(INPUT, "wordroot.txt"), encoding="utf-8"))
    except Exception:
        return {}


WORDROOT = load_wordroot()
WORDS_CSV = load_words()
DATA = json.load(open(os.path.join(INPUT, "data.json"), encoding="utf-8"))["words"]

# 词条集合 = 高频 10,000 ∪ 所有带拆解的词。
# 只取前 10,000 会让 60% 的词条没有拆解，核心功能空转；补上带分析的词才不浪费资产。
_full = {}
with open(os.path.join(INPUT, "candidates_50k.csv"), encoding="utf-8-sig") as _f:
    for _r in csv.DictReader(_f):
        _w = (_r["word"] or "").strip()
        if _w and _w not in _full:
            _full[_w] = _r
_have = {r["word"] for r in WORDS_CSV}
_extra = []
if not os.environ.get("STRICT_10K"):
    _extra = sorted((_full[w["w"]] for w in DATA if w["w"] in _full and w["w"] not in _have),
                    key=lambda r: int(r["rank"] or 0))
WORDS_CSV = WORDS_CSV + _extra
WORD_SET = {r["word"] for r in WORDS_CSV}
VARIANTS_JSON = json.load(open(os.path.join(INPUT, "root_variants.json"),
                               encoding="utf-8")).get("variants", {})

ECDICT_ZH = {}
for _r in WORDS_CSV:
    _z = split_zh(_r["zh"])
    if _z:
        ECDICT_ZH[_r["word"]] = _z[0][1]

EXAMS = {
    "zk": ("中考", "初中"), "gk": ("高考", "高中"),
    "cet4": ("四级", "大学"), "cet6": ("六级", "大学"), "ky": ("考研", "大学"),
    "toefl": ("托福", "出国"), "ielts": ("雅思", "出国"), "gre": ("GRE", "出国"),
}
ROOTISH = ("root", "free_base", "combining_form")

# 上游词表把 in / so / to / go 这类极短功能词滤掉了，但它们确实是独立的词。
# 少了这一层，within 里的 in 会被当成「词根」，进而和前缀 in- 混在一个词元视图里。
FUNCTION_WORDS = set("""
a am an and are as at be been being but by can could did do does doing for from
had has have having he her here hers him his how i if in into is it its just me
might more most must my no nor not now of on once only or other our out over own
same she should so some such than that the their them then there these they this
those through to too under up us very was we were what when where which while who
whom why will with would you your
""".split())


# ---------------------------------------------------------------------------
# 词元注册表：解决「同一形态归到哪个义项」
# 规则：只有唯一已审义项时才归并；同形多义一律落到 sense_no=0（义项未定）。
# ---------------------------------------------------------------------------
class MorphRegistry:
    def __init__(self):
        self.rows = {}
        self.by_form = {}
        self.by_norm = {}
        self.canon = {}          # 变体形 → 规范形（形态层面，不带义项）

    def _index(self, mid, n, mtype):
        self.by_form.setdefault((n, mtype), []).append(mid)
        self.by_norm.setdefault(n, []).append(mid)

    def add(self, mid, canonical, form_norm, mtype, sense_no, label, zh, en,
            origin, etymon, productivity, status, source, note):
        if mid in self.rows:
            return mid
        self.rows[mid] = dict(id=mid, canonical_form=canonical, form_norm=form_norm,
                              morpheme_type=mtype, sense_no=sense_no, sense_label=label,
                              gloss_zh=zh, gloss_en=en, origin_lang=origin,
                              origin_etymon=etymon, productivity=productivity,
                              status=status, source_id=source, note=note)
        self._index(mid, form_norm, mtype)
        return mid

    def _auto(self, form, mtype, origin=None, etymon=None):
        """建一个『义项未定』的形态级词元：sense_no = 0。"""
        n = norm(form)
        mid = f"M:{mtype}:{n}:0"
        if mid in self.rows:
            return mid
        canonical = {"prefix": f"{n}-", "suffix": f"-{n}"}.get(mtype, n)
        zh = en = None
        src = "SRC:RULE"
        if mtype in ("prefix", "suffix"):
            hit = wp.lookup(n, mtype)
            if hit:
                zh, en = hit["zh"], hit["en"]
        else:
            zh = wp.ROOT_ZH.get(n)
            hit = wp.lookup(n, "root")
            if hit:
                en = hit["en"]
                zh = zh or hit["zh"]
        if not zh and n in WORDROOT:
            zh = WORDROOT[n].get("meaning")
            src = "SRC:WORDROOT"
            origin = origin or ((WORDROOT[n].get("origin") or "").lower() or None)
        if not zh and n in ECDICT_ZH:
            zh = ECDICT_ZH[n]
            src = "SRC:ECDICT"
        return self.add(mid, canonical, n, mtype, 0, "义项未定", zh, en,
                        origin, etymon, None,
                        "verified" if zh else "provisional", src,
                        "形态级词元：义项未判定，待上下文消歧或人工复核")

    def resolve(self, form, role):
        n = norm(form)
        if not n:
            return None
        types = ("prefix",) if role == "prefix" else ("suffix",) if role == "suffix" else ROOTISH
        cands = []
        for t in types:
            cands += [self.rows[m] for m in self.by_form.get((n, t), [])]
        reviewed = [c for c in cands if c["sense_no"] >= 1]
        if len(reviewed) == 1:
            return reviewed[0]["id"]          # 唯一义项，可安全归并
        if reviewed:
            return self._auto(form, "root" if role == "root" else role)
        if cands:
            return cands[0]["id"]
        # 变体形（im / miss / il …）先归到规范形，再按规范形的义项规则处理，
        # 绝不因为拼写不同就新建一个「词元」。
        if n in self.canon and self.canon[n] != n and self.canon[n] not in getattr(self, "_visiting", set()):
            self._visiting = getattr(self, "_visiting", set()) | {n}
            return self.resolve(self.canon[n], role)
        mtype = {"prefix": "prefix", "suffix": "suffix"}.get(role)
        if not mtype:
            mtype = "free_base" if ((n in WORD_SET or n in FUNCTION_WORDS)
                                    and n == norm(form)) else "root"
        return self._auto(form, mtype)


# ---------------------------------------------------------------------------
# 建库
# ---------------------------------------------------------------------------
def fresh(path):
    for p in (path, path + "-wal", path + "-shm"):
        if os.path.exists(p):
            os.remove(p)


def build_lexicon():
    os.makedirs(OUT, exist_ok=True)
    fresh(DB)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys=ON")
    con.executescript(open(os.path.join(HERE, "schema.sql"), encoding="utf-8").read())

    # ---- 1. 来源 / 拼写规则 ----
    con.executemany("INSERT INTO sources(id,source_type,title,edition,author,year,url,license,"
                    "reliability,note) VALUES (?,?,?,?,?,?,?,?,?,?)", C.SOURCES)
    rule_id = {}
    for code, rtype, desc, frm, to, morph, ex in C.RULES:
        cur = con.execute("INSERT INTO spelling_rules(code,rule_type,description_zh,from_pattern,"
                          "to_pattern,applies_to_morpheme,example,source_id)"
                          " VALUES (?,?,?,?,?,?,?,'SRC:MANUAL')",
                          (code, rtype, desc, frm, to, morph, ex))
        rule_id[code] = cur.lastrowid

    # ---- 2. 词条 ----
    word_id, rows = {}, []
    for i, r in enumerate(WORDS_CSV, 1):
        wid = f"W{i:06d}"
        word_id[r["word"]] = wid
        rows.append((wid, r["word"], norm(r["word"]), (r["pos"] or "").strip() or None,
                     int(r["syllables"]) if (r["syllables"] or "").isdigit() else None))
    con.executemany("INSERT INTO words(id,lemma,lemma_norm,pos,syllables) VALUES (?,?,?,?,?)", rows)

    next_id = len(WORDS_CSV)
    for w in C.WORDS:
        wid = word_id.get(w["lemma"])
        if wid:
            con.execute("UPDATE words SET ipa=?, hyphenation=?, pos=COALESCE(?,pos) WHERE id=?",
                        (w.get("ipa"), w.get("hyphenation"), w.get("pos"), wid))
        else:
            next_id += 1
            wid = f"W{next_id:06d}"
            word_id[w["lemma"]] = wid
            con.execute("INSERT INTO words(id,lemma,lemma_norm,pos,ipa,hyphenation)"
                        " VALUES (?,?,?,?,?,?)",
                        (wid, w["lemma"], norm(w["lemma"]), w.get("pos"),
                         w.get("ipa"), w.get("hyphenation")))

    # ---- 3. 预登记词元（必须先于 analysis_parts 落库，否则外键失败） ----
    reg = MorphRegistry()
    for (mid, canonical, n, mtype, sense, label, zh, en, origin, etymon,
         prod, status, src, note) in C.MORPHEMES:
        reg.add(mid, canonical, n, mtype, sense, label, zh, en, origin, etymon,
                prod, status, src, note)

    pending = []                                     # (mid, form, type, cond, env, rule, conf, canon, src, note)

    # 3a. 人工变体：先登记「变体形 → 规范形」，后面自动导入才能归并
    for (mid, vform, vtype, cond, env, code, conf, canon, src, note) in C.VARIANTS:
        pending.append((mid, vform, vtype, cond, env, code, conf, canon, src, note))
        reg.canon.setdefault(norm(vform), reg.rows[mid]["form_norm"])

    # 3b. 从前后缀释义的括号注释里提取同化/缩略关系
    pat_a = re.compile(r"[（(]([a-z]+)-?\s*在\s*([^）)]*?)前[）)]")
    pat_b = re.compile(r"[（(]([a-z]+)-?\s*的同化[）)]")
    pat_c = re.compile(r"[（(]([a-z]+)-?\s*的缩略[）)]")
    for table, role in ((wp.PREFIX, "prefix"), (wp.SUFFIX, "suffix")):
        for form, (zh, _en) in table.items():
            key = norm(form)
            if not key:
                continue
            for pat, vtype in ((pat_a, "assimilation"), (pat_b, "assimilation"),
                               (pat_c, "abbreviation")):
                m = pat.search(zh or "")
                if not m:
                    continue
                parent = norm(m.group(1))
                if parent == key or parent not in table:
                    continue
                pm = reg.resolve(parent, role)
                if not pm:
                    continue
                cond = (f"在 {m.group(2).strip()} 前" if pat is pat_a
                        else "同化形式" if pat is pat_b else "缩略形式")
                pending.append((pm, form, vtype, cond, None, None, 0.75, 0,
                                "SRC:RULE", "由 wordparts 注释自动提取"))
                reg.canon.setdefault(key, reg.rows[pm]["form_norm"])
                break

    # 3c. 拉丁词根 → 英语变体（带票数），只收信息量足够的
    STOP = {r["word"] for r in WORDS_CSV[:300]}
    for etymon, info in VARIANTS_JSON.items():
        if not info.get("informative"):
            continue
        votes = info.get("votes") or {}
        main = norm(info.get("main") or etymon)
        ety = norm(etymon)
        if main == ety or main.endswith("o"):
            # 上游有时把拉丁原形（mitto / scribo）当规范形，取票数最高的英语形
            cands = [(norm(f), w) for f, w in votes.items()
                     if norm(f) and norm(f) != ety and len(norm(f)) >= 2]
            if cands:
                main = max(cands, key=lambda x: (x[1], len(x[0])))[0]
        if len(main) < 3 or main in STOP:
            continue
        if len(votes) < 2 and (info.get("conf") or 0) < 1.0:
            continue
        pm = reg.resolve(main, "root")
        for form, weight in votes.items():
            fn = norm(form)
            if not fn or fn == main or len(fn) < 2:
                continue
            pending.append((pm, form, "allomorph", f"与 {main} 同源（票数权重 {weight}）",
                            None, None, min(1.0, float(weight)), 0, "SRC:RULE",
                            f"由 root_variants 自动归并，源词 {etymon}"))
            reg.canon.setdefault(fn, reg.rows[pm]["form_norm"])

    # 3d. 自动拆解里的每个词元（此时变体映射已就绪，im → in）
    for w in DATA:
        for p in w.get("parts", []):
            mid = reg.resolve(p["s"] or p["l"], p["r"])
            row = reg.rows.get(mid) if mid else None
            if row and not row["gloss_zh"] and (p.get("zh") or p.get("en")):
                row["gloss_zh"] = p.get("zh") or p.get("en")
                row["status"] = "verified"

    # 3e. 同一形态 + 同一变体形只保留一条；优先归到已审义项
    best = {}
    for v in pending:
        key = (reg.rows[v[0]]["form_norm"], norm(v[1]))
        old = best.get(key)
        if old is None or (reg.rows[v[0]]["sense_no"] or 0) > (reg.rows[old[0]]["sense_no"] or 0):
            best[key] = v
    pending = list(best.values())

    con.executemany(
        "INSERT INTO morphemes(id,canonical_form,form_norm,morpheme_type,sense_no,sense_label,"
        "gloss_zh,gloss_en,origin_lang,origin_etymon,productivity,status,source_id,note)"
        " VALUES (:id,:canonical_form,:form_norm,:morpheme_type,:sense_no,:sense_label,"
        ":gloss_zh,:gloss_en,:origin_lang,:origin_etymon,:productivity,:status,:source_id,:note)",
        list(reg.rows.values()))

    # ---- 4. 变体 ----
    for (mid, vform, vtype, cond, env, code, conf, canon, src, note) in pending:
        con.execute("INSERT OR IGNORE INTO morpheme_variants(morpheme_id,variant_form,"
                    "variant_norm,variant_type,condition_note,phon_env,rule_id,confidence,"
                    "is_canonical,source_id,note) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (mid, vform, norm(vform), vtype, cond, env,
                     rule_id.get(code) if code else None, conf, canon, src, note))

    # ---- 5. 释义 / 词频 / 考试标签 ----
    defs, freqs, exams = [], [], []
    for r in WORDS_CSV:
        wid = word_id[r["word"]]
        for k, (pos, text) in enumerate(split_zh(r["zh"]), 1):
            defs.append((wid, "zh-Hans", k, pos, text, "SRC:ECDICT"))
        tags = (r.get("tag") or "").split()
        band = next((EXAMS[t][1] for t in ("zk", "gk", "cet4", "cet6", "ky") if t in tags), None)
        freqs.append((wid, int(r["rank"]) if (r["rank"] or "").isdigit() else None,
                      "ecdict", None, None, None, band,
                      int(r["collins"]) if (r["collins"] or "").isdigit() else None,
                      int(r["oxford"]) if (r["oxford"] or "").isdigit() else None,
                      "SRC:ECDICT"))
        for t in tags:
            if t in EXAMS:
                exams.append((wid, t, EXAMS[t][0], "2024", None, "SRC:EXAM"))
    con.executemany("INSERT INTO definitions(word_id,lang,sense_no,pos,definition,source_id)"
                    " VALUES (?,?,?,?,?,?)", defs)
    con.executemany("INSERT INTO frequencies(word_id,rank,corpus,zipf,per_million,cefr,"
                    "grade_band,collins,oxford,source_id) VALUES (?,?,?,?,?,?,?,?,?,?)", freqs)
    con.executemany("INSERT INTO exam_word_tags(word_id,exam_code,exam_name,list_version,"
                    "level,source_id) VALUES (?,?,?,?,?,?)", exams)

    # ---- 6. 分析 ----
    def insert_analysis(wid, lemma, a):
        cursor, spans = 0, []
        for surface, mid, role, gloss, aligned in a["parts"]:
            if aligned:
                idx = lemma.find(surface, cursor)
                if idx != cursor:
                    raise ValueError(f"分段对不齐：{lemma} 段 {surface!r} 期望 {cursor}，实际 {idx}")
                spans.append((cursor, cursor + len(surface)))
                cursor += len(surface)
            else:
                spans.append((None, None))
        if any(p[4] for p in a["parts"]) and cursor != len(lemma):
            raise ValueError(f"分段未覆盖完整词面：{lemma} {cursor}/{len(lemma)}")
        seg = " + ".join(seg_label(p[0], p[2]) for p in a["parts"])
        cur = con.execute(
            "INSERT INTO word_analyses(word_id,analysis_type,surface,segmentation,source_id,"
            "confidence,evidence_note,is_primary,is_type_primary,display_rank,review_status,"
            "method,reviewer) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (wid, a["type"], lemma, seg, a.get("source", "SRC:MANUAL"),
             a["confidence"], a["evidence"], 1 if a.get("primary") else 0,
             1 if a.get("type_primary") else 0, a.get("rank", 100),
             a["status"], a.get("method", "manual"), "curated"))
        aid = cur.lastrowid
        for i, (surface, mid, role, gloss, aligned) in enumerate(a["parts"]):
            s, e = spans[i]
            con.execute(
                "INSERT INTO analysis_parts(analysis_id,part_index,morpheme_id,surface_form,role,"
                "is_surface_aligned,start_offset,end_offset,gloss_zh,is_residue)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (aid, i, mid, surface, role, 1 if aligned else 0, s, e, gloss,
                 1 if role in ("residue", "linker") else 0))
        return aid

    curated_n = 0
    for w in C.WORDS:
        wid = word_id[w["lemma"]]
        for a in w["analyses"]:
            insert_analysis(wid, w["lemma"], a)
            curated_n += 1
        for lang, sense, text, ex, exzh in w.get("definitions", []):
            con.execute("INSERT OR IGNORE INTO definitions(word_id,lang,sense_no,definition,"
                        "example,example_translation,source_id)"
                        " VALUES (?,?,?,?,?,?,'SRC:MANUAL')",
                        (wid, lang, sense, text, ex, exzh))

    auto_n, bad_parts = 0, []
    for w in DATA:
        lemma = w["w"]
        wid = word_id.get(lemma)
        if not wid or not w.get("parts"):
            continue
        if con.execute("SELECT 1 FROM word_analyses WHERE word_id=?", (wid,)).fetchone():
            continue                                     # 该词已有人工精修，不再叠加规则分析
        parts = w["parts"]
        if any(p["i"][1] <= p["i"][0] for p in parts):
            bad_parts.append(lemma)                      # 上游数据有空段，跳过不硬改
            continue
        # 分段拼起来必须等于词面，才允许标区间；否则只展示分段、不做高亮
        aligned = "".join(p["s"] for p in parts) == lemma
        seg = " + ".join(seg_label(p["s"], p["r"]) for p in parts)
        glosses = "、".join(
            f'{seg_label(p["s"], p["r"])}（{p["zh"] or p["en"]}）' if (p["zh"] or p["en"])
            else f'{seg_label(p["s"], p["r"])}（缺释义）' for p in parts)
        conf = (0.82 if w["g"] == "A" else 0.62) + (0.05 if w["q"] else 0)
        status = "auto_verified" if (w["q"] and w["g"] == "A") else "needs_review"
        ev = (f"按词面切分：{glosses}；各段区间连续覆盖词面。" if aligned
              else f"按词面切分：{glosses}；词面与分段不逐字一致（拼写变化），故不标区间。")
        if w.get("tip"):
            ev += f"拼写变化：{w['tip']}。"
        if not w["q"]:
            ev += "部分词元缺释义，待补。"
        cur = con.execute(
            "INSERT INTO word_analyses(word_id,analysis_type,surface,segmentation,source_id,"
            "confidence,evidence_note,is_primary,is_type_primary,display_rank,review_status,method)"
            " VALUES (?,?,?,?,?,?,?,1,1,100,?,'rule')",
            (wid, "synchronic", lemma, seg, "SRC:RULE", round(conf, 3), ev, status))
        aid = cur.lastrowid
        cursor = 0
        for i, p in enumerate(parts):
            mid = reg.resolve(p["s"] or p["l"], p["r"])
            if aligned:
                s, e = cursor, cursor + len(p["s"])
                cursor = e
            else:
                s = e = None
            con.execute(
                "INSERT INTO analysis_parts(analysis_id,part_index,morpheme_id,surface_form,role,"
                "is_surface_aligned,start_offset,end_offset,gloss_zh,is_residue)"
                " VALUES (?,?,?,?,?,?,?,?,?,0)",
                (aid, i, mid, p["s"], p["r"], 1 if aligned else 0, s, e,
                 p["zh"] or p["en"] or None))
        auto_n += 1

    # ---- 7. 词间关系 ----
    rel_n, rel_skip = 0, []
    for w in C.WORDS:
        sid = word_id[w["lemma"]]
        for target, rtype, morph, strength, note in w.get("relations", []):
            tid = word_id.get(target)
            if not tid:
                rel_skip.append(f"{w['lemma']} → {target}（词条不在库内）")
                continue
            con.execute("INSERT OR IGNORE INTO word_relations(source_word_id,target_word_id,"
                        "relation_type,shared_morpheme_id,strength,source_id,note)"
                        " VALUES (?,?,?,?,?,'SRC:MANUAL',?)",
                        (sid, tid, rtype, morph, strength, note))
            rel_n += 1

    # 词族关系：上游 fam 只是候选，必须验证两个词在本库里真的共用某个词元，
    # 否则 missing（miss=错过）会被上游错误地并进 mit（送）词族。
    morphs = {}
    for wid, mid in con.execute(
            "SELECT a.word_id, p.morpheme_id FROM analysis_parts p"
            " JOIN word_analyses a ON a.id = p.analysis_id WHERE p.morpheme_id IS NOT NULL"):
        morphs.setdefault(wid, set()).add(mid)
    fam_n, fam_skip = 0, 0
    for w in DATA:
        sid = word_id.get(w["w"])
        if not sid:
            continue
        for other in w.get("fam", []):
            tid = word_id.get(other)
            if not tid or sid == tid or sid > tid:
                continue                                 # 无向边只存一条
            shared = morphs.get(sid, set()) & morphs.get(tid, set())
            if not shared:
                fam_skip += 1
                continue
            mid = sorted(shared)[0]
            if con.execute("SELECT 1 FROM word_relations WHERE source_id='SRC:MANUAL'"
                           " AND ((source_word_id=? AND target_word_id=?)"
                           "   OR (source_word_id=? AND target_word_id=?))",
                           (sid, tid, tid, sid)).fetchone():
                continue                                 # 已有精修关系，不叠加同族噪声
            con.execute("INSERT OR IGNORE INTO word_relations(source_word_id,target_word_id,"
                        "relation_type,shared_morpheme_id,strength,source_id,note)"
                        " VALUES (?,?,'word_family',?,0.6,'SRC:RULE',?)",
                        (sid, tid, mid, f"共用词元 {mid}"))
            fam_n += 1

    # ---- 8. 词形 ----
    form_n = 0
    with open(os.path.join(INPUT, "candidates_50k.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r.get("is_lemma") == "True" or not r.get("lemma"):
                continue
            wid = word_id.get(r["lemma"].strip())
            if not wid:
                continue
            con.execute("INSERT OR IGNORE INTO word_forms(word_id,form,form_type)"
                        " VALUES (?,?,'inflection')", (wid, r["word"].strip()))
            form_n += 1

    # ---- 9. 媒体 ----
    media_n = 0
    asset_dir = os.path.join(OUT, "assets", "media")
    os.makedirs(asset_dir, exist_ok=True)
    for (owner_type, owner_id, atype, lang, accent, rel, mime, lic, note) in C.MEDIA:
        src = os.path.join(INPUT, rel)
        if not os.path.exists(src):
            continue
        dst = os.path.join(asset_dir, os.path.basename(src))
        shutil.copy2(src, dst)
        con.execute("INSERT OR REPLACE INTO media_assets(id,owner_type,owner_id,asset_type,lang,"
                    "accent,rel_path,mime,bytes,checksum,license,downloaded)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,1)",
                    (f"A:{owner_id}:{atype}", owner_type, owner_id, atype, lang, accent,
                     f"assets/media/{os.path.basename(src)}", mime, os.path.getsize(dst),
                     sha16(dst), lic))
        media_n += 1

    # ---- 10. 版本信息 ----
    meta = {
        "schema_version": "1",
        "content_version": datetime.now().strftime("%Y.%m.%d"),
        "built_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source_snapshot": os.path.basename(INPUT),
        "word_count": str(len(WORDS_CSV)),
    }
    con.executemany("INSERT OR REPLACE INTO schema_meta(key,value) VALUES (?,?)", meta.items())

    # ---- 11. 全文检索 ----
    con.execute("INSERT INTO words_fts(lemma,gloss) SELECT w.lemma,"
                " ifnull((SELECT d.definition FROM definitions d WHERE d.word_id=w.id"
                " AND d.lang='zh-Hans' ORDER BY d.sense_no LIMIT 1),'') FROM words w")
    con.execute("INSERT INTO words_fts(words_fts) VALUES('optimize')")

    con.commit()
    con.execute("VACUUM")
    con.commit()
    con.close()
    return dict(curated=curated_n, auto=auto_n, relations=rel_n, fam=fam_n,
                rel_skip=rel_skip, forms=form_n, media=media_n,
                morphemes=len(reg.rows), variants=len(pending), bad_parts=bad_parts,
                fam_skip=fam_skip)


# ---------------------------------------------------------------------------
# 用户库
# ---------------------------------------------------------------------------
def build_user(word_id_map):
    fresh(UDB)
    con = sqlite3.connect(UDB)
    con.executescript(open(os.path.join(HERE, "schema_user.sql"), encoding="utf-8").read())
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    demo = [("impossible", "learning", 2.5, 1, 1, 0),
            ("exist", "review", 2.6, 3, 4, 0),
            ("inspect", "learning", 2.4, 1, 1, 0),
            ("submit", "new", 2.5, 0, 0, 0),
            ("mission", "mastered", 2.8, 21, 7, 0),
            ("transmit", "new", 2.5, 0, 0, 0)]
    for lemma, state, ease, ivl, reps, lapses in demo:
        wid = word_id_map.get(lemma)
        if not wid:
            continue
        due = (now + timedelta(days=ivl)).strftime("%Y-%m-%dT%H:%M:%SZ")
        con.execute("INSERT INTO user_progress(user_id,word_id,lemma,state,ease,interval_days,"
                    "due_at,reps,lapses,exposure_count,last_seen_at,is_favorite)"
                    " VALUES ('local',?,?,?,?,?,?,?,?,?,?,?)",
                    (wid, lemma, state, ease, ivl, due, reps, lapses, reps + 2, stamp,
                     1 if lemma == "exist" else 0))
    con.executemany("INSERT INTO user_events(user_id,word_id,event_type,grade,duration_ms,"
                    "payload,created_at) VALUES ('local',?,'grade',?,?,?,?)",
                    [(word_id_map["exist"], 4, 3200, '{"morpheme":"M:root:sist:1"}', stamp),
                     (word_id_map["mission"], 5, 2100, '{"morpheme":"M:root:mit:1"}', stamp)])
    con.execute("INSERT INTO user_meta(key,value) VALUES ('schema_version','1')")
    con.commit()
    con.close()


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------
def validate():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys=ON")
    q = lambda sql: con.execute(sql).fetchone()[0]
    checks = [("integrity_check", con.execute("PRAGMA integrity_check").fetchone()[0]),
              ("foreign_key_violations", len(con.execute("PRAGMA foreign_key_check").fetchall())),
              ("analyses_broken_span",
               q("SELECT COUNT(*) FROM v_analysis_span_check WHERE span_status='broken'")),
              ("analyses_no_primary",
               q("SELECT COUNT(*) FROM words w WHERE w.has_analysis=1 AND NOT EXISTS"
                 "(SELECT 1 FROM word_analyses a WHERE a.word_id=w.id AND a.is_primary=1)")),
              ("analyses_empty_evidence",
               q("SELECT COUNT(*) FROM word_analyses WHERE length(trim(evidence_note))=0")),
              ("parts_without_morpheme",
               q("SELECT COUNT(*) FROM analysis_parts p JOIN word_analyses a ON a.id=p.analysis_id"
                 " WHERE p.morpheme_id IS NULL AND p.role NOT IN ('whole','residue','linker')"
                 " AND a.analysis_type NOT IN ('etymological','folk','whole')")),
              ("morphemes_without_gloss",
               q("SELECT COUNT(*) FROM morphemes WHERE gloss_zh IS NULL")),
              ("multi_primary_violation",
               q("SELECT COUNT(*) FROM (SELECT word_id FROM word_analyses WHERE is_primary=1"
                 " GROUP BY word_id HAVING COUNT(*)>1)"))]
    cur = con.execute("SELECT * FROM v_quality_panel")
    panel = dict(zip([d[0] for d in cur.description], cur.fetchone()))
    db_mb = os.path.getsize(DB) / 1048576
    con.close()
    return panel, checks, db_mb


def write_report(stats, panel, checks, db_mb):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    L = ["# 端侧词库构建报告", "", f"生成时间：{now}", "",
         f"内容库 `out/lexicon.db`：**{db_mb:.2f} MB**（SQLite 单文件，可直接随包发布）", "",
         "## 规模", "", "| 指标 | 数量 |", "|---|---|"]
    for k in ("words_total", "words_analyzed", "words_unanalyzed", "analyses_total",
              "analyses_primary", "morphemes_total", "variants_total", "relations_total"):
        L.append(f"| {k} | {panel[k]:,} |")
    L += [f"| 人工精修分析 | {stats['curated']} |",
          f"| 规则导入分析 | {stats['auto']:,} |",
          f"| 词元（含义项未定） | {stats['morphemes']:,} |",
          f"| 变体（含自动归并） | {stats['variants']:,} |",
          f"| 词族关系（自动） | {stats['fam']:,} |",
          f"| 词族候选被否（无共用词元） | {stats['fam_skip']:,} |",
          f"| 词形（屈折） | {stats['forms']:,} |",
          f"| 媒体资源 | {stats['media']} |",
          f"| 因上游空段跳过 | {len(stats['bad_parts'])} |", "",
          "## 一致性校验", "", "| 检查项 | 结果 |", "|---|---|"]
    for k, v in checks:
        L.append(f"| {k} | {'OK' if v in (0, 'ok') else '**' + str(v) + '**'} |")
    if stats["bad_parts"]:
        L += ["", "## 因上游数据空段跳过的词", "",
              ", ".join(stats["bad_parts"])]
    if stats["rel_skip"]:
        L += ["", "## 被跳过的人工关系（目标词不在库内）", ""]
        L += [f"- {x}" for x in stats["rel_skip"]]
    L += ["", "## 质量分布", "",
          f"- 待复核分析：{panel['analyses_needs_review']:,} / {panel['analyses_total']:,}",
          f"- 低置信（<0.6）分析：{panel['analyses_low_confidence']:,}",
          f"- 未拆解词条：{panel['words_unanalyzed']:,} / {panel['words_total']:,}（诚实留空，不硬拆）"]
    open(REPORT, "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    print(f"词表 {len(WORDS_CSV):,} 条，拆解 {len(DATA):,} 条，变体源 {len(VARIANTS_JSON):,} 组")
    stats = build_lexicon()
    con = sqlite3.connect(DB)
    wmap = dict(con.execute("SELECT lemma,id FROM words"))
    con.close()
    build_user(wmap)
    panel, checks, db_mb = validate()
    write_report(stats, panel, checks, db_mb)
    print(f"完成：{DB}  {db_mb:.2f} MB")
    for k, v in checks:
        print(f"  {k}: {v}")
