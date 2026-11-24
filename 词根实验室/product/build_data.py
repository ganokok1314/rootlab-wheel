#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
产品数据生成：把阶段 0.5 的解析结果变成可直接渲染的 JSON。

每个词输出：
  { w, rank, pos, zh,
    parts: [{ s(surface), l(lemma), r(role), zh, en, src }],
    fam: 同词根的其他词（按词频排序） }
"""
import csv, json, os, re, sys, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
S0 = os.path.join(LAB, "stage0")
sys.path.insert(0, HERE)
sys.path.insert(0, S0)

import wordparts as wp

def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s)
                if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z]", "", s)

# ---------- 词面区间对齐 ----------
import importlib.util
spec = importlib.util.spec_from_file_location("al", os.path.join(S0, "align_surface.py"))
al = importlib.util.module_from_spec(spec); spec.loader.exec_module(al)

def parse_parts(s):
    out = []
    for x in (s or "").split("+"):
        x = x.strip()
        if not x:
            continue
        if x.endswith("-") and not x.startswith("-"):
            role = "prefix"
        elif x.startswith("-") and not x.endswith("-"):
            role = "suffix"
        elif x.startswith("-") and x.endswith("-"):
            role = "circumfix"
        else:
            role = "root"
        out.append({"form": x, "role": role})
    return out

# ---------- 释义来源 ----------
def load_ecdict():
    ec = {}
    for r in csv.DictReader(open(os.path.join(LAB, "out", "candidates_50k.csv"), encoding="utf-8-sig")):
        ec[r["word"]] = r
    return ec

def load_wordroot():
    d = json.load(open(os.path.join(LAB, "data", "wordroot.txt"), encoding="utf-8"))
    idx = {}
    for k, v in d.items():
        forms = [k] + (v.get("synonyms") or "").split(",")
        for f in forms:
            for one in re.split(r"[,/]", f):
                one = norm(one.lstrip("-"))
                if one and one not in idx:
                    idx[one] = {"en": v.get("meaning", ""), "origin": v.get("origin", ""),
                                "class": v.get("class", "")}
    return idx

EC = load_ecdict()
ROOT = load_wordroot()

# 拉丁/希腊形式 → 词典词根的映射（facio → fac，sisto → sist，sto → stat）
_VAR = {}
try:
    _vd = json.load(open(os.path.join(S0, "root_variants.json"), encoding="utf-8")).get("variants", {})
    for k, v in _vd.items():
        _VAR[k] = [f for f, _c in sorted(v.get("votes", {}).items(), key=lambda x: -x[1])]
except Exception:
    pass
try:
    from latin_stems import SEED_VARIANTS
    for k, vs in SEED_VARIANTS.items():
        _VAR.setdefault(k, [])
        _VAR[k] = list(dict.fromkeys(vs + _VAR[k]))
except Exception:
    pass

LAT_TAIL = ["issim", "iss", "io", "eo", "o", "us", "um", "is", "a", "e", "or", "er",
            "are", "ere", "ire", "atus", "itus"]

def root_lookup(form):
    """把一个拉丁/希腊形式映射到词根形态（plaudo → plaud、totus → tot）"""
    f = norm(form)
    if not f:
        return None
    if f in ROOT or f in wp.ROOT_ZH:
        return f
    # ① 变体表优先：capio 的变体是 capt（抓取），而直接剥词尾会得到 cap（头），
    #    词源上 caput 和 capere 是两个不同的词根，必须靠变体表区分
    for c in _VAR.get(f, []):
        if c in ROOT or c in wp.ROOT_ZH:
            return c
    # ② 剥拉丁词尾（即使剥完不在词典里也返回，因为 ROOT_ZH 可能覆盖）
    for t in LAT_TAIL:
        if f.endswith(t) and len(f) - len(t) >= 3:
            b = f[: -len(t)]
            if b in ROOT or b in wp.ROOT_ZH:
                return b
    # ③ 剥词尾 + 变体表
    for t in LAT_TAIL:
        if f.endswith(t) and len(f) - len(t) >= 3:
            b = f[: -len(t)]
            for c in _VAR.get(b, []):
                if c in ROOT or c in wp.ROOT_ZH:
                    return c
    return None

def fix_role(parts):
    """Wiktionary 有时不给词缀加连字符（`{{af|en|dur|ing}}`），
    导致 -ing/-y/-ness 被当成词根。按位置 + 词缀表修正。"""
    n = len(parts)
    for i, p in enumerate(parts):
        if p["role"] != "root":
            continue
        b = norm(p["form"])
        if not b:
            continue
        if i == n - 1 and n > 1 and wp.lookup(b, "suffix"):
            p["role"] = "suffix"
        elif i == 0 and n > 1 and wp.lookup(b, "prefix"):
            p["role"] = "prefix"
    return parts

LAT_TAILS = {"o", "or", "us", "um", "is", "are", "ere", "ire", "atus", "itus",
             "io", "eo", "ans", "ens", "onis", "ae", "a"}

def looks_latin(lemma, surface):
    """判断词元写法是不是拉丁词典形（portō / volvō / tangō / cadō）。
    这类词形碰巧也是英文词典条目（Porto 波尔图、Volvo 沃尔沃、tango 探戈），
    直接查 ECDICT 会拿到完全无关的释义，必须先挡掉。

    判据只有两条，避免误伤 fire / care / where 这类英语词根：
      ① 带长音符 → 一定是拉丁
      ② 词元是「词面 + 拉丁词尾」的延长形（port→porto、volv→volvō）
     """
    s = (lemma or "").strip("-*")
    if re.search(r"[āēīōūȳăĕĭŏŭ]", s):
        return True
    b, sf = norm(s), norm(surface or "")
    if not sf or b == sf:
        return False
    return b.startswith(sf) and b[len(sf):] in LAT_TAILS

def explain(lemma, surface, role):
    """返回 (中文, 英文, 来源)"""
    b = norm(lemma)
    # ① 英语实词：词元是英语词而不是拉丁词典形，才用 ECDICT
    if role == "root" and b in EC and not looks_latin(lemma, surface):
        zh = (EC[b]["zh"] or "").split("\n")[0].split("\\")[0]
        zh = re.sub(r"^[a-z]+\.\s*", "", zh).strip()[:40]
        return zh, "", "ecdict"
    # ② 前后缀表（英语 + 拉丁/希腊后缀）
    hit = wp.lookup(lemma, role)
    if hit and hit["zh"]:
        return hit["zh"], hit["en"], hit["cls"]
    # ②b 按角色没查到就放开角色再查一次：bio-/neuro-/geo- 这类「构词成分」
    #     Wiktionary 有时标成前缀，词表里却归在希腊词根下
    hit = wp.lookup(lemma)
    if hit and hit["zh"]:
        return hit["zh"], hit["en"], hit["cls"]
    # ③ 词典词元（拉丁/希腊词根）：先做形态映射，再查中文词根表
    if role == "root":
        rk = root_lookup(lemma) or b
        en = ROOT.get(rk, {}).get("en", "") or ROOT.get(b, {}).get("en", "")
        if rk in wp.ROOT_ZH:
            return wp.ROOT_ZH[rk], en, "root-zh"
        if en:
            return "", en, "wordroot"
    # ④ 后缀表兜底（拉丁后缀在 -alis/-tio 形态之外）
    return "", "", ""

# ---------- 产品过滤 ----------
# Wiktionary 的 {{af}} 模板会给功能词也硬凑拆解（into = in + to、its = it + s），
# 这类对学习者毫无价值甚至误导，必须挡在产品数据之外。
FUNC_POS = {"prep.", "prep", "pron.", "pron", "conj.", "conj", "art.", "art",
            "det.", "det", "aux.", "aux", "int.", "int", "abbr.", "num."}

# 拉丁屈折词尾：-tus 完成分词、-ia 复数中性、-io 名词化、-atus 等。
# 它们在拉丁语里是语法成分，不是英语构词单位。
LAT_INFL = {"tus", "tum", "tis", "ntis", "ans", "ens", "ius", "ia", "ii",
            "ae", "onis", "atus", "itus", "io", "eo", "us", "um"}

def clean_lemma(s):
    """Wiktionary 的模板参数里混着锚点和引用残渣：`set#Verb`、`work(s)`、
    `tray#Etymology_4`，还有整段 OED 引用。这些不能当词元写法用。
    返回 (干净写法, 是否合法)"""
    s = (s or "").strip()
    s = s.split("#")[0]                 # set#Verb → set
    s = re.sub(r"\([^)]*\)", "", s)     # work(s) → work
    s = s.strip().strip("'\"‘’“”").strip("-* ")
    ok = bool(re.fullmatch(r"[A-Za-z\u00C0-\u024F\-]{1,20}", s))
    return s, ok


def is_product_worthy(word, parts, pos):
    """返回 (是否保留, 丢弃原因)"""
    p = (pos or "").strip()
    if p in FUNC_POS:
        return False, "功能词"
    if len(word) <= 3:
        return False, "过短"
    # 成分含单字母（a-/e- 前缀除外）通常是硬凑
    for x in parts:
        b = norm(x["form"])
        if len(b) <= 1 and x["role"] not in ("prefix",):
            return False, "单字母成分"
    # 拉丁屈折词尾（-tus 过去分词、-ia 复数、-io 名词化）不是英语构词成分，
    # 出现在拆解里只会让学习者困惑（case = cadō + -tus），直接挡掉
    for x in parts:
        if x["role"] != "root" and norm(x["form"]) in LAT_INFL:
            return False, "拉丁屈折词尾"
    return True, ""

# ---------- 主流程 ----------
def main():
    # 支持多份评分结果合并（IN_CSV=a.csv,b.csv），按词去重保留等级最高的
    rows, seen_w = [], set()
    for fn in os.environ.get("IN_CSV", "stage0_graded_2k.csv").split(","):
        fn = fn.strip()
        if not fn:
            continue
        for r in csv.DictReader(open(os.path.join(S0, fn), encoding="utf-8-sig")):
            if r["word"] in seen_w:
                continue
            seen_w.add(r["word"])
            rows.append(r)

    # 统一排名：各档评分结果里的 rank 来自不同的旧候选表，
    # 换成 candidates_v4 的融合排名（COCA ∪ wordfreq），否则频段划分会错乱。
    rmap_fn = os.environ.get("RANK_MAP", "")
    ZMAP = {}
    if rmap_fn:
        path = rmap_fn if os.path.isabs(rmap_fn) else os.path.join(LAB, "out", rmap_fn)
        rows_map = list(csv.DictReader(open(path, encoding="utf-8-sig")))
        rmap = {x["word"]: int(x["rank"]) for x in rows_map}
        ZMAP = {x["word"]: float(x.get("zipf") or 0) for x in rows_map}
        hit = 0
        for r in rows:
            if r["word"] in rmap:
                r["rank"] = str(rmap[r["word"]])
                hit += 1
        print(f"统一排名：{hit}/{len(rows)} 词按 {os.path.basename(path)} 重排"
              f"（其中 {sum(1 for r in rows if ZMAP.get(r['word']))} 词带 zipf 频次）")

    ok = [r for r in rows if r["grade"] in ("A", "B")]

    words, dropped = [], Counter()
    for r in ok:
        parts = parse_parts(r["parts"])
        if not parts or len(parts) < 2:
            dropped["段数不足"] += 1
            continue
        parts = fix_role(parts)
        pos = (EC.get(r["word"], {}).get("pos") or "").strip()
        keep, why = is_product_worthy(r["word"], parts, pos)
        if not keep:
            dropped[why] += 1
            continue
        res = al.align(parts, r["word"])
        if not res:
            dropped["对齐失败"] += 1
            continue
        spans, notes = res
        segs = []
        bad_form = ""
        for p, (s, e, txt) in zip(parts, spans):
            lemma, okf = clean_lemma(p["form"])
            if not okf:
                bad_form = p["form"][:20]
                break
            zh, en, src = explain(lemma, txt, p["role"])
            if p["role"] == "root":
                b = norm(lemma)
                # 英语词根（come / fire / care）保留原形当键。否则 root_lookup 会把
                # come 剥成 com，让 become/income/comment 混成一族
                key = b if (b in EC and not looks_latin(lemma, txt)) else (root_lookup(lemma) or b)
            else:
                key = norm(lemma)
            segs.append({
                "s": txt, "l": lemma, "r": p["role"], "k": key or norm(lemma),
                "zh": zh, "en": en, "src": src,
                "i": [s, e],
            })
        if bad_form:
            dropped["词元写法异常"] += 1
            continue
        # 校验：区间必须连续覆盖整个词
        if segs[0]["i"][0] != 0 or segs[-1]["i"][1] != len(r["word"]):
            dropped["区间不连续"] += 1
            continue
        words.append({
            "w": r["word"], "rank": int(r["rank"] or 0),
            "pos": pos,
            "zh": re.sub(r"^\s*(?:[a-z]+\.\s*)+", "", (r["zh"] or "").split("\\")[0])[:40],
            "g": r["grade"], "parts": segs,
            "tip": "；".join(notes) if notes else "",
            # q=1 表示每个成分都有释义，可以当范例；缺释义的等 AI 补解读
            "q": 1 if all(s["zh"] or s["en"] for s in segs) else 0,
            # z = wordfreq 的 zipf 值 = log10(每十亿词出现次数)。
            # 这是全库唯一能换算成「真实使用频次」的字段，rank 只是名次。
            # 前端按 10^(z-6) 得到「每百万词约 N 次」。0 表示 wordfreq 未收录。
            "z": ZMAP.get(r["word"], 0),
        })

    # 词根键：优先用词根段的 norm 形式
    for w in words:
        roots = [p["k"] for p in w["parts"] if p["r"] == "root" and p["k"]]
        w["rk"] = roots[0] if roots else norm(w["parts"][0]["l"])

    # 归并一级：reporter 的键是 report，而 report 自己的键是 port，
    # 沿链走到底才能让 reporter / report / port 落进同一族
    rk_of = {w["w"]: w["rk"] for w in words}
    def resolve_key(k, depth=0):
        seen_k = set()
        while k in rk_of and rk_of[k] != k and k not in seen_k and depth < 6:
            seen_k.add(k)
            k = rk_of[k]
            depth += 1
        return k
    for w in words:
        w["rk"] = resolve_key(w["rk"])

    # ---- 按词频截断到固定词数 ----
    # MAX_WORDS=12000 时只保留词频最高的 12000 个可拆词（严格按词频，不挑释义）
    LIMIT = int(os.environ.get("MAX_WORDS", "0") or 0)
    if LIMIT and len(words) > LIMIT:
        words.sort(key=lambda x: x["rank"] or 999999)
        words = words[:LIMIT]
        print(f"按词频截断到前 {LIMIT} 词")

    fam = defaultdict(list)
    for w in words:
        fam[w["rk"]].append(w["w"])

    # 统计释义覆盖（要在成分被换成字典引用之前算）
    src = Counter(p["src"] for w in words for p in w["parts"])
    nozh = [p for w in words for p in w["parts"] if not p["zh"]]

    # ---- 词元字典去重 ----
    # 同一个词元的释义（-tion 的"…的动作或结果"之类）在几千个词里重复出现，
    # 抽成一份字典后每个成分只留 {m: 引用, s: 词面, i: 区间}，体积能砍一半以上。
    MOR = {}
    for w in words:
        refs = []
        for p in w["parts"]:
            mk = p["r"] + "|" + (p["k"] or norm(p["l"]))
            if mk not in MOR:
                MOR[mk] = {"l": p["l"], "r": p["r"], "k": p["k"],
                           "zh": p["zh"], "en": p["en"], "src": p["src"]}
            refs.append({"m": mk, "s": p["s"], "i": p["i"]})
        w["parts"] = refs
        # 同族词交给前端按 rk 分组算，避免每个词都存一份名字列表
        w.pop("fam", None)

    # 统计释义覆盖
    print(f"可用词 {len(words)}  丢弃 {dict(dropped)}")
    print(f"词元实例 {sum(src.values())}  唯一词元 {len(MOR)}  来源：{dict(src)}")
    print(f"无中文释义 {len(nozh)} ({len(nozh)/sum(src.values())*100:.1f}%)")

    # ---- 分包：基本包（词频前 12000）随页面加载，资源包按需下载 ----
    # 分界与 UI 的「进阶 / 扩展」频段边界对齐，避免一个频段跨两个包
    words.sort(key=lambda x: x["rank"] or 999999)
    SPLIT = int(os.environ.get("SPLIT", "12000") or 0)
    base = [w for w in words if w["rank"] < SPLIT]
    extra = [w for w in words if w["rank"] >= SPLIT]

    def pack(ws, n_total=None):
        """只带本包用到的词元，避免资源包里重复打包基本包的字典"""
        used = {}
        for w in ws:
            for p in w["parts"]:
                mk = p["m"]
                if mk not in used and mk in MOR:
                    used[mk] = MOR[mk]
        meta = {"n": len(ws), "src": dict(src)}
        if n_total is not None:
            meta["extra"] = n_total
        return {"meta": meta, "morphemes": used, "words": ws}

    out = pack(base, len(extra))
    body = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    p = os.path.join(HERE, "data.json")
    try:
        open(p, "w", encoding="utf-8").write(body)
    except PermissionError:
        # 预览面板/编辑器可能正占用 data.json，它只是副产物，写不了就换个名字
        p = os.path.join(HERE, "data_dump.json")
        open(p, "w", encoding="utf-8").write(body)
    pj = os.path.join(HERE, "data.js")
    open(pj, "w", encoding="utf-8").write("window.DATA=" + body + ";")

    pj2 = os.path.join(HERE, "extra.js")
    if extra:
        ebody = json.dumps(pack(extra), ensure_ascii=False, separators=(",", ":"))
        open(pj2, "w", encoding="utf-8").write("window.DATA_EXTRA=" + ebody + ";")
    print(f"\n基本包 data.js  {os.path.getsize(pj)/1024:.0f} KB  {len(base)} 词")
    if extra:
        print(f"资源包 extra.js {os.path.getsize(pj2)/1024:.0f} KB  {len(extra)} 词")

if __name__ == "__main__":
    main()
