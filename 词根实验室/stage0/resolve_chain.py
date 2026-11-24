#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 递归回溯解析器
英语词没有构词模板时，顺着 {{der}}/{{bor}}/{{inh}}/{{uder}} 跳到源语言词条，
直到找到带 affix/compound 模板的祖先词，或到达原子词元（词根）。

链路示例：
  exist(en)  --der la--> exsisto(la)  ==  ex- + sistō   ← 命中
  consist(en)--uder frm-> consister(frm)--der la--> consisto(la) == con- + sistō
"""
import json, os, re, sys, time, unicodedata, urllib.parse, urllib.request
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "pages")
os.makedirs(PAGES, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (research; morpheme-feasibility)"}
MAX_DEPTH = 4

# 消融开关（Ablation）：DISABLE=etymon 关闭 etymon 链解析
_OFF = set(x.strip() for x in os.environ.get("DISABLE", "").split(",") if x.strip())

# Wiktionary 语言代码 → kaikki 目录名
LANG = {
    "en": "English", "la": "Latin", "fr": "French", "frm": "Middle French",
    "fro": "Old French", "enm": "Middle English", "ang": "Old English",
    "grc": "Ancient Greek", "de": "German", "it": "Italian", "es": "Spanish",
    "nl": "Dutch", "ine-pro": "Proto-Indo-European", "gem-pro": "Proto-Germanic",
    "gmw-pro": "Proto-West Germanic", "non": "Old Norse", "goh": "Old High German",
    "gmh": "Middle High German", "ML.": "Medieval Latin", "EL.": "Late Latin",
    "LL.": "Late Latin", "grc-koi": "Koine Greek", "sa": "Sanskrit",
    "fro": "Old French", "pro": "Old Occitan", "it": "Italian", "pt": "Portuguese",
    "ca": "Catalan", "dum": "Middle Dutch", "odt": "Old Dutch", "osx": "Old Saxon",
    "la-med": "Medieval Latin", "la-lat": "Late Latin", "la-ecc": "Latin",
    "ML.": "Medieval Latin", "EL.": "Late Latin", "LL.": "Late Latin",
    "gkm": "Byzantine Greek", "grc-x-koine": "Koine Greek",
}
# 借词/派生类模板：需要跳转
JUMP = {"der", "bor", "inh", "uder", "cal", "calque", "borrowed", "derived",
        "inherited", "sl", "lbor", "obor", "abbr", "blend"}

# 祖先语言的教学价值优先级（数字越小越优先）
# 拉丁/希腊的构词拆解最规范，日耳曼语次之，原始语的重构形式（含 *）最差
LANG_PRI = {
    "Latin": 0, "Late Latin": 0, "Medieval Latin": 0, "Ancient Greek": 0,
    "French": 1, "Old French": 1, "Middle French": 1,
    "Italian": 2, "Spanish": 2, "German": 2, "Dutch": 2, "Old Norse": 2,
    "Middle English": 4, "Old English": 4, "Middle Dutch": 4,
    "Old High German": 4, "Middle High German": 4, "Old Saxon": 4,
    "Proto-Indo-European": 9, "Proto-Germanic": 9, "Proto-West Germanic": 9,
}

def strip_acc(s):
    """去变音符号与长音符，用于词条查找"""
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")

def url_of(lang, word):
    lw = word.lower()
    d = urllib.parse.quote(lang, safe="")
    a = urllib.parse.quote(lw[0], safe="")
    b = urllib.parse.quote(lw[:2], safe="")
    c = urllib.parse.quote(lw, safe="")
    return f"https://kaikki.org/dictionary/{d}/meaning/{a}/{b}/{c}.jsonl"

def fetch(lang, word):
    """抓一个词条，返回 dict 或 None
    注意：kaikki 的拉丁语词条标题常不带长音符（consisto），而模板里写 consistō，
    所以缓存键与匹配都用 strip_acc 归一化。
    """
    key = strip_acc(word).lower()
    safe = re.sub(r"[^\w\-.]+", "_", f"{lang}__{strip_acc(word)}")
    fn = os.path.join(PAGES, safe + ".jsonl")
    if os.path.exists(fn):
        try:
            for line in open(fn, encoding="utf-8"):
                if not line.strip():
                    continue
                d = json.loads(line)
                if d.get("word", "").lower() == word.lower():
                    return d
            # 再放宽到去变音符比较
            for line in open(fn, encoding="utf-8"):
                if not line.strip():
                    continue
                d = json.loads(line)
                if strip_acc(d.get("word", "")).lower() == key:
                    return d
        except Exception:
            pass
    for cand in dict.fromkeys([word, strip_acc(word)]):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url_of(lang, cand), headers=UA), timeout=20)
            data = r.read()
            hits = []
            for line in data.decode("utf-8", "ignore").splitlines():
                if not line.strip():
                    continue
                try:
                    hits.append(json.loads(line))
                except Exception:
                    continue
            if not hits:
                return None
            open(fn, "wb").write(data)
            for d in hits:
                if d.get("word", "").lower() == cand.lower():
                    return d
            for d in hits:
                if strip_acc(d.get("word", "")).lower() == strip_acc(cand).lower():
                    return d
            return hits[0]
        except urllib.error.HTTPError as e:
            if e.code == 404:
                continue
            time.sleep(0.8)
        except Exception:
            time.sleep(0.8)
    return None

# 复用统一解析器
import importlib.util
spec = importlib.util.spec_from_file_location("pe", os.path.join(HERE, "parse_ety.py"))
pe = importlib.util.module_from_spec(spec); spec.loader.exec_module(pe)

def constructions(d):
    return pe.word_constructions(d)

def parse_etymon_chain(s):
    """解析 etymon 里内嵌的语源链表达式。

    格式：enm:circumstaunce<ety:der<fro:circonstance<ety:slbor<la:circumstāntia>>>>
          ^ 当前词          ^ 关系标记(跳过)  ^ 祖先词
    注意表达式里还混着内联注解 <t:gloss>、<text:...>，它们长成 `t:xxx` 的样子，
    必须靠"语言代码是否在 LANG 表里"过滤掉。
    """
    out = []
    for m in re.finditer(r"([a-z][a-z0-9\-]*):([^<>]+)", s):
        lang, word = m.group(1), m.group(2).strip()
        if lang not in LANG:
            continue
        if not word or word in ("-", "—", "?", "?"):
            continue
        out.append((lang, word))
    return out

def parse_etymon_args(a):
    """解析 etymon/ety 的位置参数，返回 (relations, components)。

    两套语法并存：
      ① 链表达式   {1:en, 2::inh, 3:'enm:x<ety:der<fro:y<ety:slbor<la:z>>>>'}
      ② 成分列表   {1:la, 2:':from<text:...>', 3:'distō'}   ← :rel 标记后跟目标词
                   {1:la, 2:'circumstāns<t:...>'}            ← 单成分=来源跳转
                   {1:en, 2:'un-', 3:'believ', 4:'-able'}    ← 多成分=构词拆解
    """
    vals = [(int(k), v) for k, v in a.items() if k.isdigit()]
    vals.sort()
    vals = [v for _, v in vals]
    if not vals:
        return [], []
    cur_lang, rest = vals[0], vals[1:]

    # ① 链表达式
    chain = []
    for v in rest:
        if isinstance(v, str) and "<ety:" in v:
            chain += parse_etymon_chain(v)
    if chain:
        return chain, []

    def clean(x):
        return re.sub(r"<[^>]*>", "", x).strip() if isinstance(x, str) else ""

    rels, comps = [], []
    i = 0
    while i < len(rest):
        core = clean(rest[i])
        if not core:
            i += 1
            continue
        if core.startswith(":"):
            # 关系标记（:from / :der / :inh…），下一个参数是目标
            nxt = clean(rest[i + 1]) if i + 1 < len(rest) else ""
            if nxt:
                head = nxt.split(":", 1)[0]
                if ":" in nxt and head in LANG:
                    l, w = nxt.split(":", 1)
                    rels.append((l, w))
                else:
                    rels.append((cur_lang, nxt))
            i += 2
            continue
        head = core.split(":", 1)[0]
        if ":" in core and head in LANG:
            l, w = core.split(":", 1)
            rels.append((l, w))
        else:
            comps.append(core)
        i += 1

    # 单成分且无关系标记 = "源自该词"的跳转
    if len(comps) == 1 and not rels:
        rels.append((cur_lang, comps[0]))
        comps = []
    return rels, comps

def jump_targets(d):
    """从借词/派生模板里取出 (目标语言, 目标词)。
    同时处理两类模板：
      ① der/bor/inh/uder… 三个位置参数   {1:en, 2:la, 3:word}
      ② etymon/ety 的链表达式与成分列表
    """
    out = []
    for t in d.get("etymology_templates") or []:
        name = (t.get("name") or "").lower()
        a = t.get("args") or {}

        if name in ("etymon", "ety") and "etymon" not in _OFF:
            rels, _comps = parse_etymon_args(a)
            for lang, word in rels:
                out.append((lang, word, "etymon"))
            continue

        if name not in JUMP:
            continue
        pos = [(int(k), v) for k, v in a.items() if k.isdigit()]
        pos.sort()
        vals = [v for _, v in pos]
        if len(vals) < 3:
            continue
        src_lang, tgt_lang, tgt_word = vals[0], vals[1], vals[2]
        # 模板第一个参数是当前语言，第二个是目标语言，第三个是目标词
        tgt_word = re.sub(r"<[^>]*>", "", tgt_word).strip()
        tgt_word = re.sub(r"^[<>+*]+|[<>+*]+$", "", tgt_word).strip()
        # 目标词可能写成 "expīrō,exspīrō" 或 "a/b"，取第一个
        tgt_word = re.split(r"[,/;]", tgt_word)[0].strip()
        if not tgt_lang or not tgt_word or tgt_word in ("-", "—", "?", "?"):
            continue
        out.append((tgt_lang, tgt_word, name))

    # 去重：同一 (语言, 词) 常被 etymon 链与 der/inh 模板重复给出
    seen, dedup = set(), []
    for tl, tw, tn in out:
        k = (tl, strip_acc(tw).lower())
        if k in seen:
            continue
        seen.add(k)
        dedup.append((tl, tw, tn))
    # 按语言价值排序：拉丁/希腊优先，原始语最后
    dedup.sort(key=lambda x: LANG_PRI.get(LANG.get(x[0], ""), 5))
    return dedup


def lemma_of(d):
    """若该词条是变形形式，返回其 lemma（senses[].form_of / alt_of）"""
    for s in d.get("senses") or []:
        for key in ("form_of", "alt_of"):
            v = s.get(key)
            if isinstance(v, list) and v and isinstance(v[0], dict):
                w = v[0].get("word")
                if w:
                    return re.sub(r"<[^>]*>", "", w).strip()
    return None

def resolve(word, lang="en", depth=0, path=None, verbose=False):
    """
    返回 (status, hit, path)
      status: 'local'   当前词条自带构词模板
              'ancestor' 祖先词条带构词模板
              'atom'    到达原子词元（无拆解，且是词根/底层词）
              'deadend' 链条断（404 或模板缺失）
              'maxdepth'
    """
    path = path or []
    if depth > MAX_DEPTH:
        return "maxdepth", None, path
    if (lang, word.lower()) in {(l, w.lower()) for l, w, _ in path}:
        return "deadend", None, path + [(lang, word, "cycle")]
    d = fetch(lang, word)
    if not d:
        return "deadend", None, path + [(lang, word, "404")]
    cons = constructions(d)
    if cons:
        return ("local" if depth == 0 else "ancestor"), cons[0], path + [(lang, word, "HIT")]
    # ① 变形形式 → 跳到 lemma（submittere→submittō, correctus→corrigō）
    lem = lemma_of(d)
    if lem and lem.lower() != word.lower():
        st, hit, p = resolve(lem, lang, depth + 1, path + [(lang, word, "→lemma")], verbose)
        if st in ("local", "ancestor", "atom"):
            return st, hit, p
    tgts = jump_targets(d)
    if not tgts:
        return "atom", None, path + [(lang, word, "atom")]
    best_atom = None
    for tl, tw, tname in tgts:
        tl_name = LANG.get(tl)
        if not tl_name:
            continue
        st, hit, p = resolve(tw, tl_name, depth + 1, path + [(lang, word, f"--{tname}-->")], verbose)
        if st in ("local", "ancestor"):
            return "ancestor", hit, p
        if st == "atom":
            best_atom = p
    if best_atom:
        return "atom", None, best_atom
    return "deadend", None, path + [(lang, word, "no-jump")]

if __name__ == "__main__":
    import glob
    words = sorted({os.path.basename(f)[len("English__"):-len(".jsonl")]
                    for f in glob.glob(os.path.join(PAGES, "English__*.jsonl"))})
    stat = Counter()
    results = []
    for w in words:
        st, hit, path = resolve(w, "English")
        stat[st] += 1
        parts = " + ".join(p["form"] for p in hit["parts"]) if hit else "-"
        chain = " ".join(f"{l}:{x}[{n}]" for l, x, n in path)
        results.append((w, st, parts, chain))
        print(f"{w[:30]:30s} {st:9s} {parts[:44]:46s} {chain[:70]}")

    print(f"\n=== 回溯结果（{len(words)} 词）===")
    for k, c in stat.most_common():
        print(f"  {k:10s} {c:3d} ({c/len(words)*100:.0f}%)")
