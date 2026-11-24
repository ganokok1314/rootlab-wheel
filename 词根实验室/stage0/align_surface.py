#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 词面区间对齐
问题：Wiktionary 给的成分是「构词学形式」（拉丁 sistō、ad-），英语词面是「实际拼写」（exist、assist）。
      两者之间存在三类差异：
        ① 词尾脱落   sistō → sist ；mittō → mitt ；ferō → fer
        ② 前缀同化   ad- → as-（assist）；in- → im-/il-/ir-；con- → com-/col-/cor-
        ③ 拼写合并   ex- + sist → exist（xs → x，s 脱落）
目标：输出每个成分在词面中的 [start, end) 区间，供 App 逐段高亮。
"""
import re, os, json, unicodedata

# ---- 消融开关（Ablation）：DISABLE=variants,seed,suffix,greek,ortho ----
# 用于量化每项修复的单独贡献，正常运行时全开
_OFF = set(x.strip() for x in os.environ.get("DISABLE", "").split(",") if x.strip())

# ---- 变体表（由 learn_variants.py 从同词族差分自动学出）----
# 拉丁构词学形式 → 英语词面实际形态，例如 capio→ceive、iacio→ject、sisto→sist
_VAR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "root_variants.json")
try:
    _VD = json.load(open(_VAR_PATH, encoding="utf-8")).get("variants", {})
    VARIANTS = {k: v["main"] for k, v in _VD.items()}
    VAR_CONF = {k: v.get("conf", 0.0) for k, v in _VD.items()}
    # 一个拉丁词根常有多个英语派生分支（regō → regi- / rect-），
    # 只取众数会丢分支，所以保留全部候选按票数排序。
    # 同时过滤 informative=False 的条目（拉丁形式与英语形态相同，映射无信息量）。
    VAR_CANDS = {k: [f for f, _c in sorted(v.get("votes", {}).items(), key=lambda x: -x[1])]
                 for k, v in _VD.items() if v.get("informative", True)}
except Exception:
    VARIANTS, VAR_CONF, VAR_CANDS = {}, {}, {}

# 拉丁动词完成分词词干表（不规则变化，规则推不出来，用封闭集合覆盖）
try:
    from latin_stems import SEED_VARIANTS
except Exception:
    SEED_VARIANTS = {}

# 拉丁/希腊语动词、名词词尾（剥离后得到词干）
LATIN_TAILS = ["issim", "iss", "at", "it", "ut", "et", "ar", "er", "ir", "or", "ur",
               "ō", "o", "a", "e", "i", "um", "us", "is", "em", "am"]

# 拉丁后缀 → 英语后缀的规则映射（key 已去长音符、去连字符）
# 这是拉丁语到罗曼语的常规音变，不是数据拟合，可靠度高
LAT_SUF = {
    "atio": ["ation"], "ition": ["ition"], "tio": ["tion", "sion", "ion"],
    "sio": ["sion", "tion"], "io": ["ion", "y"],
    "tas": ["ty", "tude"], "tut": ["tude"], "tudo": ["tude"],
    "arius": ["ary", "arian", "arious", "er"], "aria": ["ary", "ery"],
    "arium": ["ary", "arium"], "ari": ["ar"],
    "uus": ["uous", "us"], "osus": ["ous"], "ivus": ["ive"], "idus": ["id"],
    "ilis": ["ile", "able", "ible"], "alis": ["al"], "aris": ["ar"],
    "icus": ["ic"], "ica": ["ic", "ics"], "icum": ["ic"],
    "inus": ["ine", "ina", "in"], "anus": ["an", "ane"],
    "ia": ["y", "ia", "e"], "ium": ["y", "ium"],
    "or": ["or", "our", "er"], "ura": ["ure"], "tura": ["ture"], "sura": ["sure"],
    "culus": ["cle", "cule"], "ula": ["ule", "le"], "ulus": ["ule", "le"],
    "mentum": ["ment"], "men": ["men", "me"],
    "entia": ["ence"], "antia": ["ance"], "encia": ["ence"], "ancia": ["ance"],
    "ismus": ["ism"], "ista": ["ist"], "izare": ["ize"], "ificare": ["ify"],
    "es": ["es", "e"], "us": ["us", "e", ""], "um": ["um", ""],
    "a": ["a", ""], "e": ["e", ""], "is": ["is", ""],
}

def suffix_variants(form):
    """把拉丁后缀映射为英语后缀（-tiō → -tion、-tās → -ty）。"""
    f = norm(form)
    out = []
    for k in sorted(LAT_SUF, key=len, reverse=True):
        if f.endswith(k) and len(f) >= len(k):
            stem = f[: -len(k)]
            for v in LAT_SUF[k]:
                out.append(stem + v)
    return out

# 拉丁动词常以「前缀+词根」整体出现在词源里（evolvo = e + volvo），
# 词干表按纯词根建，所以查表前要先把前缀剥掉再拼回去
LAT_PREF = sorted([
    "circum", "contra", "trans", "inter", "intro", "extra", "super", "sub",
    "prae", "pro", "per", "con", "com", "de", "dis", "ex", "in", "im", "ob",
    "ad", "ab", "re", "se", "ante", "post", "e", "a", "o",
], key=len, reverse=True)

def latin_stem_variants(form):
    """evolvo → evolut（e + volut）；expello → expuls（ex + puls）"""
    f = norm(form)
    out = []
    if f in SEED_VARIANTS:
        return out
    for p in LAT_PREF:
        if not f.startswith(p) or len(f) - len(p) < 3:
            continue
        base = f[len(p):]
        vs = SEED_VARIANTS.get(base)
        if not vs:
            continue
        for v in vs:
            out.append(p + v)      # 前缀保留（evolut）
            out.append(v)          # 前缀脱落（volut）
    return out

def strip_acc(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")

# 古希腊语 → 拉丁转写（英语借词的词面来自这套转写）
GREEK_MAP = {
    "α": "a", "β": "b", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "e",
    "θ": "th", "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x",
    "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "u",
    "φ": "ph", "χ": "ch", "ψ": "ps", "ω": "o",
    "ϝ": "w", "ϙ": "q",
}

def has_greek(s):
    return any("\u0370" <= c <= "\u03ff" or "\u1f00" <= c <= "\u1fff" for c in s)

def greek_translit(s, upsilon="u"):
    """希腊字母转写成拉丁串。upsilon 可切 u/y——英语借词两种都有
    （συμ- → sym-，μουσική → music），所以调用方要两种都试。"""
    s = strip_acc(s)
    out = []
    for c in s:
        if c in GREEK_MAP:
            out.append("y" if (c == "υ" and upsilon == "y") else GREEK_MAP[c])
        elif c.isascii():
            out.append(c.lower())
    return "".join(out)

def norm(form):
    """构词学形式 → 裸小写拉丁串（希腊字母转写）"""
    s = strip_acc(form).lower()
    s = re.sub(r"[^a-z]", "", s)
    return s

GREEK_TAILS = ["os", "es", "on", "is", "ou", "oi", "ai", "e", "a", "s", "n"]

def stem_candidates(form):
    """返回该成分可能的词面形式，按可信度降序：
       ① 变体表学到的词面形态（capiō → ceive）
       ② 希腊语转写（μόνος → mon）
       ③ 原形
       ④ 正字法变体（y→i、e 脱落）与剥词尾
    """
    # ---- 希腊语成分：先转写再处理 ----
    if has_greek(form) and "greek" not in _OFF:
        out = []
        for u in ("u", "y"):                     # υ 的两种转写都要试
            t = greek_translit(form, u)
            if not t:
                continue
            out.append(t)
            for tail in GREEK_TAILS:
                if t.endswith(tail) and len(t) - len(tail) >= 2:
                    out.append(t[: -len(tail)])
        base = list(out)
        for x in base:
            out.append(x + "e")
        return list(dict.fromkeys(out))

    f = norm(form)
    out = []
    # ① 拉丁完成分词词干表优先——它是封闭集合的形态学知识，比数据拟合可信
    if "seed" not in _OFF:
        for v in SEED_VARIANTS.get(f, []):
            if v and v != f:
                out.append(v)
        for v in latin_stem_variants(f):
            if v and v != f:
                out.append(v)
    # ② 数据学到的变体（capiō → ceive），补种子表没覆盖的长尾
    if "variants" not in _OFF:
        for v in VAR_CANDS.get(f, []):
            if v and v != f:
                out.append(v)
    out.append(f)
    # ④ 正字法：day + -ly → daily（y→i）；acquire + -ition → acquisit（e 脱落）
    if "ortho" not in _OFF:
        if f.endswith("y") and len(f) > 2:
            out.append(f[:-1] + "i")
        if f.endswith("e") and len(f) > 3:
            out.append(f[:-1])
    # 剥一层拉丁词尾
    for t in LATIN_TAILS:
        if len(f) - len(t) >= 2 and f.endswith(t):
            out.append(f[: -len(t)])
    # 英语常给拉丁词干补一个 e（spīrō → spir → spire）
    base = list(out)
    for x in base:
        out.append(x + "e")
    return list(dict.fromkeys(out))

# 同化前缀映射：构词学形式 → 可能出现在词面的形式
ASSIM = {
    "ad": ["ad", "ac", "af", "ag", "al", "ap", "ar", "as", "at", "a"],
    "con": ["con", "com", "col", "cor", "co"],
    "in": ["in", "im", "il", "ir", "en", "em"],
    "sub": ["sub", "suc", "suf", "sug", "sum", "sup", "sur", "sus"],
    "ob": ["ob", "oc", "of", "op", "os"],
    "ex": ["ex", "e", "ef", "ec"],
    "dis": ["dis", "dif", "di"],
    "syn": ["syn", "sym", "syl", "sy"],
    "en": ["en", "em"],
    "com": ["com", "con", "col", "cor"],
}

def prefix_variants(form):
    f = norm(form)
    return ASSIM.get(f, [f])

def align(parts, word, verbose=False):
    """
    parts: [{"form": "...", "role": "prefix|root|suffix"}]
    word : 目标词面
    返回 [(start, end, matched_text, note)] 或 None
    """
    w = norm(word)
    n = len(parts)
    if n == 0:
        return None

    # 每个成分生成候选形式（按长度降序，优先长匹配）
    cands = []
    for i, p in enumerate(parts):
        role = p.get("role") or ("prefix" if i == 0 and n > 1 else
                                 "suffix" if i == n - 1 and n > 1 else "root")
        forms = stem_candidates(p["form"])
        if role == "prefix":
            forms = [v for f in forms for v in prefix_variants(f)]
        elif role == "suffix" and "suffix" not in _OFF:
            # 拉丁后缀先做常规音变映射（-tiō → -tion），再叠加剥尾候选
            forms = suffix_variants(p["form"]) + forms
        cands.append(list(dict.fromkeys(forms)))

    best = None

    def dfs(idx, pos, spans, notes):
        nonlocal best
        # 候选已按可信度排序（变体 → 原形 → 剥尾），第一个完整覆盖即为最优解
        if best is not None:
            return
        if idx == n:
            if pos == len(w):
                # 区间必须首尾相接：前一段的 end 等于后一段的 start。
                # 有重叠就会让前端把同一个字母渲染两次，有缺口则会丢字母。
                if all(spans[i][1] == spans[i + 1][0] for i in range(len(spans) - 1)):
                    best = (0, spans, notes)
            return
        last = (idx == n - 1)
        for f in cands[idx]:
            if not f:
                continue
            if last:
                # 最后一个成分必须吃到结尾
                end = len(w)
                seg = w[pos:end]
                if seg == f:
                    dfs(idx + 1, end, spans + [(pos, end, seg)], notes)
                elif pos > 0 and seg == f[1:] and w[pos - 1] == f[0]:
                    # 末字母与前一成分共用（later = late + er 里的 e）。
                    # 区间必须回退 1 格才包住共用的字母，但那样会和前一段重叠，
                    # 前端按区间切词面就会把同一个字母显示两遍（late|er → "lateer"）。
                    # 所以一旦会重叠就不接受这个解，让上层换一个更短的候选
                    # （later 改用 lat + er），保证区间首尾相接。
                    if not spans or spans[-1][1] <= pos - 1:
                        dfs(idx + 1, end, spans + [(pos - 1, end, f[0] + seg)],
                            notes + [f"{f} 首字母与前一成分末字母合并"])
                elif pos > 0 and seg == f[1:] and w[pos - 1] != f[0]:
                    dfs(idx + 1, end, spans + [(pos, end, seg)],
                        notes + [f"{f} 的首字母 {f[0]} 在词面脱落（{w[pos-1]}{f[0]} → {w[pos-1]}）"])
                elif seg and f.startswith(seg):
                    dfs(idx + 1, end, spans + [(pos, end, seg)],
                        notes + [f"{f} 词尾脱落为 {seg}"])
            else:
                # 非末尾成分：精确匹配
                end = pos + len(f)
                if end <= len(w) and w[pos:end] == f:
                    dfs(idx + 1, end, spans + [(pos, end, f)], notes)
                # 允许跳过 1 个字母（合并）
                elif end + 1 <= len(w) and w[pos + 1:end + 1] == f:
                    dfs(idx + 1, end + 1, spans + [(pos, end + 1, w[pos:end + 1])],
                        notes + [f"{f} 前有 1 字母合并"])
                # 允许成分自身被词面截短 1 个字母（前缀脱落）
                elif len(f) > 2 and pos + len(f) - 1 <= len(w) and w[pos:pos + len(f) - 1] == f[:-1]:
                    dfs(idx + 1, pos + len(f) - 1, spans + [(pos, pos + len(f) - 1, f[:-1])],
                        notes + [f"{f} 词尾 {f[-1]} 脱落"])

    dfs(0, 0, [], [])
    if best is None:
        return None
    return best[1], best[2]

def surface_parts(parts, word):
    """产品用：返回带区间的成分列表"""
    r = align(parts, word)
    if not r:
        return None
    spans, notes = r
    out = []
    for p, (s, e, txt) in zip(parts, spans):
        out.append({"lemma": p["form"], "surface": txt, "start": s, "end": e})
    return {"word": word, "parts": out, "notes": notes}

if __name__ == "__main__":
    TESTS = [
        (["ex-", "sistō"], "exist"),
        (["con-", "sistō"], "consist"),
        (["in-", "sistō"], "insist"),
        (["re-", "sistō"], "resist"),
        (["per-", "sistō"], "persist"),
        (["sub-", "sistō"], "subsist"),
        (["ad-", "sistō"], "assist"),
        (["sub-", "mittō"], "submit"),
        (["ad-", "mittō"], "admit"),
        (["trāns-", "ferō"], "transfer"),
        (["con-", "ferō"], "confer"),
        (["in-", "spīrō"], "inspire"),
        (["ex-", "spīrō"], "expire"),
        (["con-", "spīrō"], "conspire"),
        (["sub-", "portō"], "support"),
        (["trans-", "portō"], "transport"),
        (["con-", "regō"], "correct"),
        (["dis-", "tendō"], "distend"),
    ]
    for forms, w in TESTS:
        parts = [{"form": f, "role": "prefix" if i == 0 and len(forms) > 1 else "root"}
                 for i, f in enumerate(forms)]
        r = surface_parts(parts, w)
        if r:
            seg = " | ".join(f"{x['surface']}[{x['start']},{x['end']})" for x in r["parts"])
            note = "；".join(r["notes"]) if r["notes"] else ""
            print(f"{w:12s} {' + '.join(forms):22s} -> {seg:40s} {note}")
        else:
            print(f"{w:12s} {' + '.join(forms):22s} -> 对齐失败")
