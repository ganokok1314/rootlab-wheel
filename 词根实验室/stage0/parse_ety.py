#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 统一解析 Wiktionary 两套构词模板
  旧式： {{prefix|en|un|happy}}  {{suffix|en|happy|ness}}  {{compound|en|black|bird}}
         简写： {{pre}} {{suf}} {{af}} {{com}} {{confix}}
  新式： {{ety|en|:af|beautiful|-ly}}  {{etymon|en|:af|anti-|disestablishmentarianism}}
成分可能带： 语言前缀 enm: / la: / grc:  ；修饰 <id:adverbial> ；方向符 > <<  ；星号 *
"""
import json, os, re, glob
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")

OLD = {"prefix": "affix", "pre": "affix", "suffix": "affix", "suf": "affix",
       "affix": "affix", "af": "affix",
       "compound": "compound", "com": "compound",
       "confix": "confix", "circumfix": "circumfix", "blend": "blend",
       # surf = surface analysis：共时构词分析，最贴合学习者
       "surf": "surface"}
NEW = {"ety", "etymon", "ety+"}
KIND = {":af": "affix", ":com": "compound", ":bor": "borrow", ":der": "derive",
        ":inh": "inherit", ":cal": "calque", ":clq": "calque", ":blend": "blend",
        ":confix": "confix", ":pre": "affix", ":suf": "affix", ":circumfix": "circumfix",
        ":univ": "univerbation", ":back-form": "backformation", ":bf": "backformation",
        ":clip": "clipping", ":abbr": "abbreviation", ":acronym": "acronym",
        ":afeq": "affix-eq", ":com+" : "compound"}
NAMED = {"tree", "text", "etydate", "id", "gloss", "t", "tr", "pos", "nocat", "sort",
         "lang", "sc", "notext", "nodot", "nocap", "caps", "lit", "q", "qq", "alt",
         "nocat", "pagename", "title", "nodisplay", "noenum"}

LANG_RE = re.compile(r"^([a-z]{2,3}(?:-[a-z]+)?):(?!//)(.*)$")

def clean_form(s):
    """剥离语言前缀、修饰标签、方向符，返回纯净词素形式"""
    s = s.strip()
    mods = dict(re.findall(r"<([a-zA-Z]+):([^>]*)>", s))
    s = re.sub(r"<[^>]*>", "", s)
    s = s.strip()
    lang = None
    m = LANG_RE.match(s)
    if m and m.group(2):
        lang, s = m.group(1), m.group(2).strip()
    # 方向符
    s = re.sub(r"^[<>+]+", "", s)
    s = re.sub(r"[<>+]+$", "", s)
    s = s.strip()
    return s, lang, mods

def positional(a):
    """取位置参数，按数字排序"""
    kv = [(int(k), v) for k, v in a.items() if k.isdigit()]
    kv.sort()
    return [v for _, v in kv]

def parse_tpl(t):
    """解析单个模板 → {kind, parts:[{form,lang}], src}"""
    name = (t.get("name") or "").lower()
    a = t.get("args") or {}
    pos = positional(a)
    if len(pos) < 2:
        return None
    lang = pos[0]
    rest = pos[1:]

    if name in OLD:
        kind = OLD[name]
        items = rest
    elif name in NEW:
        kind = None
        if rest and rest[0].startswith(":"):
            kind = KIND.get(rest[0].lower(), rest[0])
            items = rest[1:]
        else:
            items = rest
        if kind is None:
            return None      # 只有语言/词源树，不含构词
    else:
        return None

    parts = []
    for v in items:
        f, l, mods = clean_form(v)
        if not f or f.startswith(":") or f.lower() in NAMED:
            continue
        parts.append({"form": f, "lang": l or lang, "mods": mods})
    if len(parts) < 2:
        return None
    return {"kind": kind, "parts": parts, "src": name, "lang": lang}

def word_constructions(d):
    """汇总一个词条的全部构词模板，按可信度排序去重
    优先级：surf（共时表面分析）> affix/compound 旧式 > ety 新式
    """
    out, seen = [], set()
    for t in d.get("etymology_templates") or []:
        p = parse_tpl(t)
        if not p:
            continue
        # ety/etymon 的成分可能混入语源祖先（enm:transporten），只保留当前语言的成分
        if p["src"] in NEW:
            base_lang = p["lang"]
            keep = [x for x in p["parts"] if x["lang"] == base_lang]
            if len(keep) >= 2:
                p["parts"] = keep
            elif any(x["lang"] != base_lang for x in p["parts"]):
                continue      # 全是外语成分 → 这是跨语言词源，不是英语构词
        key = (p["kind"], tuple(x["form"] for x in p["parts"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(p)
    rank = {"surface": 0, "affix": 1, "compound": 1, "confix": 1, "blend": 1}
    out.sort(key=lambda p: rank.get(p["kind"], 2))
    return out

def reconstruct(parts, word):
    """重构校验：拼接 == 词面？允许相邻重复字母合并（ex+sist→exist）"""
    s = "".join(p["form"] for p in parts)
    w = word.lower()
    if s.lower() == w:
        return True, "exact"
    o = ""
    for ch in s.lower():
        if o and o[-1] == ch:
            continue
        o += ch
    if o == w:
        return True, "merged"
    # 允许成分自带连字符
    s2 = s.replace("-", "")
    if s2.lower() == w:
        return True, "hyphen"
    return False, "fail"

def load_all():
    out = []
    for fn in sorted(glob.glob(os.path.join(PAGES, "English__*.jsonl"))):
        w = os.path.basename(fn)[len("English__"):-len(".jsonl")]
        for line in open(fn, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            if d.get("word", "").lower() != w.lower():
                continue
            out.append(d)
    return out

if __name__ == "__main__":
    items = load_all()
    byword = defaultdict(list)
    for d in items:
        byword[d["word"].lower()].append(d)

    kind_counter = Counter()
    src_counter = Counter()
    rows = []
    for w, ds in byword.items():
        cons = []
        for d in ds:
            cons += word_constructions(d)
        if not cons:
            rows.append({"w": w, "kind": None, "parts": [], "how": "no-construction"})
            continue
        c = cons[0]
        kind_counter[c["kind"] or "(none)"] += 1
        src_counter[c["src"]] += 1
        ok, how = reconstruct(c["parts"], w)
        rows.append({"w": w, "kind": c["kind"], "parts": c["parts"],
                     "how": how if ok else "reconstruct-fail", "src": c["src"]})

    print(f"词 {len(byword)} 个\n")
    print("=== 构词类型分布 ===")
    for k, c in kind_counter.most_common():
        print(f"  {str(k):14s} {c}")
    print("\n=== 命中的模板名 ===")
    for k, c in src_counter.most_common():
        print(f"  {k:10s} {c}")

    print("\n=== 逐词 ===")
    print(f"{'word':32s} {'kind':11s} {'check':16s} 成分")
    for r in rows:
        fs = " + ".join(p["form"] for p in r["parts"]) or "-"
        print(f"{r['w'][:32]:32s} {str(r['kind'])[:11]:11s} {r['how']:16s} {fs}")

    n = len(rows)
    have = sum(1 for r in rows if r["kind"])
    ok = sum(1 for r in rows if r["how"] in ("exact", "merged", "hyphen"))
    print(f"\n=== 汇总（{n} 词）===")
    print(f"  有构词模板          : {have} ({have/n*100:.0f}%)")
    print(f"  重构校验通过        : {ok} ({ok/n*100:.0f}%)")
    print(f"  无构词模板（借词等）: {n-have} ({(n-have)/n*100:.0f}%)")
