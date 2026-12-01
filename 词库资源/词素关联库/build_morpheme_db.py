#!/usr/bin/env python3
"""Build the morpheme-relation SQLite database and companion tables.

Reads /workspace/word-root-table/full-word-roots.csv (UTF-8 BOM) and writes
ONLY to /workspace/word-root-table/morpheme-db/. Does not modify the source
wide tables.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path("/workspace/word-root-table")
SRC_CSV = ROOT / "full-word-roots.csv"
OUT_DIR = ROOT / "morpheme-db"
DB_PATH = OUT_DIR / "morpheme-relations.sqlite"
QA_PATH = OUT_DIR / "qa-report.json"

# ---------------------------------------------------------------------------
# Classification inventories
# ---------------------------------------------------------------------------

COMBINING_PREFIX_CORES = {
    "bio", "tele", "geo", "hydro", "hydra", "psycho", "thermo", "chrono",
    "electro", "socio", "cardio", "photo", "aero", "astro", "anthropo",
    "chemo", "crypto", "eco", "neuro", "narco", "nitro", "politico",
    "radio", "techno", "video", "carbo", "aroma", "agro", "agri",
    "anglo", "sino", "indo", "franco", "euro", "austro", "afro",
    "archi", "amphi", "hetero", "homo", "iso", "chromo", "chloro",
    "hemo", "haemo", "histo", "immuno", "osteo", "patho", "philo",
    "phono", "physio", "pneumo", "theo", "xeno", "zoo", "helio",
    "litho", "morpho", "necro", "paleo", "palaeo", "biblio", "ethno",
    "gastro", "lexico", "metro", "oto", "rhino", "sacro", "seismo",
    "spectro", "toxico", "uro", "cyber", "nano", "peta", "giga", "tera",
    "femto", "audio",
}

COMBINING_SUFFIX_CORES = {
    "logy", "ology", "ologist", "ography", "graph", "graphy", "gram",
    "scope", "phone", "metry", "meter", "ometer", "cracy", "crat",
    "phile", "phobe", "phobia", "ivore", "itis", "osis", "oid",
    "icide", "path", "pathy", "pathic", "nomy", "sophy", "sopher",
    "plasty", "ectomy", "aemia", "emia", "urgy", "holic", "ware",
    "speak", "athon", "gate", "scape", "tography", "tograph",
}

BOUND_ROOT_CORES = {
    "ceive", "cept", "cip", "capt", "ject", "stitute", "tain", "tend",
    "tens", "tent", "scribe", "script", "spect", "spic", "duct", "duce",
    "duc", "mit", "miss", "vert", "vers", "pend", "pens", "claim", "clam",
    "ceed", "cede", "cess", "pon", "pos", "posit", "fer", "lat", "sist",
    "stit", "ven", "vent", "vid", "vis", "voc", "vok", "quir", "quis",
    "quire", "plic", "plex", "clud", "clus", "clos", "grad", "gress",
    "pel", "puls", "rupt", "spir", "spire", "tract", "flect", "flex",
    "fund", "fus", "hibit", "junct", "fract", "frag", "cred", "flu",
    "flux", "cur", "curs", "chron", "aud", "audi", "cogn", "gnos",
    "lect", "leg", "luc", "lum", "merg", "mers", "morph", "onym",
    "nounce", "nunci", "punct", "prim", "prehend", "pris", "solv",
    "solut", "string", "strict", "sume", "sumpt", "tang", "tact",
    "viv", "vit", "volv", "volut", "sens", "sent", "sed", "sess", "sid",
    "sect", "sequ", "secut", "sci", "reg", "rect", "ped", "pod",
    "phil", "phob", "phon", "opt", "oper", "mut", "mort", "migr",
    "memor", "medi", "mand", "labor", "just", "jur", "jud", "her",
    "hes", "grav", "grat", "greg", "gam", "fug", "fort", "err", "dur",
    "dyn", "domin", "dent", "derm", "cycl", "cosm", "crit", "civ",
    "aqua", "ann", "enn", "gen", "gener", "form", "fin", "press",
    "sign", "port", "struct", "stru", "stroy", "fact", "fic", "fect",
    "fac", "dict", "dic", "cap", "manu", "mov", "mot", "mob",
}

# Truncated stems written as X- ; treat as roots (su- is a sub- variant, kept as prefix)
STEM_AS_PREFIX_CORES = {
    "communic", "therap", "holi", "agricul", "univers", "theor",
    "vis", "main", "acu", "demo", "aes", "enter", "ful",
    "fresh", "slow", "single", "see", "quick", "part", "pano",
    "oft", "new", "must", "much", "mac", "ill", "hand", "great",
    "ever", "es", "so", "u", "o", "vas", "uber", "thru", "quint",
    "pur", "pent",
}

A_ON_WORDS = {
    "ablaze", "abuzz", "afield", "afire", "aflame", "afloat", "afoot",
    "ahold", "alike", "alive", "aloud", "around", "aright", "ahead",
    "apart", "aside", "atop", "across", "along", "among", "amongst",
    "amidst", "amid", "amidships", "anew", "afresh", "awash", "aware",
    "ashamed", "asleep", "awake", "awaken", "awakening", "away",
    "aboard", "abroad", "astride", "aslant", "askew", "awry", "aglow",
    "agape", "amok", "amuck", "adrift", "afar", "aflutter", "aground",
    "ashore", "astir", "atwitter", "awheel", "afore", "abed", "apiece",
}

A_NEG_WORDS = {
    "a-", "amoral", "amorality", "apathetic", "apathy", "apolitical",
    "asexual", "asexually", "atypical", "atypically", "ahistorical",
    "atheist", "atheism", "atheistic", "agnostic", "agnosticism",
    "asymmetry", "asymmetric", "asymmetrical", "asocial", "amorphous",
    "anaerobic", "anarchy", "anarchic", "anarchism", "anarchist",
    "anarcho-", "anonymous", "anonymity", "anaesthesia", "anaesthetic",
    "anaesthetist", "anaesthetize", "anesthesia", "anesthetic",
    "analgesic", "analgesia", "anachronism", "anachronistic",
    "anaemic", "anemic", "anemia", "anaemia", "anorexia", "anoxic",
    "anomie", "anhydrous",
}

DI_TWO_WORDS = {
    "dioxide", "diphthong", "dilemma", "dichotomy", "dichotomous",
    "digraph", "diode", "dicot", "dicotyledon", "dihedral",
    "diatomic", "dioxin", "dibasic", "di-",
}

NUMBER_TEN_WORDS = {
    "ten", "tenth", "tenner", "tenfold", "ten-pin bowling", "number ten",
    "ten pin", "ten-pin",
}


def norm_form(form: str) -> str:
    return form.strip().strip("-").lower()


def hyphen_style(form: str) -> str:
    s = form.strip()
    if not s:
        return "none"
    starts = s.startswith("-")
    ends = s.endswith("-") and len(s) > 1
    if starts and ends:
        return "both"
    if ends:
        return "prefix"
    if starts:
        return "suffix"
    return "none"


def classify(form: str) -> str:
    raw = form.strip()
    core = norm_form(raw)
    style = hyphen_style(raw)
    if style == "both":
        return "combining"
    if style == "prefix":
        if core in COMBINING_PREFIX_CORES:
            return "combining"
        if core in STEM_AS_PREFIX_CORES:
            return "root"
        return "prefix"
    if style == "suffix":
        if core in BOUND_ROOT_CORES:
            return "root"
        if core in COMBINING_SUFFIX_CORES:
            return "combining"
        return "suffix"
    return "root"


def first_token(word: str) -> str:
    return word.strip().split()[0] if word.strip() else word


def word_key(word: str) -> str:
    return word.strip().lower()


def in_im_sense(meaning: str) -> str:
    m = meaning or ""
    if any(k in m for k in ("不", "无", "非", "否定")):
        return "neg"
    if any(k in m for k in ("向内", "入", "进入")):
        return "into"
    return "into"


def er_sense(meaning: str) -> str:
    m = meaning or ""
    if "比较" in m or "更…" in m or "更..." in m or ("更" in m and "级" in m):
        return "comp"
    return "agent"


def a_sense(form: str, meaning: str, word: str) -> str:
    core = norm_form(form)
    w = word_key(word)
    tok = first_token(w)
    if core == "an" or w in A_NEG_WORDS or tok in A_NEG_WORDS:
        if any(w == n or w.startswith(n) for n in (
            "anarch", "anaesth", "anesth", "anonym", "anaemia", "anemia",
            "analges", "anachron", "anorex", "anoxic", "anomie", "anhydro",
            "anaerob",
        )) or w in A_NEG_WORDS or core == "an":
            return "neg"
    if core == "a":
        if w in A_NEG_WORDS or tok in A_NEG_WORDS:
            return "neg"
        bare = tok.replace("-", "")
        if w in A_ON_WORDS or tok in A_ON_WORDS or bare in A_ON_WORDS:
            return "on"
        return "other"
    return "other"


def e_sense(form: str, meaning: str, word: str) -> str:
    w = word.strip()
    if w.lower() in {"e-", "e"}:
        if "电子" in (meaning or ""):
            return "electronic"
        return "out"
    if re.match(r"^e-[\w]", w, re.I):
        return "electronic"
    return "out"


def di_sense(form: str, meaning: str, word: str) -> str:
    w = word_key(word)
    tok = first_token(w).replace("-", "")
    if tok in DI_TWO_WORDS or w in DI_TWO_WORDS or "dioxide" in w:
        return "two"
    compact = w.replace("-", "").replace(" ", "")
    if compact.startswith((
        "diss", "disp", "disc", "dist", "disr", "disl", "disg", "disf",
        "disd", "disb", "disa", "dise", "disi", "diso", "disu", "disw", "disy",
    )):
        return "dis"
    if tok.startswith(("dio", "dipht", "dilemma", "dichot", "digraph", "diode", "dicot", "dihed")):
        return "two"
    m = meaning or ""
    if "二" in m and "不" not in m and tok.startswith(("dio", "dipht", "dilemma", "dichot", "digraph", "diode", "dicot", "dihed")):
        return "two"
    if any(k in m for k in ("不", "相反", "分开")):
        return "dis"
    if "二" in m:
        return "dis"
    return "dis"


def tent_sense(meaning: str, word: str) -> str:
    m = meaning or ""
    w = word_key(word)
    if w in {"tent", "tented"}:
        return "stretch"
    if any(k in m for k in ("持", "握")):
        return "hold"
    if any(k in m for k in ("伸", "张", "留意")):
        return "stretch"
    return "hold"


def meaning_hits(meaning: str, keys) -> bool:
    m = meaning or ""
    return any(k in m for k in keys)

@dataclass
class Family:
    fid: str
    canonical: str
    typ: str
    meaning_zh: str
    variants: tuple
    sense: str = "default"

def load_families():
    paths = [Path("/workspace/word-root-table/morpheme-db/families.tsv")]
    # fallback to /tmp combined file during build if needed
    if not paths[0].exists():
        paths = [Path("/tmp/mdb-families-all.tsv")]
    families = []
    text = paths[0].read_text(encoding="utf-8")
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fid, canonical, typ, meaning, variants, sense = line.split("|")
        families.append(Family(
            fid=fid,
            canonical=canonical,
            typ=typ,
            meaning_zh=meaning,
            variants=tuple(v.strip() for v in variants.split(",") if v.strip()),
            sense=sense or "default",
        ))
    return families


FAMILIES = load_families()


def build_family_index():
    idx = {}
    for fam in FAMILIES:
        for v in fam.variants:
            core = v.strip("-").lower()
            key = (core, fam.typ, fam.sense)
            if key in idx and idx[key].fid != fam.fid:
                raise RuntimeError(f"family key collision {key}: {idx[key].fid} vs {fam.fid}")
            idx[key] = fam
    return idx


FAMILY_INDEX = build_family_index()


def occurrence_sense(form, typ, meaning, word):
    core = norm_form(form)
    if typ == "prefix" and core in {"in", "im", "il", "ir"}:
        return in_im_sense(meaning)
    if typ == "suffix" and core == "er":
        return er_sense(meaning)
    if typ == "suffix" and core == "or":
        return "agent"
    if typ == "prefix" and core in {"a", "an"}:
        return a_sense(form, meaning, word)
    if typ == "prefix" and core == "e":
        return e_sense(form, meaning, word)
    if typ == "prefix" and core == "di":
        return di_sense(form, meaning, word)
    if typ == "root" and core == "tent":
        return tent_sense(meaning, word)
    if typ == "root" and core in {"tain", "ten", "tenu"}:
        if meaning_hits(meaning, ("伸", "张")):
            return "stretch"
        return "hold"
    if typ == "root" and core in {"tend", "tens"}:
        return "stretch"
    if typ == "prefix" and core in {"ex", "ef", "ec"}:
        return "out"
    if typ == "prefix" and core in {"dis", "dif"}:
        return "dis"
    return "default"


def should_skip_family_membership(fam, form, word, meaning):
    w = word_key(word)
    core = norm_form(form)
    if fam.fid == "root:cap":
        if core == "cap" and (w == "cap" or w.endswith(" cap") or w in {
            "capping", "cloth cap", "flat cap", "ice cap", "cap",
        }):
            return True
    if fam.fid == "root:ten":
        if w in NUMBER_TEN_WORDS or w.replace("-", " ") in NUMBER_TEN_WORDS:
            return True
        if core == "ten" and w in {"ten", "tenth", "tenner", "tenfold", "ten-pin bowling"}:
            return True
    if fam.fid == "root:mit":
        if core == "miss" and w == "miss":
            return True
    if fam.fid == "root:pon":
        if core == "pos" and w == "pos":
            return True
    if fam.fid == "root:man":
        if core == "main" and meaning and "手" not in meaning and "保持" not in meaning:
            return True
        if core == "main" and w in {"main street", "main"}:
            return True
    if fam.fid == "root:spir":
        breathe = (
            "inspir", "aspir", "respir", "conspir", "perspir", "transpir",
            "spirit", "spiritu",
        )
        if core == "spire":
            compact = w.replace("-", "").replace(" ", "")
            if any(s in compact for s in breathe):
                return False
            if meaning_hits(meaning, ("尖塔", "尖顶")):
                return True
    if fam.fid == "root:vid":
        if core == "vis" and meaning_hits(meaning, ("签证",)):
            return True
    if fam.fid == "root:pend":
        if core == "pond" and w in {"pond", "fish pond"}:
            return True
    return False


def display_form(form, typ):
    core = norm_form(form)
    style = hyphen_style(form)
    if typ == "prefix" or (typ == "combining" and style == "prefix"):
        return f"{core}-"
    if typ == "suffix" or (typ == "combining" and style == "suffix"):
        return f"-{core}"
    if typ == "combining" and style == "both":
        return f"-{core}-"
    return core


def assign_family(form, typ, meaning, word):
    core = norm_form(form)
    sense = occurrence_sense(form, typ, meaning, word)
    fam = FAMILY_INDEX.get((core, typ, sense))
    if fam is None and sense != "default":
        fam = FAMILY_INDEX.get((core, typ, "default"))
    if fam is not None and should_skip_family_membership(fam, form, word, meaning):
        fam = None
    if fam is not None:
        return fam.fid, fam
    display = display_form(form, typ)
    if sense and sense != "default":
        return f"solo:{typ}:{display}:{sense}", None
    return f"solo:{typ}:{display}", None

COMMON_BONUS = {
    "unable", "unhappy", "unusual", "unknown", "unfair", "unlock",
    "rewrite", "rebuild", "return", "review", "replace", "remember",
    "import", "export", "include", "inside", "income", "inspect",
    "impossible", "imperfect", "impatient", "immoral", "illegal",
    "irregular", "irrelevant", "irresponsible", "invisible",
    "incomplete", "incorrect", "independent", "informal",
    "disagree", "disappear", "dislike", "disconnect", "discover",
    "decode", "defrost", "deflate", "construct", "connect", "complete",
    "progress", "protect", "predict", "prepare", "preview",
    "subway", "submarine", "subtract", "support", "succeed", "suffer",
    "exit", "exclude", "expand", "extend", "educate", "elect",
    "oppose", "occupy", "offer", "synonym", "sympathy", "system",
    "symmetry", "enable", "encourage", "employ", "empower",
    "biology", "telephone", "television", "geography", "photograph",
    "readable", "visible", "possible", "terrible", "flexible",
    "action", "nation", "education", "information", "decision",
    "creation", "addition", "invitation", "teacher", "actor", "writer",
    "bigger", "smaller", "faster", "stronger", "happier",
    "receive", "reception", "accept", "concept", "contain", "retain",
    "maintain", "retention", "inspire", "inspect",
}


def example_score(word, form, typ):
    w = word.strip()
    score = 0.0
    if " " in w:
        score -= 60
    core_w = re.sub(r"[^A-Za-z']", "", w)
    if w.endswith("-") or w.startswith("-"):
        score -= 25
    if w[:1].isupper() and not w.isupper() and " " not in w:
        score -= 4
    if w.isupper() and len(w) <= 4:
        score -= 12
    L = len(core_w)
    if 4 <= L <= 12:
        score += 12
    elif L == 3:
        score += 4
    elif 13 <= L <= 16:
        score += 6
    else:
        score -= min(20, abs(L - 10))
    fcore = norm_form(form)
    compact = w.lower().replace("-", "").replace(" ", "")
    if fcore and fcore in compact:
        score += 6
        if typ in {"prefix", "combining"} and compact.startswith(fcore):
            score += 8
        if typ in {"suffix", "combining"} and compact.endswith(fcore):
            score += 8
    if w.lower() in COMMON_BONUS or first_token(w).lower() in COMMON_BONUS:
        score += 16
    # Prefer genuine comparatives when scoring -er (source sometimes tags agent -er as 比较级)
    if typ == "suffix" and norm_form(form) == "er":
        hints = {
            "earlier", "greater", "higher", "later", "lower", "slimmer",
            "freer", "fresher", "briefer", "dimmer", "commoner",
        }
        if w.lower() in hints or first_token(w).lower() in hints:
            score += 30
    if "-" in w and " " not in w:
        score -= 2
    return score


def pick_examples(rows, typ, limit=10):
    by_form = defaultdict(list)
    for r in rows:
        w = r["word"]
        sc = example_score(w, r["form"], typ)
        by_form[r["form"]].append((sc, w))
    for form in list(by_form):
        best = {}
        for sc, w in by_form[form]:
            if w not in best or sc > best[w]:
                best[w] = sc
        by_form[form] = sorted(((sc, w) for w, sc in best.items()), reverse=True)

    chosen = []
    seen = set()
    forms = sorted(by_form.keys(), key=lambda f: -sum(sc for sc, _ in by_form[f][:3]))
    for form in forms:
        if len(chosen) >= limit:
            break
        for sc, w in by_form[form]:
            if w not in seen:
                chosen.append(w)
                seen.add(w)
                break
    rest = []
    for form, items in by_form.items():
        for sc, w in items:
            if w not in seen:
                rest.append((sc, w))
    rest.sort(reverse=True)
    for sc, w in rest:
        if len(chosen) >= limit:
            break
        if w not in seen:
            chosen.append(w)
            seen.add(w)
    return chosen


@dataclass
class Occ:
    word: str
    form: str
    meaning: str
    position: int
    typ: str
    key: str
    family: object


def load_occurrences():
    occs = []
    with SRC_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            word = (row.get("单词") or "").strip()
            if not word:
                continue
            for i in range(1, 9):
                form = (row.get(f"词根{i}") or "").strip()
                meaning = (row.get(f"词根{i}含义") or "").strip()
                if not form:
                    continue
                typ = classify(form)
                key, fam = assign_family(form, typ, meaning, word)
                occs.append(Occ(
                    word=word, form=form, meaning=meaning, position=i,
                    typ=typ, key=key, family=fam,
                ))
    return occs


@dataclass
class Morpheme:
    key: str
    canonical: str
    typ: str
    meaning_zh: str
    variants: Counter = field(default_factory=Counter)
    rows: list = field(default_factory=list)
    from_family: bool = False
    family_id: str = None


def unique_word_count(m):
    return len({w for w, *_ in m.rows})


def short_meaning(text):
    t = re.sub(r"\s+", " ", (text or "").strip())
    if len(t) > 40:
        t = re.split(r"[（(]", t, maxsplit=1)[0].strip() or t
    if len(t) > 40:
        t = t[:38] + "…"
    return t


def collapse_case_variants(c):
    groups = defaultdict(Counter)
    for form, n in c.items():
        groups[form.lower()][form] += n
    out = Counter()
    for sub in groups.values():
        best, _ = sub.most_common(1)[0]
        out[best] = sum(sub.values())
    return out


def variant_list(m):
    forms = [f for f, _ in m.variants.most_common()]
    can_core = norm_form(m.canonical.split("/")[0])
    return sorted(forms, key=lambda f: (0 if norm_form(f) == can_core else 1, -m.variants[f], f.lower()))


def aggregate(occs):
    bags = {}
    for o in occs:
        if o.key not in bags:
            if o.family is not None:
                can = o.family.canonical
                typ = o.family.typ
                meaning = o.family.meaning_zh
                from_fam = True
                fid = o.family.fid
            else:
                can = display_form(o.form, o.typ)
                typ = o.typ
                meaning = o.meaning or ""
                from_fam = False
                fid = None
            bags[o.key] = Morpheme(
                key=o.key, canonical=can, typ=typ, meaning_zh=meaning,
                from_family=from_fam, family_id=fid,
            )
        m = bags[o.key]
        m.variants[o.form] += 1
        m.rows.append((o.word, o.form, o.position, o.meaning))
    for m in bags.values():
        if not m.from_family:
            mc = Counter(meaning for *_, meaning in m.rows if meaning)
            if mc:
                m.meaning_zh = short_meaning(mc.most_common(1)[0][0])
        m.variants = collapse_case_variants(m.variants)
        if not m.from_family:
            top_form = m.variants.most_common(1)[0][0]
            m.canonical = display_form(top_form, m.typ)
    morphs = list(bags.values())
    morphs.sort(key=lambda m: (-unique_word_count(m), m.canonical.lower(), m.meaning_zh))
    return morphs

def write_sqlite(morphs, examples_map):
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.executescript(
        "PRAGMA journal_mode = OFF;\n"
        "PRAGMA synchronous = OFF;\n"
        "CREATE TABLE morphemes (\n"
        "  id INTEGER PRIMARY KEY,\n"
        "  canonical TEXT NOT NULL,\n"
        "  type TEXT NOT NULL CHECK(type IN ('prefix','root','suffix','combining')),\n"
        "  meaning_zh TEXT NOT NULL,\n"
        "  variant_count INTEGER NOT NULL,\n"
        "  word_count INTEGER NOT NULL,\n"
        "  variants TEXT NOT NULL,\n"
        "  examples TEXT,\n"
        "  family_id TEXT,\n"
        "  merged INTEGER NOT NULL DEFAULT 0\n"
        ");\n"
        "CREATE TABLE morpheme_variants (\n"
        "  id INTEGER PRIMARY KEY,\n"
        "  morpheme_id INTEGER NOT NULL REFERENCES morphemes(id),\n"
        "  form TEXT NOT NULL,\n"
        "  occurrence_count INTEGER NOT NULL,\n"
        "  UNIQUE(morpheme_id, form)\n"
        ");\n"
        "CREATE TABLE morpheme_words (\n"
        "  id INTEGER PRIMARY KEY,\n"
        "  morpheme_id INTEGER NOT NULL REFERENCES morphemes(id),\n"
        "  word TEXT NOT NULL,\n"
        "  morpheme_form_in_word TEXT NOT NULL,\n"
        "  position INTEGER,\n"
        "  is_example INTEGER NOT NULL DEFAULT 0\n"
        ");\n"
        "CREATE INDEX idx_morphemes_type ON morphemes(type);\n"
        "CREATE INDEX idx_morphemes_word_count ON morphemes(word_count DESC);\n"
        "CREATE INDEX idx_morphemes_canonical ON morphemes(canonical);\n"
        "CREATE INDEX idx_mw_word ON morpheme_words(word);\n"
        "CREATE INDEX idx_mw_morpheme ON morpheme_words(morpheme_id);\n"
        "CREATE INDEX idx_mw_example ON morpheme_words(morpheme_id, is_example);\n"
        "CREATE INDEX idx_mv_form ON morpheme_variants(form);\n"
    )
    word_rows = 0
    for i, m in enumerate(morphs, start=1):
        words_unique = []
        seen = set()
        for w, form, pos, _mean in m.rows:
            if w not in seen:
                seen.add(w)
                words_unique.append(w)
        wcount = len(words_unique)
        variants = variant_list(m)
        examples = examples_map.get(m.key, [])
        merged = 1 if len(variants) > 1 else 0
        cur.execute(
            "INSERT INTO morphemes "
            "(id, canonical, type, meaning_zh, variant_count, word_count, "
            " variants, examples, family_id, merged) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (i, m.canonical, m.typ, m.meaning_zh, len(variants), wcount,
             "；".join(variants), "；".join(examples), m.family_id, merged),
        )
        for form in variants:
            cur.execute(
                "INSERT INTO morpheme_variants (morpheme_id, form, occurrence_count) VALUES (?,?,?)",
                (i, form, int(m.variants[form])),
            )
        ex_set = set(examples)
        for w, form, pos, _mean in m.rows:
            is_ex = 1 if w in ex_set else 0
            cur.execute(
                "INSERT INTO morpheme_words "
                "(morpheme_id, word, morpheme_form_in_word, position, is_example) "
                "VALUES (?,?,?,?,?)",
                (i, w, form, pos, is_ex),
            )
            word_rows += 1
        m._id = i
        m._word_count = wcount
        m._variants = variants
        m._examples = examples
    conn.commit()
    conn.close()
    return {"morphemes": len(morphs), "word_rows": word_rows}


def write_csv(path, header, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def write_xlsx(path, sheets, freeze=True):
    wb = openpyxl.Workbook()
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="2F4F6F")
    first = True
    for name, header, rows, widths in sheets:
        if first:
            ws = wb.active
            ws.title = name
            first = False
        else:
            ws = wb.create_sheet(name)
        ws.append(header)
        for cell in ws[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        for row in rows:
            ws.append(row)
        if freeze:
            ws.freeze_panes = "A2"
        for i, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = width
        ws.auto_filter.ref = f"A1:{get_column_letter(len(header))}{ws.max_row}"
    wb.save(path)


def write_csv_xlsx(morphs):
    affixes = [m for m in morphs if m.typ in {"prefix", "suffix", "combining"}]
    roots = [m for m in morphs if m.typ == "root"]
    affix_header = ["id", "type", "canonical", "variants", "meaning_zh",
                    "word_count", "variant_count", "examples"]
    affix_rows = []
    for m in affixes:
        affix_rows.append([
            m._id, m.typ, m.canonical, "；".join(m._variants), m.meaning_zh,
            m._word_count, len(m._variants), "；".join(m._examples),
        ])
    write_csv(OUT_DIR / "prefixes-suffixes.csv", affix_header, affix_rows)
    root_header = ["id", "canonical", "variants", "meaning_zh",
                   "word_count", "variant_count"]
    root_rows = []
    detail_header = ["root_id", "canonical", "word", "morpheme_form_in_word", "position"]
    detail_rows = []
    for m in roots:
        root_rows.append([
            m._id, m.canonical, "；".join(m._variants), m.meaning_zh,
            m._word_count, len(m._variants),
        ])
        seen = set()
        for w, form, pos, _mean in m.rows:
            trip = (w, form, pos)
            if trip in seen:
                continue
            seen.add(trip)
            detail_rows.append([m._id, m.canonical, w, form, pos])
    write_csv(OUT_DIR / "roots.csv", root_header, root_rows)
    write_csv(OUT_DIR / "root-words.csv", detail_header, detail_rows)
    write_xlsx(
        OUT_DIR / "prefixes-suffixes.xlsx",
        sheets=[("affixes", affix_header, affix_rows, [8, 12, 18, 36, 28, 12, 12, 60])],
    )
    write_xlsx(
        OUT_DIR / "roots.xlsx",
        sheets=[
            ("roots", root_header, root_rows, [8, 22, 36, 28, 12, 12]),
            ("root_words", detail_header, detail_rows, [10, 22, 36, 22, 10]),
        ],
    )

def run_qa(morphs, occs):
    report = {"checks": [], "ok": True}

    def morphs_for(word):
        return [m for m in morphs if any(w == word for w, *_ in m.rows)]

    def check(name, ok, detail):
        report["checks"].append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            report["ok"] = False

    cap = next((m for m in morphs if m.family_id == "root:cap"), None)
    words_cap = {w for w, *_ in cap.rows} if cap else set()
    check(
        "receive-reception-recipient same root",
        cap is not None and {"receive", "reception", "recipient"} <= words_cap,
        f"word_count={getattr(cap,'_word_count',None)}; "
        f"receive={('receive' in words_cap)}, reception={('reception' in words_cap)}, "
        f"recipient={('recipient' in words_cap)}; variants={getattr(cap,'_variants',None)}",
    )

    ten = next((m for m in morphs if m.family_id == "root:ten"), None)
    words_ten = {w for w, *_ in ten.rows} if ten else set()
    need = {"contain", "retain", "maintain", "retention"}
    check(
        "contain-retain-maintain-retention same root",
        ten is not None and need <= words_ten,
        f"word_count={getattr(ten,'_word_count',None)}; missing={sorted(need-words_ten)}; "
        f"variants={getattr(ten,'_variants',None)}",
    )

    spect = next((m for m in morphs if m.family_id == "root:spect"), None)
    spect_words = {w for w, *_ in spect.rows} if spect else set()
    inspire_occs = [(o.form, o.meaning) for o in occs if o.word == "inspire"]
    check(
        "inspect in spect, inspire not in spect",
        spect is not None and "inspect" in spect_words and "inspire" not in spect_words,
        f"inspect={('inspect' in spect_words)}, inspire={('inspire' in spect_words)}; "
        f"inspire source={inspire_occs}",
    )

    def prefix_of(word):
        return [f"{m.canonical}|{m.meaning_zh}|{m.family_id}"
                for m in morphs_for(word) if m.typ == "prefix"]

    imp_p = [m for m in morphs_for("import") if m.typ == "prefix"]
    imp_imposs = [m for m in morphs_for("impossible") if m.typ == "prefix"]
    check(
        "import/impossible im- split into vs not",
        any(m.family_id == "pref:in-into" for m in imp_p)
        and any(m.family_id == "pref:in-neg" for m in imp_imposs)
        and not any(m.family_id == "pref:in-neg" for m in imp_p)
        and not any(m.family_id == "pref:in-into" for m in imp_imposs),
        f"import={prefix_of('import')}; impossible={prefix_of('impossible')}",
    )

    bad_ex = []
    for m in morphs:
        if m.typ in {"prefix", "suffix", "combining"}:
            n = len(m._examples)
            wcount = m._word_count
            if n > 10:
                bad_ex.append((m.canonical, m.typ, n, wcount, "gt10"))
            elif wcount <= 10 and n != wcount:
                bad_ex.append((m.canonical, m.typ, n, wcount, "not_all_when_few"))
            elif wcount > 10 and n != 10:
                bad_ex.append((m.canonical, m.typ, n, wcount, "not_exactly_10"))
    check("affix examples <=10 (exactly 10 if word_count>10, else all)",
          len(bad_ex) == 0, f"violations={len(bad_ex)}; sample={bad_ex[:8]}")

    bad_roots = []
    for m in morphs:
        if m.typ == "root":
            actual = len({w for w, *_ in m.rows})
            if m._word_count != actual:
                bad_roots.append((m.canonical, m._word_count, actual))
    check("root word_count equals all unique derivatives",
          len(bad_roots) == 0, f"violations={len(bad_roots)}; sample={bad_roots[:5]}")

    def is_sorted(seq):
        keys = [(-m._word_count, m.canonical.lower(), m.meaning_zh) for m in seq]
        return keys == sorted(keys)

    check("global morpheme sort by word_count desc", is_sorted(morphs), "ok" if is_sorted(morphs) else "not sorted")
    affixes = [m for m in morphs if m.typ in {"prefix", "suffix", "combining"}]
    roots = [m for m in morphs if m.typ == "root"]
    check("affix export sort", is_sorted(affixes), "ok" if is_sorted(affixes) else "not sorted")
    check("root export sort", is_sorted(roots), "ok" if is_sorted(roots) else "not sorted")

    try:
        conn = sqlite3.connect(str(DB_PATH))
        c = conn.cursor()
        n_m = c.execute("SELECT COUNT(*) FROM morphemes").fetchone()[0]
        n_w = c.execute("SELECT COUNT(*) FROM morpheme_words").fetchone()[0]
        q = c.execute(
            "SELECT canonical, type, meaning_zh, word_count, variants "
            "FROM morphemes WHERE family_id IN ('pref:in-neg','pref:in-into') "
            "ORDER BY meaning_zh"
        ).fetchall()
        conn.close()
        check("sqlite3 opens and queries", n_m == len(morphs) and n_w > 0,
              f"morphemes={n_m}, word_rows={n_w}, in- rows={q}")
    except Exception as e:
        check("sqlite3 opens and queries", False, str(e))

    type_counts = Counter(m.typ for m in morphs)
    merged_groups = sum(1 for m in morphs if len(m._variants) > 1)
    family_merged = sum(1 for m in morphs if m.from_family and len(m._variants) > 1)
    report["stats"] = {
        "morpheme_total": len(morphs),
        "by_type": dict(type_counts),
        "variant_groups_gt1": merged_groups,
        "curated_families_with_gt1_variants": family_merged,
        "curated_families_present": sum(1 for m in morphs if m.from_family),
        "source_rows_words": len({o.word for o in occs}),
        "source_occurrences": len(occs),
    }
    return report

def write_readme(morphs, qa):
    def top(typ, n):
        return [m for m in morphs if m.typ == typ][:n]

    def fmt(m):
        vars_ = " / ".join(m._variants)
        return f"| {m.canonical} | {vars_} | {m.meaning_zh} | {m._word_count} |"

    stats = qa["stats"]
    L = []
    L.append("# 英语语素关联数据库")
    L.append("")
    L.append("本目录根据全量词根拆分表 `../full-word-roots.csv` 统计词根、前缀、后缀、组合形式与单词的关联，并把同一语素的字母/拼写变体合并为一条。源宽表（`full-word-roots.*`、`sample-word-roots.*`）未被修改。")
    L.append("")
    L.append("## 文件")
    L.append("")
    L.append("| 文件 | 说明 |")
    L.append("|------|------|")
    L.append("| `morpheme-relations.sqlite` | 主数据库（SQLite） |")
    L.append("| `prefixes-suffixes.csv` / `.xlsx` | 前缀、后缀、组合形式：规范形、变体、含义、衍生词数、最多 10 个例词 |")
    L.append("| `roots.csv` / `.xlsx` | 词根一览（xlsx 含 `root_words` 明细表） |")
    L.append("| `root-words.csv` | 词根全部衍生词明细（root_id, word, form, position） |")
    L.append("| `families.tsv` | 预定义变体家族（建库脚本读取） |")
    L.append("| `README.md` | 本说明 |")
    L.append("| `build_morpheme_db.py` | 建库脚本（可复现） |")
    L.append("")
    L.append("## 规模")
    L.append("")
    L.append(f"- 源词条：{stats['source_rows_words']:,}（语素出现次数 {stats['source_occurrences']:,}）")
    L.append(f"- 语素总条数：**{stats['morpheme_total']:,}**")
    L.append(
        f"- 按类型：前缀 {stats['by_type'].get('prefix', 0):,}；"
        f"后缀 {stats['by_type'].get('suffix', 0):,}；"
        f"词根 {stats['by_type'].get('root', 0):,}；"
        f"组合形式 {stats['by_type'].get('combining', 0):,}"
    )
    L.append(
        f"- 含 2 个及以上拼写变体的语素：**{stats['variant_groups_gt1']:,}** 组"
        f"（其中来自预定义变体家族的 {stats['curated_families_with_gt1_variants']:,} 组）"
    )
    L.append("")
    L.append("## 合并规则")
    L.append("")
    L.append("把同一语素因同化、拼写变体或词干交替形成的不同形式合并为一条，并给出规范形、全部变体和简短中文基本义。")
    L.append("")
    L.append("**必须是同一语素的形式变体，不是偶尔形似的不同语素。** 主要原则：")
    L.append("")
    L.append("1. **用含义区分同形异义语素**：如 `in-`/`im-`/`il-`/`ir-` 分成「向内、入」与「不、无」两条；`-er` 分成施事/工具后缀与比较级（比较级不与 `-or` 合并）；`tent` 按「持、握」并入 `ten/tain`，按「伸、张」并入 `tend/tens`。")
    L.append("2. **前缀同化族**（在含义一致时合并）：`in-/im-/il-/ir-`（否定与向内各一条）；`ad-/ac-/af-/ag-/al-/ap-/ar-/as-/at-`（本表中 `an-` 多为希腊语否定，不并入 `ad-`）；`con-/com-/col-/cor-/co-`；`sub-/suc-/suf-/sug-/sum-/sup-/sus-/su-`（本表 `sur-` 几乎都是「在上、超」，与 `sub-` 不是同一语素，单独成条）；`ex-/e-/ef-/ec-`（「出、向外」；电子义 `e-` 如 e-book 另条）；`ob-/oc-/of-/op-`；`syn-/sym-/syl-/sys-`；以及 `en-/em-`、`dis-/dif-/di-`（分开/否定，与「二、两」的 `di-` 分开）、`ab-/abs-`、`trans-/tra-`、`anti-/ant-`、`a-/an-`（希腊语否定）等。")
    L.append("3. **后缀变体**：`-ion/-tion/-sion/-ation/-ition`；`-able/-ible`；`-ant/-ent`；`-ance/-ence`；`-ize/-ise`；施事 `-er/-or`（比较级 `-er` 另条）；以及 `-ous/-ious/-eous`、`-ify/-fy`、`-s/-es` 等明显拼写变体。")
    L.append("4. **词根/词干交替**：`cap/capt/cip/ceive/cept`；`ten/tain/tent`；`dict/dic`；`duc/duce/duct`；`scrib/script`；`spect/spic`；`tend/tens/tent`；`fac/fact/fic/fect`；`pon/pos/posit`；`mit/miss`；`vert/vers`；`pend/pens`；`claim/clam`；`ceed/cede/cess` 等。同一语素在表中带或不带连字符（如 `-ceive` 与 `ceive`）一律合并。")
    L.append("5. **不合并**仅外形相似的不同语素，例如：`un-` 与否定 `in-`；比较级 `-er` 与施事 `-er`；`sur-`（在上）与 `sub-`；`an-`（希腊语「非」）与 `ad-`。")
    L.append("6. 同一形式仅大小写不同时，记作一个变体（保留出现最多的大小写）。")
    L.append("")
    L.append("源表对个别语素的标注并不总是精确（例如部分 `a-` 被标成「非、无」，但 `ablaze`、`alive` 实为「在、处于」；`inspire` 被拆成 `spire`「尖塔」而非「呼吸」）。建库时对能用含义或词形可靠区分的情况做了分流，但**不改写源表的切分**。")
    L.append("")
    L.append("## 列出单词的规则")
    L.append("")
    L.append("- **前缀、后缀、组合形式**：每个列出最多 **10** 个例词（不足 10 个则全部列出）。优先单词语、常见、切分清晰、能看出该语素作用的词，并尽量覆盖不同变体；全部派生词仍写入数据库 `morpheme_words`，例词以 `is_example=1` 标记。")
    L.append("- **词根**：列出该词根的 **全部** 衍生词，一个不漏（见 `root-words.csv` 与 xlsx 的 `root_words` 表）。")
    L.append("- 全部按「衍生词数量从多到少」排序，数量相同则按规范形字母序（再按含义）。")
    L.append("- 一个单词可属于多个语素（如 `reconstruction` 同时属于 `re-`、`con-`、`stru/struct`、`-ion`）。")
    L.append("")
    L.append("## 语素分类")
    L.append("")
    L.append("- `prefix`：功能性前缀（`un-`、`re-`、`in-` 等）。")
    L.append("- `suffix`：派生/屈折后缀（`-ing`、`-ion`、`-able` 等）。")
    L.append("- `root`：自由或黏着词根/词干（含表中写成 `-ceive`、`tain` 的黏着词根）。")
    L.append("- `combining`：希腊/拉丁组合形式（`bio-`、`tele-`、`-logy`、`-scope` 等）。展示规则与前后缀相同（各 10 个例词）。")
    L.append("")
    L.append("## 数据库结构")
    L.append("")
    L.append("```sql")
    L.append("morphemes(id, canonical, type, meaning_zh, variant_count, word_count, variants, examples, family_id, merged)")
    L.append("morpheme_variants(id, morpheme_id, form, occurrence_count)")
    L.append("morpheme_words(id, morpheme_id, word, morpheme_form_in_word, position, is_example)")
    L.append("```")
    L.append("")
    L.append("索引：`morphemes(type)`、`morphemes(word_count)`、`morphemes(canonical)`、`morpheme_words(word)`、`morpheme_words(morpheme_id)`、`morpheme_variants(form)`。")
    L.append("")
    L.append("查询示例：")
    L.append("")
    L.append("```sql")
    L.append("SELECT canonical, variants, meaning_zh, word_count")
    L.append("FROM morphemes WHERE type='root' ORDER BY word_count DESC, canonical LIMIT 15;")
    L.append("")
    L.append("SELECT word, morpheme_form_in_word, position FROM morpheme_words")
    L.append("WHERE morpheme_id = (SELECT id FROM morphemes WHERE canonical='ten/tain' AND type='root');")
    L.append("")
    L.append("SELECT word, morpheme_form_in_word FROM morpheme_words")
    L.append("WHERE morpheme_id = (SELECT id FROM morphemes WHERE family_id='pref:in-neg') AND is_example=1;")
    L.append("```")
    L.append("")
    L.append("## 衍生词最多的语素")
    L.append("")
    for title, typ, n in (("前 20 个词根", "root", 20), ("前 20 个前缀", "prefix", 20), ("前 20 个后缀", "suffix", 20)):
        L.append(f"### {title}")
        L.append("")
        L.append("| 规范形 | 变体 | 含义 | 衍生词数 |")
        L.append("|--------|------|------|----------|")
        for m in top(typ, n):
            L.append(fmt(m))
        L.append("")
    L.append("## 复现")
    L.append("")
    L.append("```bash")
    L.append("python3 /workspace/word-root-table/morpheme-db/build_morpheme_db.py")
    L.append("```")
    L.append("")
    L.append("只读取 `../full-word-roots.csv`，全部产出写在本目录。")
    L.append("")
    (OUT_DIR / "README.md").write_text("\n".join(L), encoding="utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Reading {SRC_CSV} ...")
    occs = load_occurrences()
    n_words = len({o.word for o in occs})
    print(f"  occurrences={len(occs):,} words={n_words:,}")
    morphs = aggregate(occs)
    print(f"  morphemes={len(morphs):,}")

    examples_map = {}
    for m in morphs:
        rows = [{"word": w, "form": form, "position": pos} for w, form, pos, _ in m.rows]
        if m.typ in {"prefix", "suffix", "combining"}:
            examples_map[m.key] = pick_examples(rows, m.typ, 10)
        else:
            examples_map[m.key] = []
        m._variants = variant_list(m)
        m._examples = examples_map.get(m.key, [])
        m._word_count = unique_word_count(m)

    print("Writing SQLite ...")
    info = write_sqlite(morphs, examples_map)
    print(f"  {info}")
    print("Writing CSV/XLSX ...")
    write_csv_xlsx(morphs)
    print("QA ...")
    qa = run_qa(morphs, occs)
    QA_PATH.write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding="utf-8")
    write_readme(morphs, qa)

    def show(title, typ, n):
        print(f"\n== {title} ==")
        for m in [x for x in morphs if x.typ == typ][:n]:
            print(f"  {m._word_count:5d}  {m.canonical:24s}  [{ ' / '.join(m._variants) }]  {m.meaning_zh}")

    print("\n========== SUMMARY ==========")
    print("types:", qa["stats"]["by_type"])
    print("total:", qa["stats"]["morpheme_total"], "variant_groups>1:", qa["stats"]["variant_groups_gt1"])
    show("TOP 15 ROOTS", "root", 15)
    show("TOP 10 PREFIXES", "prefix", 10)
    show("TOP 10 SUFFIXES", "suffix", 10)
    print("\n== QA ==")
    for c in qa["checks"]:
        flag = "OK " if c["ok"] else "FAIL"
        print(f"  [{flag}] {c['name']}: {c['detail'][:400]}")
    print("QA overall:", qa["ok"])
    for p in sorted(OUT_DIR.iterdir()):
        if p.is_file():
            print(f"  {p}  {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
