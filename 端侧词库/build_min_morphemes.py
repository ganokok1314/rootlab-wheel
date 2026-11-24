#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
建「单一含义最小词元」库存

筛选口径（变体规则与最小词元筛选.md 的 T1–T5 + 七道闸门）：
  T1 有引用      n_word ≥ 1
  T2 有义        gloss 非空，或被词缀/词根表背书
  T3 不是词干    单例 root 若可再切出「已知词根 + 词缀」→ 排除
  T4 不是屈折形  -ing/-ed/-s/-er/-est 且基词在词表 → 排除（交给切分器）
  T5 单义        同一 (form,type) 只留一行，多义记 sense_ids + ambiguous
  V7 规范形      规范形取该词元最高频的词面（-al 不再叫 ad，-e 不再叫 ex）

自由词基判据不同：**自由词天然是自由语素**，只要是真实英语词、非屈折形就保留，
不要求 n_word ≥ 2（shelf 只出现在 bookshelf 里，但它确实是语素）。

输出：out/split.db 的 min_morpheme 表
"""
import csv, os, re, sys, json, sqlite3, collections

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "lexicon.db")
SPLIT_DB = os.path.join(HERE, "out", "split.db")
sys.path.insert(0, os.path.join(HERE, "input"))

import wordparts as wp

lex = sqlite3.connect(DB)
lex.row_factory = sqlite3.Row


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


# ---------------------------------------------------------------- 外部词表
AFFIX = set()
for tbl in ("PREFIX", "SUFFIX", "GREEK", "LATIN_SUFFIX"):
    AFFIX |= {norm(k) for k in getattr(wp, tbl, {})}
ROOTS = {norm(k) for k in getattr(wp, "ROOT_ZH", {})}
FAM = {}
for _i, (k, v) in enumerate(json.load(open(os.path.join(HERE, "input", "wordroot.txt"),
                                          encoding="utf-8")).items()):
    for f in [k] + (v.get("synonyms") or "").split(","):
        for one in re.split(r"[,/]", f):
            n = norm(one)
            if len(n) >= 3:
                ROOTS.add(n)
                FAM.setdefault(n, _i)
ROOTS -= AFFIX

EC = {}
for r in csv.DictReader(open(os.path.join(HERE, "input", "candidates_50k.csv"),
                             encoding="utf-8-sig")):
    EC[r["word"]] = r

FUNC = set("""a am an and are as at be been being but by can could did do does doing for
from had has have having he her here hers him his how i if in into is it its just me
might more most must my no nor not now of on once only or other our out over own same
she should so some such than that the their them then there these they this those
through to too under up us very was we were what when where which while who whom why
will with would you your""".split())

INFL = ("ings", "ing", "ied", "ies", "ed", "es", "s", "er", "est")

ADJ_POS = ("adj.", "adv.", "a.")


def base_of(form):
    """屈折形判定。-er/-est 只在形容词/副词（比较级）时算屈折：
    bigger←big 是屈折，butter/farmer/teacher 是派生名词，不能当屈折剔掉。"""
    for s in INFL:
        if form.endswith(s) and len(form) - len(s) >= 3:
            if s == "s" and form.endswith("ss"):   # class/glass/press 的 ss 不是复数
                continue
            if s in ("er", "est"):
                if (EC.get(form, {}).get("pos") or "") not in ADJ_POS:
                    continue
            b = form[:-len(s)]
            for cand in (b, b + "e", b + "y"):
                if cand in EC:
                    return cand
            if len(b) > 2 and b[-1] == b[-2] and b[:-1] in EC:
                return b[:-1]
    return None

# ---------------------------------------------------------------- 语料统计
n_word = dict(lex.execute(
    """select p.morpheme_id, count(distinct a.word_id)
       from analysis_parts p join word_analyses a on a.id = p.analysis_id
       where p.morpheme_id is not null group by 1"""))

surf = collections.defaultdict(collections.Counter)
for mid, s in lex.execute(
        "select morpheme_id, surface_form from analysis_parts where morpheme_id is not null"):
    surf[mid][norm(s)] += 1

MORPH = [dict(r) for r in lex.execute(
    """select id, canonical_form, form_norm, morpheme_type, sense_no, sense_label,
              gloss_zh, gloss_en, productivity, status, origin_lang, origin_etymon
       from morphemes""")]
BY_ID = {m["id"]: m for m in MORPH}

# ---------------------------------------------------------------- 变体索引
RULES = json.load(open(os.path.join(HERE, "variants_rules.json"), encoding="utf-8"))
REJECT = {(x["morpheme"], x["variant"]) for x in RULES.get("rejected", [])}

CANON2VAR = collections.defaultdict(list)      # (canon, type) -> [(variant, code)]
for r in RULES["rules"]:
    if not r.get("canonical"):
        continue
    for v in r.get("variants", []):
        f = v["form"]
        if ">" in f:
            continue
        CANON2VAR[(r["canonical"], r["type"])].append((f, r["code"]))
for mid, vf in lex.execute("select morpheme_id, variant_norm from morpheme_variants"):
    if (mid, vf) in REJECT:
        continue
    m = BY_ID.get(mid)
    if m:
        CANON2VAR[(m["form_norm"], m["morpheme_type"])].append((vf, "DB"))

# ---------------------------------------------------------------- 逐条判定
def is_stem(form):
    """词干判据：① 内含已知词根；② 是某个自由词的正字法变形（happi←happy、creat←create）"""
    if form not in ROOTS:
        if form.endswith("i") and form[:-1] + "y" in EC:
            return "y→i 变形"
        if form + "e" in EC:
            return "+e 变形"
        if form + "d" in EC or form + "ed" in EC:
            return "屈折"
    for k in sorted(ROOTS, key=len, reverse=True):
        if k != form and k in form and len(k) >= 3:
            if FAM.get(k) is not None and FAM.get(k) == FAM.get(form):
                continue                      # 同一词根家族（spect/spec），不是词干
            pre, suf = form.split(k, 1)
            if (pre == "" or pre in AFFIX) and (suf == "" or suf in AFFIX or len(suf) <= 3):
                return k
    return ""

kept, dropped = [], collections.Counter()
for m in MORPH:
    f = norm(m["form_norm"])
    t = m["morpheme_type"]
    nw = n_word.get(m["id"], 0)
    gloss = (m["gloss_zh"] or "").strip()

    if m["status"] == "deprecated":
        dropped["已废弃"] += 1; continue
    if not f:
        dropped["空形式"] += 1; continue
    if nw == 0 and t != "free_base":
        dropped["零引用"] += 1; continue

    # V7：规范形取最高频词面（只对词缀，避免把拉丁原形改成英语分词形）
    if t in ("prefix", "suffix") and surf.get(m["id"]):
        top, cnt = surf[m["id"]].most_common(1)[0]
        if top and top != f and cnt >= 5:
            dropped[f"V7改名 {f}→{top}"] += 0
            m = dict(m, form_norm=top)
            f = top

    # 形态闸门
    if t in ("prefix", "suffix"):
        if len(f) < 2 and f not in ("a", "e", "i"):
            dropped["词缀过短"] += 1; continue
    elif len(f) < 3:
        dropped["词根过短"] += 1; continue

    if t == "free_base":
        if f not in EC:
            dropped["非英语词"] += 1; continue
        if f in FUNC:                       # 功能词只挡自由词，不挡同形词缀
            dropped["功能词"] += 1; continue
        b = base_of(f)
        if b and b != f:
            dropped["屈折形"] += 1; continue
    elif t in ("prefix", "suffix"):
        if f == "e" and t == "suffix":       # 不发音的 e 不是后缀
            dropped["错切（词尾 e）"] += 1; continue
        if f not in AFFIX and nw < 2:
            dropped["词缀无背书"] += 1; continue
    elif t == "root":
        if f not in ROOTS and nw < 2:
            dropped["词根单例且无背书"] += 1; continue
        sk = is_stem(f)
        if sk:
            dropped["词干"] += 1; continue
    elif t != "combining_form":
        dropped["其他类型"] += 1; continue

    kept.append(dict(m, n_word=nw))

# ---------------------------------------------------------------- 补自由词元
# morphemes 表只收录「曾作为某段的成分」，因此 bargain / offer / erode 这类
# 从没被别人拆用过的自由词不在表里。自由词天然是自由语素，必须补进来，
# 否则 bargaining 只能被切成一堆碎片的组合。
_forms = {(norm(m["form_norm"]), m["morpheme_type"]) for m in kept}
_added = 0
for (w,) in lex.execute("select lemma from words"):
    f = norm(w)
    if not f or len(f) < 3 or (f, "free_base") in _forms:
        continue
    if f not in EC or f in FUNC:
        continue
    b = base_of(f)
    if b and b != f:
        continue
    kept.append(dict(id="FREEWORD:" + f, canonical_form=f, form_norm=f,
                     morpheme_type="free_base", sense_no=1, sense_label=None,
                     gloss_zh=(EC[f]["zh"] or "").split("\n")[0][:40],
                     gloss_en="", productivity=None, status="verified",
                     origin_lang="english", origin_etymon=None, n_word=0))
    _forms.add((f, "free_base"))
    _added += 1

# ---------------------------------------------------------------- 单义归并
by_form = collections.defaultdict(list)
for m in kept:
    by_form[(norm(m["form_norm"]), m["morpheme_type"])].append(m)

rows = []
for (f, t), ms in by_form.items():
    ms.sort(key=lambda x: (-x["n_word"], x["sense_no"]))
    p = ms[0]
    # 释义取「非空且最长」的那条（bio 的释义在 combining_form 行上）
    gl = max((x["gloss_zh"] or "" for x in ms), key=len)
    ge = max((x["gloss_en"] or "" for x in ms), key=len)
    rows.append(dict(
        id="MIN:%s:%s" % (t, f), form=f, canonical=p["canonical_form"], mtype=t,
        slot={"prefix": "initial", "suffix": "final"}.get(t, "any"),
        gloss_zh=gl, gloss_en=ge,
        sense_ids=",".join(sorted({x["id"] for x in ms})),
        sense_ambiguous=int(len({x["id"] for x in ms}) > 1),
        n_word=p["n_word"], productivity=p["productivity"] or "",
        origin_lang=p["origin_lang"] or "",
        variants="|".join(sorted({v for v, _c in CANON2VAR.get((f, t), [])})),
        legacy_ids=",".join(x["id"] for x in ms),
    ))

rows.sort(key=lambda r: ({"prefix": 0, "suffix": 1, "root": 2,
                          "free_base": 3, "combining_form": 4}.get(r["mtype"], 5),
                         -r["n_word"], r["form"]))

# ---------------------------------------------------------------- 词根权威清单对齐
# roots_curated.json 是人工核定的 69 条最小含义词根。库存与它不一致时以它为准：
#   upgrade_root  自由词与词根同源同义 → 升为 root，记 free_standing=1
#   add_root      库存没有 → 新增（同形异义的自由词保留，作同形异义词元）
#   add_variant_of 与已有词根同源（元音交替/词尾脱落）→ 登记变体，不另立门户
CUR = json.load(open(os.path.join(HERE, "roots_curated.json"), encoding="utf-8"))["roots"]
RANK = {}
for _w, _r in EC.items():
    try:
        RANK[_w] = int(_r["rank"])
    except (TypeError, ValueError):
        pass


def _sub_count(form):
    """新词根的构词力代理值：词表里含该词面的词数（2 字母词面不计）"""
    if len(form) < 3:
        return 0
    return min(sum(1 for w in EC if form in w), 20)


def _mk_root(f, role, gzh, gen, variants, nw=None, slot=None):
    return dict(id="MIN:%s:%s" % (role, f), form=f, canonical=f, mtype=role,
                slot=slot or {"prefix": "initial", "suffix": "final"}.get(role, "any"),
                gloss_zh=gzh, gloss_en=gen, sense_ids="", sense_ambiguous=0,
                n_word=_sub_count(f) if nw is None else nw, productivity="",
                origin_lang="latin", variants="|".join(variants),
                legacy_ids="CURATED", free_standing=0, derived=0)


def _find(f, t=None):
    for r in rows:
        if r["form"] == f and (t is None or r["mtype"] == t):
            return r
    return None


cur_added, cur_upgraded, cur_variant = [], [], []
for c in CUR:
    f, role, gzh, gen = c["form"], c["role"], c["gloss_zh"], c["gloss_en"]
    if role == "bound_root":          # 表里叫 bound_root，库存类型统一叫 root
        role = "root"
    vs = [v for v in c.get("variants", []) if v != f]
    act = c["action"]

    if act == "keep":
        r = _find(f, role) or _find(f, "root")
        if r:
            if gzh:
                r["gloss_zh"] = gzh
            if gen:
                r["gloss_en"] = gen
            if vs:
                r["variants"] = "|".join(sorted(set(r["variants"].split("|")) - {""} | set(vs)))
        continue

    if act == "add_variant_of":
        tgt = _find(c["of"], "root") or _find(c["of"], "free_base")
        if tgt:
            add = set(vs) | {f}
            tgt["variants"] = "|".join(sorted((set(tgt["variants"].split("|")) - {""}) | add))
            cur_variant.append(f"{f} → {tgt['form']}")
        continue

    if act == "upgrade_root":
        r = _find(f, "free_base")
        if r:
            r.update(id="MIN:root:" + f, mtype="root", slot="any", free_standing=1,
                     gloss_zh=gzh or r["gloss_zh"], gloss_en=gen or r["gloss_en"],
                     n_word=max(r["n_word"], _sub_count(f)))
            r["variants"] = "|".join(sorted((set(r["variants"].split("|")) - {""}) | set(vs)))
            cur_upgraded.append(f)
        else:
            r = _find(f, "root")
            if r:
                r.update(gloss_zh=gzh or r["gloss_zh"], free_standing=1)
                r["variants"] = "|".join(sorted((set(r["variants"].split("|")) - {""}) | set(vs)))
                cur_upgraded.append(f)
            else:
                rows.append(_mk_root(f, "root", gzh, gen, vs, slot=c.get("slot")))
                cur_added.append(f)
        continue

    if act == "replace_free_base":
        for i in range(len(rows) - 1, -1, -1):
            if rows[i]["form"] == f and rows[i]["mtype"] == "free_base":
                rows.pop(i)
        if not _find(f, "root"):
            rows.append(_mk_root(f, "root", gzh, gen, vs, slot=c.get("slot")))
            cur_added.append(f)
        continue

    # add_root / add_combining：同形自由词若义不同则保留
    r = _find(f, role)
    if r:
        r.update(gloss_zh=gzh or r["gloss_zh"], gloss_en=gen or r["gloss_en"])
        r["variants"] = "|".join(sorted((set(r["variants"].split("|")) - {""}) | set(vs)))
    else:
        rows.append(_mk_root(f, role, gzh, gen, vs, slot=c.get("slot")))
        cur_added.append(f)

# id 去重（升级后可能与既有 root 撞 id）
_seen, _uniq = set(), []
for r in rows:
    if r["id"] in _seen:
        continue
    _seen.add(r["id"])
    _uniq.append(r)
rows = _uniq

# ---------------------------------------------------------------- 派生词降级
# 「最小词元」意味着不可再拆。词表里 income / return / preview 这类词本身是
# 「前缀 + 更基本的自由词」，它们不是最小词元，不能当词基去吃后面的后缀
# （否则 incoming 会被切成 income + -ing）。
#
# 判据：F = P + R，且 R 比 F 更常用（rank 更小）。这条频率判据正是派生词的
# 常态——派生词总比它的词基少见；反过来若「词基」比整词还罕见，那是假派生
# （deliver = de + liver、person = per + son 都不成立）。
# 只对语义透明的前缀生效：de- / con- / co- / a- 等在歧义表里，不参与判定，
# 否则 define → de + fine、delight → de + light 会误伤。
TRANSPARENT = {"un", "re", "pre", "post", "out", "over", "under", "up", "down",
               "non", "mis", "fore", "semi", "sub", "super", "inter",
               "trans", "extra", "in", "im", "il", "ir", "anti", "auto", "per"}
# be- 不在其中：bearable→be+arable、betray→be+tray 这类假派生说明 be- 已经不透明
# （before/below/behind/believe/become 全都不是「be + 自由词」）。

# V5 语义闸门的人工残留：词面看起来可拆，但语义已经不是组合义（词汇化）。
# 这类词必须挡住，否则 translate→trans+late、reside→re+side 会被当派生词降级。
OPAQUE = {
    "translate": "trans + latus（搬运），与 late 无关",
    "relate": "re + latus，与 late 无关",
    "reside": "re + sedere（坐），与 side 无关",
    "preside": "pre + sedere，与 side 无关",
    "president": "preside + -ent",
    "refine": "re + finire（fin 界限），与 fine 无关",
    "repair": "re + parare（准备），与 pair 无关",
    "remain": "re + manere（停留），与 main 无关",
    "intent": "in + tendere（伸展），与 tent 无关",
    "resume": "re + sumere，与 sum 无关",
    "relief": "re + levare（举起）",
    "religion": "religare，非 re + ligion",
    "relic": "relinquere 残留",
    "reservoir": "reserver + -oir",
    "premise": "pre + mittere 的分词，非 pre + mise",
    "prejudice": "prae + judicium",
    "precious": "pretium（价格）",
    "increase": "in + crescere",
    "indeed": "in + deed（事实）",
    "unit": "unus（一），不是 un- + it",
    "unite": "unire，不是 un- + ite",
    "union": "unio，不是 un- + ion",
}
BASE = {}
for r in rows:
    if r["mtype"] in ("root", "free_base", "combining_form"):
        BASE.setdefault(r["form"], r)


def _base_cands(R):
    out = [R]
    if R.endswith("ing") and len(R) > 5:
        out += [R[:-3], R[:-3] + "e"]
    if R.endswith("ed") and len(R) > 4:
        out += [R[:-2], R[:-1], R[:-2] + "e"]
    if R.endswith("i"):
        out += [R[:-1] + "y"]
    if R.endswith("s") and len(R) > 4:
        out += [R[:-1]]
    if len(R) > 4 and R[-1] == R[-2]:
        out += [R[:-1]]
    if R.endswith("y"):
        out += [R[:-1] + "i"]
    return [x for x in out if x != R and len(x) >= 3]


demoted = []
for r in rows:
    if r["mtype"] != "free_base":
        continue
    f = r["form"]
    rf = RANK.get(f)
    if rf is None or f in OPAQUE:
        continue
    for P in sorted(TRANSPARENT, key=len, reverse=True):
        if not f.startswith(P) or len(f) - len(P) < 4:
            continue
        R = f[len(P):]
        for cand in [R] + _base_cands(R):
            b = BASE.get(cand)
            if not b or cand == f:
                continue
            rb = RANK.get(cand)
            if rb is not None and rb < rf:
                r["derived"] = 1
                r["derived_from"] = "%s- + %s" % (P, cand)
                demoted.append((f, P, cand))
                break
        if r.get("derived"):
            break

# ---------------------------------------------------------------- 词根表清污
# 上游把三类东西错标成了 root：
#   ① 后缀（-itis 炎症、-ics 学科、-osis、-oma、-ade、-arium、-ier）
#   ② 自由词（north 就是 north，不是词根）
#   ③ 词干（categor←category、histor←history、modu←module、valu←value）
# ① 改判后缀，② 改判自由词，③ 直接删。人工核定的 69 条不受影响。
FORCE_SUFFIX = {"itis", "ics", "osis", "oma", "ade", "arium", "ier"}
SUF_EXTS = ("y", "e", "al", "ate", "le", "ar", "ic", "ion", "ous", "ity",
            "ive", "ue", "er", "ent", "ant", "ine")
CURATED_FORMS = {c["form"] for c in CUR}
ROOT_TO_FREE = {"north": "自由词误标词根"}
# base_of() 会把 gres→grey、cens→cene 误判成屈折形，这两个是真词根
ROOT_KEEP = {"gres": "gress 的变体（transgress / progress）",
             "cens": "censere（审查、估计）的词根"}
ROOT_DROP = {
    "famili": "family 的词干",
    "petitive": "competitive 的残段",
    "valu": "value 的词干",
    "donat": "donate 的词干",
    "aqua": "与 aqu 重复（aqua 已是 aqu 的变体）",
}
clean = collections.Counter()
clean_detail = []
for r in list(rows):
    if r["mtype"] != "root" or r["form"] in CURATED_FORMS:
        continue
    f = r["form"]
    if f in ROOT_KEEP:
        r["note_zh"] = ROOT_KEEP[f]
        clean["⑤ 保留（白名单）"] += 1
        continue
    if f in ROOT_TO_FREE:
        r.update(id="MIN:free_base:" + f, mtype="free_base", slot="any")
        clean["② 改判为自由词"] += 1
        clean_detail.append("② %s（%s）" % (f, ROOT_TO_FREE[f]))
        continue
    if f in ROOT_DROP:
        rows.remove(r)
        clean["④ 显式删除"] += 1
        clean_detail.append("④ %s（%s）" % (f, ROOT_DROP[f]))
        continue
    has_suf = any(x["form"] == f and x["mtype"] == "suffix" for x in rows)
    if has_suf or f in FORCE_SUFFIX:
        if has_suf:
            rows.remove(r)
            clean["① 与后缀重复 → 删 root"] += 1
        else:
            r.update(id="MIN:suffix:" + f, mtype="suffix", slot="final")
            clean["① 改判为后缀"] += 1
        clean_detail.append("① %s" % f)
        continue
    if base_of(f):
        rows.remove(r)
        clean["③ 屈折形 → 删"] += 1
        clean_detail.append("③ %s（%s 的屈折形）" % (f, base_of(f)))
        continue
    if f in EC and f not in FUNC and f not in ROOTS:
        r.update(id="MIN:free_base:" + f, mtype="free_base", slot="any")
        clean["② 改判为自由词"] += 1
        clean_detail.append("② %s" % f)
        continue
    if f not in ROOTS and len(f) >= 4:
        hit = next((f + x for x in SUF_EXTS if f + x in EC), "")
        if hit:
            rows.remove(r)
            clean["③ 词干 → 删"] += 1
            clean_detail.append("③ %s（%s 的词干）" % (f, hit))
            continue

# id 再次去重（改判后可能与既有后缀/自由词撞 id）
_seen, _uniq = set(), []
for r in rows:
    if r["id"] in _seen:
        continue
    _seen.add(r["id"])
    _uniq.append(r)
rows = _uniq

# ---------------------------------------------------------------- 裁决落实
# affix_rulings.json 是人工裁决表（2026-11-22）。op 见文件 _meta。
# 核心机制：auto_match=0 的词元「库存可查、卡片可显示，但不参与自动切分」，
# 这样既能保留词元记录，又不会让 -me / -le / for- 这类可疑成分制造噪声。
RUL = json.load(open(os.path.join(HERE, "affix_rulings.json"), encoding="utf-8"))
ruled = collections.Counter()
ruled_detail = []


def _pick(f, t):
    for r in rows:
        if r["form"] == f and r["mtype"] == t:
            return r
    return None


def _apply_fields(r, spec):
    for k in ("gloss_zh", "gloss_en", "etymon", "canonical", "match_scope",
              "verified_words", "note_zh", "review_status", "variant_of"):
        if spec.get(k):
            r[k] = spec[k]
    if spec.get("note"):            # 裁决表里叫 note，库存里叫 note_zh
        r["note_zh"] = spec["note"]
    if "variants" in spec:
        r["variants"] = spec["variants"]
    if "auto_match" in spec:
        r["auto_match"] = spec["auto_match"]
    if "slot" in spec:
        r["slot"] = spec["slot"]


def _entry(spec):
    t = spec["from"]
    r = _pick(spec["form"], t)
    op = spec["op"]
    if r is None:
        ruled_detail.append("%s:%s 未找到" % (t, spec["form"]))
        return
    if op == "disable":
        r["auto_match"] = 0
        r["review_status"] = "limited"
        _apply_fields(r, spec)
        ruled["停用自动匹配"] += 1
    elif op == "limit":
        r["auto_match"] = spec.get("auto_match", 1)
        r["match_scope"] = "listed"
        r["review_status"] = spec.get("review_status", "limited")
        _apply_fields(r, spec)
        ruled["限定词例"] += 1
    elif op == "reclass":
        r["mtype"] = spec["to"]
        r["id"] = "MIN:%s:%s" % (spec["to"], spec["form"])
        r["slot"] = spec.get("slot", r["slot"])
        _apply_fields(r, spec)
        ruled["改类型"] += 1
    elif op == "remove":
        rows.remove(r)
        ruled["移出词缀表"] += 1
    elif op == "merge_combining":
        r["mtype"] = "combining_form"
        r["id"] = "MIN:combining_form:" + spec["form"]
        r["slot"] = spec.get("slot", "final")
        r["auto_match"] = 1
        _apply_fields(r, spec)
        # 同形的自由词/前缀一并并进来（sphere 既是词也是组合形式）
        for other in [x for x in rows if x["form"] == spec["form"] and x is not r]:
            if other["mtype"] in ("free_base", "prefix", "suffix"):
                if other["mtype"] == "free_base":
                    r["free_standing"] = 1
                    if len(other["gloss_zh"] or "") > len(r["gloss_zh"] or ""):
                        r["gloss_en"] = r["gloss_en"] or ""
                rows.remove(other)
        ruled["并为组合形式"] += 1
    elif op == "set":
        _apply_fields(r, spec)
        if spec.get("auto_match") == 0:
            r["auto_match"] = 0
        ruled["改字段"] += 1
    ruled_detail.append("%s %s:%s" % (op, t, spec["form"]))


for _key in ("suffix_rulings", "combining_rulings", "prefix_rulings"):
    for spec in RUL.get(_key, []):
        _entry(spec)
for spec in RUL.get("homograph_rulings", []):
    r = _pick(spec["form"], spec["mtype"])
    if r is None:
        ruled_detail.append("同形 %s 未找到" % spec["form"])
        continue
    if spec["op"] == "limit":
        r["match_scope"] = "listed"
        r["review_status"] = "limited"
    _apply_fields(r, spec)
    ruled["同形异义标注"] += 1
for spec in RUL.get("free_base_fix", []):
    r = _pick(spec["form"], "free_base")
    if r:
        _apply_fields(r, spec)
        ruled["自由词释义修正"] += 1

# 补入屈折词尾（-s），与 -es 同属屈折规则
for spec in RUL.get("inflection_add", []):
    if _pick(spec["form"], spec["mtype"]):
        continue
    rows.append(dict(id="MIN:%s:%s" % (spec["mtype"], spec["form"]),
                     form=spec["form"], canonical=spec["form"],
                     mtype=spec["mtype"], slot=spec.get("slot", "final"),
                     gloss_zh=spec.get("gloss_zh", ""), gloss_en="",
                     sense_ids="", sense_ambiguous=0, n_word=0, productivity="high",
                     origin_lang="old_english", variants="", legacy_ids="CURATED",
                     free_standing=0, derived=0, note_zh=spec.get("note", ""),
                     review_status="ok"))
    ruled["补入屈折词尾"] += 1

# 裁决后再次去重（合并/改类型可能撞 id）
_seen, _uniq = set(), []
for r in rows:
    if r["id"] in _seen:
        continue
    _seen.add(r["id"])
    _uniq.append(r)
rows = _uniq

# ---------------------------------------------------------------- 落库
DEFAULTS = dict(free_standing=0, derived=0, derived_from="", auto_match=1,
                match_scope="any", verified_words="", etymon="",
                note_zh="", review_status="ok", variant_of="")
for r in rows:
    for k, v in DEFAULTS.items():
        r.setdefault(k, v)
    r.setdefault("rank", RANK.get(r["form"]))

out = sqlite3.connect(SPLIT_DB)
out.executescript("""
DROP TABLE IF EXISTS min_morpheme;
CREATE TABLE min_morpheme (
  id             TEXT PRIMARY KEY,
  form           TEXT NOT NULL,
  canonical      TEXT,
  mtype          TEXT NOT NULL,
  slot           TEXT NOT NULL,
  gloss_zh       TEXT,
  gloss_en       TEXT,
  sense_ids      TEXT,
  sense_ambiguous INTEGER NOT NULL DEFAULT 0,
  n_word         INTEGER NOT NULL DEFAULT 0,
  rank           INTEGER,
  productivity   TEXT,
  origin_lang    TEXT,
  variants       TEXT,
  legacy_ids     TEXT,
  free_standing  INTEGER NOT NULL DEFAULT 0,   -- 1=该词根同时能独立成词（form/sign/part）
  derived        INTEGER NOT NULL DEFAULT 0,   -- 1=本身可再拆（income=in+come），不当词基用
  derived_from   TEXT,
  auto_match     INTEGER NOT NULL DEFAULT 1,   -- 0=库存可查，但不参与自动切分
  match_scope    TEXT NOT NULL DEFAULT 'any',  -- any / final / initial / listed
  verified_words TEXT,                          -- match_scope='listed' 时允许的词例
  etymon         TEXT,                          -- 词源（同形异义的唯一区分依据）
  note_zh        TEXT,                          -- 裁决说明
  review_status  TEXT NOT NULL DEFAULT 'ok',    -- ok / limited / historical / pending
  variant_of     TEXT                           -- 若非独立词元，指向它归属的规范形（dif → dis）
);
CREATE INDEX ix_mm_form ON min_morpheme(form, mtype);
CREATE INDEX ix_mm_auto ON min_morpheme(auto_match, mtype);
""")
out.executemany(
    "insert into min_morpheme values (:id,:form,:canonical,:mtype,:slot,:gloss_zh,"
    ":gloss_en,:sense_ids,:sense_ambiguous,:n_word,:rank,:productivity,:origin_lang,"
    ":variants,:legacy_ids,:free_standing,:derived,:derived_from,"
    ":auto_match,:match_scope,:verified_words,:etymon,:note_zh,:review_status,"
    ":variant_of)", rows)
out.commit()

# ---------------------------------------------------------------- 报告
N = len(rows)
print(f"原始词元 {len(MORPH)}　保留 {N}（其中补入词表自由词 {_added}）\n")
print("== 按类型 ==")
for t, c in collections.Counter(r["mtype"] for r in rows).most_common():
    print(f"  {t:15s} {c:5d}  {c/N*100:5.1f}%")
print("\n== 丢弃原因 TOP 12 ==")
for k, c in dropped.most_common(12):
    if c:
        print(f"  {k:26s} {c:5d}")
amb = [r for r in rows if r["sense_ambiguous"]]
print(f"\n== 单义性 ==\n  单义 {N-len(amb)}　多义（已标）{len(amb)}")
print("  多义：" + ", ".join(f"{r['form']}({len(r['sense_ids'].split(','))})" for r in amb[:14]))
print(f"\n== 词根权威清单对齐（{len(CUR)} 条）==")
print(f"  新增 root        {len(cur_added)}  " + ", ".join(cur_added[:20]))
print(f"  自由词升为 root  {len(cur_upgraded)}  " + ", ".join(cur_upgraded[:20]))
print(f"  登记为变体       {len(cur_variant)}  " + ", ".join(cur_variant))
print(f"  本身可再拆（降级不当词基）{len(demoted)}")
for f, P, R in demoted[:24]:
    print(f"    {f:16s} = {P}- + {R}")
print(f"  带 free_standing 的词根 {sum(1 for r in rows if r['free_standing'])}")
print(f"\n== 裁决落实（affix_rulings.json）==")
for k, v in ruled.most_common():
    print(f"  {k:14s} {v}")
print(f"  停用自动匹配的词元 {sum(1 for r in rows if r['auto_match']==0)}　"
      f"限定词例 {sum(1 for r in rows if r['match_scope']=='listed')}　"
      f"待核验 {sum(1 for r in rows if r['review_status']=='pending')}")

print(f"\n== 词根表清污 ==")
for k, v in clean.items():
    print(f"  {k} {v}")
print("  " + "、".join(clean_detail[:26]))
wv = [r for r in rows if r["variants"]]
print(f"\n== 带变体 ==\n  {len(wv)} 个词元 / {sum(len(r['variants'].split('|')) for r in wv)} 条变体")
print("  " + ", ".join(f"{r['form']}({r['variants']})" for r in wv[:12]))
ng = [r for r in rows if not r["gloss_zh"]]
print(f"\n== 无释义 {len(ng)}（可用但 UI 需降级）==")
print("  " + ", ".join(r["form"] for r in ng[:20]))
print("\n== 各类型 TOP 6 ==")
for t in ("prefix", "suffix", "root", "free_base"):
    s = [r for r in rows if r["mtype"] == t][:6]
    print(f"  {t:11s} " + ", ".join(f"{r['form']}:{r['n_word']}" for r in s))
print(f"\n写出 {SPLIT_DB} :: min_morpheme")
