#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
用「单一含义最小词元」拆解词库里的每一个词，过程写入表。

算法：字符位置上的 DP（区间切分）。约束与打分来自 变体规则与最小词元筛选.md。

  硬约束
    C1 全覆盖        分段首尾相接铺满整个词
    C2 槽位          prefix 只能从 0 开始；suffix 只能到 len(w) 结束
    C3 必须有根      整条拆解至少含一个 root / free_base / combining_form
    C4 最小段长      ≥2 字母（a-/e-/i- 前缀允许 1）
    C5 变体闸门      变体只在 (form,type) 对上时成立
    C6 有构词力      ≥2 段时，至少要含一个词缀，或全部是自由词基（复合词）

  目标（按优先级）
    O1 段数尽量少    national 取 nation + -al，不取 nat + -ion + -al
    O2 质量尽量高    canonical > 变体 > 正字法改写
    O3 能拆就拆      只要存在 ≥2 段解，就不退回整词

  正字法（E 类变体）
    e 脱落   come + -ing   → com|ing
    y→i      happy + -ness → happi|ness
    辅音双写  commit + -ed → committ|ed

输出：word_split（一词一行）+ split_part（一段一行）
"""
import os, re, sys, json, csv, sqlite3, collections, argparse, datetime

_ap = argparse.ArgumentParser()
_ap.add_argument("--table", default="min_morpheme_v03",
                 help="用哪张词元库表切分（默认 v0.3 清理版）")
_ap.add_argument("--out-suffix", default="", help="结果表后缀，便于多版本对比")
_ARGS, _ = _ap.parse_known_args()
INV = _ARGS.table

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "lexicon.db")
SPLIT_DB = os.path.join(HERE, "out", "split.db")

lex = sqlite3.connect(DB)
out = sqlite3.connect(SPLIT_DB)

POS, WRANK = {}, {}
for _r in csv.DictReader(open(os.path.join(HERE, "input", "candidates_50k.csv"),
                              encoding="utf-8-sig")):
    POS[_r["word"]] = (_r["pos"] or "").strip()
    try:
        WRANK[_r["word"]] = int(_r["rank"])
    except (TypeError, ValueError):
        pass
# 注意：不要把 "" 放进来——词表里查不到词性的词会被误判成功能词而永不拆解
FUNC_POS = {"prep.", "pron.", "conj.", "art.", "det.", "aux.", "int.", "num."}

# ---------------------------------------------------------------- 词性数据（C9 用）
POSMAP = {"n.": "n.", "adj.": "adj.", "a.": "adj.", "adv.": "adv.",
          "vt.": "v.", "vi.": "v.", "v.": "v.", "vt./vi.": "v.", "vt.vi.": "v."}
# 词性常量带点，和词库里的标注保持一致——写成 {"adj"} 会导致集合交集恒为空
N, ADJ, ADV, V = {"n."}, {"adj."}, {"adv."}, {"v."}
# 短词基友好的派生后缀：sadly / useful / buyer / fixable / boyish / icy
SHORT_OK = {"ly", "ful", "less", "ness", "er", "able", "ible", "ish", "y", "est"}
WPOSSET = collections.defaultdict(set)
for _l, _p in lex.execute("""select w.lemma, d.pos from definitions d
                               join words w on w.id=d.word_id"""):
    _k = POSMAP.get((_p or "").strip())
    if _k:
        WPOSSET[_l].add(_k)

# 词库全词表：C12 判「两个自由词拼起来本身是不是一个词」（super + highway）
WORDSET = {r[0] for r in lex.execute("select lemma from words")}

_POS_KW = (("动名词", "n."), ("名词", "n."), ("形容词", "adj."), ("分词", "adj."),
           ("副词", "adv."), ("动词", "v."), ("数词", "num."))


def gloss_pos(g):
    """从后缀释义里读它产出什么词性（-al 若写「形容词/名词后缀」则两类都算）"""
    return {p for kw, p in _POS_KW if kw in (g or "")}


# 屈折登记表：hated → hate、later → late。用于校验屈折切分指向的词基是否正确
FORM_LEMMA = collections.defaultdict(set)
for _f, _l in lex.execute("""select f.form, w.lemma from word_forms f
                               join words w on w.id=f.word_id"""):
    FORM_LEMMA[_f].add(_l)

# ---------------------------------------------------------------- 释义字集（C10 用）
# C10 判「派生词要不要拆到底」时，光看结构会把 leg + -al 认成 legal、fin + -al 认成 final。
# 用中文释义的汉字重叠做最小语义校验：thoughtful(深思的) ∩ thought(思想) = {思} → 是派生
#                                          legal(法律的)  ∩ leg(腿)      = ∅    → 是同形巧合
STOP_CH = set("的了是在有和与及或等这那之其所以为个上下之地得性者化于对从到把被将就都也很更最")
WORD_GL = {}
for _l, _d in lex.execute("""select w.lemma, group_concat(d.definition,' ')
                               from definitions d join words w on w.id=d.word_id
                              where d.lang='zh-Hans' group by w.lemma"""):
    WORD_GL[_l] = {c for c in (_d or "") if "\u4e00" <= c <= "\u9fff"} - STOP_CH


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


# ---------------------------------------------------------------- 索引
MIN = {}
for r in out.execute("""select id, form, mtype, slot, gloss_zh, n_word, variants,
                               auto_match, match_scope, verified_words, derived, rank
                        from %s""" % INV):
    mid, form, mtype, slot, gloss, nw, variants, am, scope, words, drv, rk = r
    MIN[mid] = dict(id=mid, form=form, mtype=mtype, slot=slot,
                    gloss=gloss or "", n_word=nw or 0, variants=variants or "",
                    auto=am, scope=scope or "any",
                    words=set((words or "").split()), derived=drv, rank=rk)

IDX = collections.defaultdict(list)      # surface -> [(morpheme, is_variant, orth)]
for m in MIN.values():
    if m["derived"]:                     # 派生词不当词基（income = in- + come）
        continue
    if not m["auto"]:                    # 裁决停用：库存可查，但不参与自动切分
        continue
    IDX[m["form"]].append((m, 0, ""))
    for v in (m["variants"] or "").split("|"):
        v = norm(v)
        if v and v != m["form"]:
            IDX[v].append((m, 1, ""))
    f = m["form"]
    if len(f) >= 3 and f.endswith("e"):          # e 脱落
        IDX[f[:-1]].append((m, 0, "E_DROP"))
    if len(f) >= 3 and f.endswith("y"):          # y → i
        IDX[f[:-1] + "i"].append((m, 0, "Y_TO_I"))
    if len(f) >= 3 and f[-1] not in "aeiou":     # 辅音双写
        IDX[f + f[-1]].append((m, 0, "GEMINATE"))

FUNC = set("""a am an and are as at be been being but by can could did do does doing for
from had has have having he her here hers him his how i if in into is it its just me
might more most must my no nor not now of on once only or other our out over own same
she should so some such than that the their them then there these they this those
through to too under up us very was we were what when where which while who whom why
will with would you your""".split())

RUL = json.load(open(os.path.join(HERE, "affix_rulings.json"), encoding="utf-8"))
NO_SPLIT = {x["word"] for x in RUL.get("no_split", [])}
# 质检 blocklist 明确禁止的分析：offer 不是 of-+fer-，business 不是 busi+-ness
NO_SPLIT |= {"offer", "business"}

SUF_FORMS = {m["form"] for m in MIN.values() if m["mtype"] in ("suffix", "inflection")}
ROOTY = ("root", "free_base", "free_morpheme", "compound_member", "combining_form")
FREEW = ("free_base", "free_morpheme", "compound_member", "combining_form")
AFFIXY = ("prefix", "suffix", "inflection")

VOWEL_START = set("aeiou")
EDROP_SUF = {"ing", "ed", "er", "est", "able", "ible", "ion", "ation", "ition",
             "ous", "ive", "al", "ance", "ence", "ity", "ize", "ise", "y", "ure",
             "age", "ory", "ary", "ant", "ent", "or", "ish", "ism", "ist", "ment"}


def quality(m, is_var, orth, at_start, verified=False):
    """自由词基给低基线：它们最容易在任意位置「碰巧」匹配上（commit+ted）"""
    q = 0.75 if m["mtype"] in FREEW else 1.0
    if is_var:
        q -= 0.15
    if orth:
        q = 0.7
    q += min(m["n_word"], 50) / 100.0
    if at_start and m["mtype"] == "prefix":
        q += 0.3
    if verified:                    # 人工核验过的词例（for- / se- / -th / -ry …）优先
        q += 0.6
    return q


def split(word):
    w = norm(word)
    n = len(w)
    if n < 3:
        return None, "过短"

    def pos_gate(m, prev_m, start=0):
        """C9 词性闸门——在转移边上判，非法的边根本不进 DP

        屈折后缀（-ed/-ing/-s）要求词基与整词同词性：
            seed = see + -ed ✗（see 是动词，seed 是名词）
            building = build + -ing ✓（动名词：动词 → 名词，单列放行）
        比较级 -er/-est 只能接自由形容词/副词：
            later ≠ -lat- + -er（-lat- 是词根，不是 late；late + -er ✓）
        派生后缀要求整词词性与后缀产出一致：
            consider = con- + -sid- + -er ✗（-er 造名词，consider 是动词）
        另外用 word_forms 的屈折登记校验词基：hated 登记为 hate 的屈折，
        就不许拆成 hat + -ed。
        """
        if m["mtype"] not in ("suffix", "inflection"):
            return True
        wpos = WPOSSET.get(w) or set()
        if os.environ.get("SPLIT_DEBUG") == w:
            print("  GATE %s: -%s prev=%s bpos=%s wpos=%s" % (
                w, m["form"], prev_m["form"] if prev_m else None,
                sorted(WPOSSET.get(prev_m["form"], set())) if prev_m else [], sorted(wpos)))
        if not wpos:
            return True
        base = prev_m if (prev_m and prev_m["mtype"] in ROOTY) else None
        bpos = WPOSSET.get(base["form"], set()) if base else set()
        f = m["form"]
        if f in ("ed", "ing", "s", "es"):
            lem = FORM_LEMMA.get(w)
            if lem and base and base["form"] not in lem:
                # 复合词复数：sunglasses 登记为 sunglass 的屈折，但拆成 sun + glass + -es 更细
                # base 是登记词基的尾部就放行；hated = hat + -ed（hat 不是 hate 的尾部）仍拒
                if not any(l.endswith(base["form"]) for l in lem):
                    return False
            if not bpos:
                return True
            if f == "s":
                return bool(bpos & wpos)          # 复数/三单不换词性
            if f == "ed":
                if (bpos & V) and (wpos & (V | ADJ)):
                    return True
                return bool((bpos & N) and (wpos & ADJ))   # talented = talent + -ed
            if f == "ing":
                return bool((bpos & V) and (wpos & (V | N | ADJ)))
            return True
        if f in ("er", "est") and bpos & (ADJ | ADV):
            if base["mtype"] not in FREEW:
                return False                     # 比较级只接自由形容词
            return bool(wpos & (ADJ | ADV))
        # 派生后缀不接 3 字母短词基：topic ≠ top + -ic、agent ≠ age + -ent
        # 但 -ly / -ful / -er 这类本来就爱接短词（sadly / useful / buyer）
        # 例外：词首之外的黏着词根——fer / dic / sid / nat / sect 本身就是 3 字母，
        #   proli + fer + -ation、pre + nat + -al、sub + sid + -ize 都靠前缀或
        #   长词根佐证，不是碰巧命中。
        # 词首的 3 字母黏着词根一律不放行：medal ≠ med + -al、coral ≠ cor + -al、
        #   stature ≠ sta + -ture、sanity ≠ san + -ity、monster ≠ mon + -ster
        if base and (base["mtype"] in ROOTY) and (len(base["form"]) < 4) and f not in SHORT_OK:
            if not (base["mtype"] == "root" and start > 0):
                return False
        req = gloss_pos(m["gloss"])
        return not req or bool(req & wpos)

    INFLECT = {"ing", "ed", "s", "es"}

    _fps = {}

    def starts_with_affix(rest):
        """rest 是否以某个后缀/屈折段开头——判「派生链中间层」用"""
        for L in range(2, min(len(rest), 14) + 1):
            for mm, _iv, _o in IDX.get(rest[:L], ()):
                if mm["mtype"] in ("suffix", "inflection"):
                    return True
        return False

    def edrop_ok(rest):
        """去 e 之后，rest 是否以某个允许去 e 的后缀开头

        原来要求后缀一直延伸到词尾，导致 naturally（natur + -al + -ly）拆不动。
        单字母后缀（-y）要求 rest 就是它本身，避免 startswith("y") 满天飞。
        """
        for s in EDROP_SUF:
            if s not in SUF_FORMS:
                continue
            if (rest == s) if len(s) == 1 else rest.startswith(s):
                return True
        return False

    def _is_infl_tail(rest):
        """rest 是否以屈折后缀开头——去 e 的词基要不要查语义，靠它分流

        -ing / -ed / -es / -s 没有别的用法，后面接 -ly / -ness 也还是屈折：
            strikingly = strike + -ing + -ly、tiredness = tire + -ed + -ness
        -er / -est 有歧义（比较级 vs 派生 -er），只认整段等于：
            later = late + -er ✓　proliferation 的 eration 是 -er + -ation ✗
        """
        if rest in ("er", "est", "ed", "ing", "es", "s"):
            return True
        return rest.startswith(("ing", "ed", "es"))

    _mc = {}

    def morph_chars(m):
        """词元释义里的实义汉字"""
        if m["id"] not in _mc:
            _mc[m["id"]] = {c for c in (m["gloss"] or "")
                            if "\u4e00" <= c <= "\u9fff"} - STOP_CH
        return _mc[m["id"]]

    _cs = {}

    def composite_suffix(form):
        """合成后缀本身还能拆：-ization = -ize + -ation

        只拆 7 字母以上的（-ization / -isation / -istically），
        基本后缀 -ation / -ally 不拆，否则 liberation 会碎成 -ate + -ion。
        """
        if len(form) < 7:
            return False
        if form not in _cs:
            _cs[form] = any(
                any(x[0]["mtype"] == "suffix" for x in IDX.get(form[:k], ()))
                and any(x[0]["mtype"] == "suffix" for x in IDX.get(form[k:], ()))
                for k in range(2, len(form) - 2))
        return _cs[form]

    def free_plus_suffix(form):
        """form 是否只是「词缀拼出来的派生词」——C10 用

        两种形态，任一成立即算派生词（不许再当词基）：
          ① 自由词 + 派生后缀：thoughtful = thought + -ful
             要求整词释义与该自由词释义有汉字重叠（thoughtful∩thought={思} ✓
             legal∩leg=∅ ✗，那是同形巧合）
          ② 后缀 + 后缀：fully = -ful + -ly
             用末段后缀要求的词性校验（fully 是 adv、-ly 要 adv ✓；
             ally 是 n.、-ly 要 adv ✗，不禁）
        这样 thoughtfully 会被继续拆到 thought + -ful + -ly，
        而 national（nat 是黏着词根）、legal（leg 只是同形）、ally 都保持原样。
        """
        if form in _fps:
            return _fps[form]
        ok = False
        wg = WORD_GL.get(form) or set()
        wpos = WPOSSET.get(form) or set()
        for k in range(2, len(form) - 1):
            suf = form[k:]
            if suf not in SUF_FORMS:
                continue
            sufm = [x[0] for x in IDX.get(suf, ()) if x[0]["mtype"] == "suffix"]
            if not sufm:
                continue
            head = [x[0] for x in IDX.get(form[:k], ())]
            # ① 自由词 + 后缀：要求「派生词比词基罕见」且「释义对得上」
            #    thoughtful(5000) > thought(710) 且 深思∩思想=思 → 是派生
            #    legal(1200) < leg(2000)                          → 不是派生（同形巧合）
            #    tradition(1243) < trade(1500)                    → 不是派生
            if wg:
                for hm in head:
                    if hm["mtype"] not in FREEW:
                        continue
                    if not (WRANK.get(form) or 99999) > (hm["rank"] or 99999):
                        continue
                    if wg & morph_chars(hm):
                        ok = True
                        break
            # ② 后缀 + 后缀（用末段后缀要求的词性校验）
            if not ok and wpos and any(hm["mtype"] == "suffix" for hm in head):
                if any(gloss_pos(sm["gloss"]) & wpos for sm in sufm):
                    ok = True
            if ok:
                break
        # ③ 复合词：sun + glass（sunglass 不当词基，sunglasses 要拆到 sun + glass + -es）
        if not ok and wg:
            for k in range(3, len(form) - 2):
                h1 = [x[0] for x in IDX.get(form[:k], ()) if x[0]["mtype"] in FREEW]
                h2 = [x[0] for x in IDX.get(form[k:], ()) if x[0]["mtype"] in FREEW]
                if not h1 or not h2:
                    continue
                if not (WRANK.get(form) or 99999) > min(
                        WRANK.get(form[:k]) or 99999, WRANK.get(form[k:]) or 99999):
                    continue
                if any(wg & morph_chars(h) for h in h1 + h2):
                    ok = True
                    break
        _fps[form] = ok
        return ok

    # best[i][hr][multi] = 至多 K 条候选 [(nseg, quality, path)]，按 (段数少, 质量高) 排序
    #   hr    : 已出现词根
    #   multi : 已出现 ≥2 段（用来保住「能拆就拆」的那条路径）
    # 之所以要留 K 条而不是 1 条：分数最高的那条未必合法。
    #   coming  → com- + -ing（前缀分高，但没有词根）压过 come + -ing
    #   later   → -lat- + -er（词根分高）压过 late + -er
    # 只留 1 条时，被 C3/C9 否决后就退化成 atomic，整词没有分析。
    K = 4
    best = [[[[] for _ in range(2)] for _ in range(2)] for _ in range(n + 1)]
    best[0][0][0] = [(0, 0.0, [])]

    def push(bucket, cand):
        for c in bucket:
            if c[2] == cand[2]:
                return
        bucket.append(cand)
        bucket.sort(key=lambda c: (c[0], -c[1]))
        del bucket[K:]

    wg = WORD_GL.get(w) or set()

    for i in range(n):
        for hr in (0, 1):
            for mu in (0, 1):
                if not best[i][hr][mu]:
                    continue
                for st in list(best[i][hr][mu]):
                    for j in range(i + 1, n + 1):
                        L = j - i
                        if L < 2:
                            ok1 = (i == 0 and w[i] in "aei")          # a-/e-/i- 前缀
                            ok2 = (j == n and L == 1)                 # 单字母后缀，下面按词元再判
                            if not (ok1 or ok2):
                                continue
                        for m, is_var, orth in IDX.get(w[i:j], ()):
                            # 槽位（前缀/组合形式/限定词尾的 root 一律按 slot 判）
                            if m["slot"] == "initial" and i != 0:
                                continue
                            if m["slot"] == "final" and j != n:
                                # 派生链中间层放行：-ful / -less / -al 后面还能接 -ly / -ness
                                # （thought + -ful + -ly、care + -less + -ness）
                                if not starts_with_affix(w[j:]):
                                    continue
                            # 限定词例（-th / -on / -ry / for- / se- / dif- …）
                            verified = (m["scope"] == "listed" and w in m["words"])
                            if m["scope"] == "listed" and not verified:
                                continue
                            if L < 2 and m["mtype"] == "suffix" and m["n_word"] < 10:
                                continue
                            if L < 2 and m["mtype"] not in ("suffix", "inflection") and not (i == 0 and w[i] in "aei"):
                                continue
                            if orth == "E_DROP":
                                # 只允许在「确实触发去 e」的后缀前：coming 行，comic 不行
                                if not edrop_ok(w[j:]):
                                    continue
                                # 去 e 会让词基变形（trad / natur），派生时要求语义对得上：
                                #   naturally = nature + -al + -ly ✓（自然）
                                #   traditionally ≠ trade + -ition + -ally ✗（贸易）
                                # 屈折（later = late + -er）不查——词基与整词本来就同义
                                # 后缀自身（-ize → iz）的释义是元语言，也不查
                                # -ing / -ed 是无歧义屈折，后面还能接 -ly / -ness
                                #   strikingly = strike + -ing + -ly、tiredness = tire + -ed + -ness
                                # -er / -est 有歧义（比较级 vs 派生 -er），只认整段：
                                #   proliferation 剩下的 eration 以 er 开头，那是 -er + -ation
                                if (m["mtype"] in ROOTY and wg
                                        and not _is_infl_tail(w[j:])
                                        and not (wg & morph_chars(m))):
                                    continue
                            # C9：词尾后缀的词性/屈折登记校验
                            if j == n and not pos_gate(
                                    m, st[2][-1][3] if st[2] else None,
                                    st[2][-1][0] if st[2] else 0):
                                continue
                            # C10：派生词不当词基——thoughtfully 要拆到 thought + -ful + -ly
                            if (m["mtype"] in FREEW and m["form"] != w
                                    and free_plus_suffix(m["form"])):
                                if os.environ.get("SPLIT_DEBUG") == w:
                                    print("  C10 禁 %s" % m["form"])
                                continue
                            # C10b：合成后缀拆开——liberalization ≠ liberal + -ization
                            if m["mtype"] == "suffix" and composite_suffix(m["form"]):
                                continue
                            # C11：中间层后缀（-ful / -less / -al / -ic …）接在短词基后时要求语义对得上
                            #   thought + -ful + -ly ✓（thoughtful∩thought=思）
                            #   e- + last + -ic + -ity ✗（elasticity∩last=∅）
                            # 长词基（institute / tradition）中文释义未必用同样的字，
                            # 硬套语义会误伤 institutionalize，所以只管 ≤5 字母的词基。
                            if (m["mtype"] == "suffix" and j != n and wg and st[2]
                                    and st[2][-1][3]["mtype"] in ROOTY
                                    and len(st[2][-1][3]["form"]) <= 5):
                                _pf = st[2][-1][3]["form"]
                                _pg = WORD_GL.get(_pf) or morph_chars(st[2][-1][3])
                                if not (wg & _pg):
                                    continue
                            nhr = 1 if (hr or m["mtype"] in ROOTY) else 0
                            nmu = 1 if (mu or st[0] >= 1) else 0
                            nq = st[1] + quality(m, is_var, orth, i == 0, verified)
                            push(best[j][nhr][nmu],
                                 (st[0] + 1, nq, st[2] + [(i, j, w[i:j], m, is_var, orth)]))

    def valid(path):
        """C3 必须有根 + C6 必须有构词力 + C7 短自由词不许碰巧命中

        C9 词性闸门不在这里——它在转移边上就判掉了（见 pos_gate），
        否则最优路径被否决后整词会退化成 atomic。
        """
        if not any(p[3]["mtype"] in ROOTY for p in path):
            return False
        # C7：4 字母以内、又不在常用词前 2500 的自由词，只有在下面三种情形才允许当词基：
        #   ① 后面跟屈折后缀        brewing = brew + -ing（brew 9680 也能接）
        #   ② 本身是常用词          come / give / take（rank ≤ 2500）
        #   ③ 整词比词基更罕见      rubber 4791 > rub 2875 ✓；butter 2402 < butt 4657 ✗
        # 前缀之后另加一条：词基必须常用，否则 proton → pro- + ton 会满天飞。
        # C8：带词缀的多词根解，每段词根都必须 ≥4 字母
        #     bookshelves = book + shelf + -es ✓　classification ≠ classify + cat + -ion
        roots = [p for p in path if p[3]["mtype"] in ROOTY]
        if len(roots) >= 2 and any(p[3]["mtype"] in AFFIXY for p in path):
            # 只有「带派生后缀」时才卡词根长度：classification ≠ classify + cat + -ion
            # 「复合词 + 屈折」不卡，否则 sun + glass + -es 会被误杀
            if any(p[3]["mtype"] == "suffix" for p in path):
                for k, p in enumerate(path):
                    if p[3]["mtype"] not in ROOTY or (p[1] - p[0]) >= 4:
                        continue
                    if p[3]["mtype"] in FREEW:
                        return False
                    # 短黏着词根要前一段也是黏着词根才认：
                    #   proli + fer + -ation ✓（fer 前面是词根 proli）
                    #   mast + urb + -ation ✗（mast 是自由词）
                    #   und- + aunt + -ed / pur- + port + -ed ✗（词首无佐证）
                    if k == 0 or path[k - 1][3]["mtype"] != "root":
                        return False
        for k, p in enumerate(path):
            m = p[3]
            if m["mtype"] not in FREEW or len(m["form"]) > 4:
                continue
            rb = m["rank"] or 99999
            if rb <= 2500:
                continue
            nxt = path[k + 1][3] if k + 1 < len(path) else None
            if nxt is not None and nxt["mtype"] in ("suffix", "inflection") and nxt["form"] in INFLECT:
                continue
            if p[0] > 0:
                return False
            # 语义上确实是派生就放行：final = fin(界限、结束) + -al，
            # finally 比 fin 常见，但「结」字重叠说明不是碰巧命中。
            if WORD_GL.get(w, set()) & morph_chars(m):
                continue
            if not (WRANK.get(w) or 99999) > rb:
                return False
        if len(path) < 2:
            return True
        # C12：前缀 + 两个不相干自由词的拼凑
        #   pro + life + ration（增殖 vs 生命只共享一个「生」）✗
        #   ar- + bit + ration、in- + dig + nation ✗
        # 只管「带前缀」这种形态：classroom / breakfast / masterpiece 这类真复合词
        # 中文释义本来就不共享汉字（教室 vs 班级/房间），一律查会全打死。
        # 单字重叠不算数——「生」「理」这种字在释义里到处都是。
        # 两个自由词拼起来本身就是词就放行：super + highway、over + seas
        if wg and path[0][3]["mtype"] == "prefix" and not any(
                p[3]["mtype"] in ("suffix", "inflection") for p in path):
            free_segs = [p for p in path if p[3]["mtype"] in FREEW]
            if len(free_segs) >= 2 and not any(
                    len(wg & morph_chars(p[3])) >= 2 for p in free_segs):
                if not any(free_segs[k][2] + free_segs[k + 1][2] in WORDSET
                           for k in range(len(free_segs) - 1)):
                    return False
        if any(p[3]["mtype"] in AFFIXY for p in path):
            return True
        # 纯自由词复合：要求每段 ≥4 字母，挡住 car+pet 这类假复合
        return all(p[3]["mtype"] in FREEW and (p[1] - p[0]) >= 4 for p in path)

    # 词汇化停拆表（unit / profit 这类，词面能拆但语义不是组合义）
    if os.environ.get("SPLIT_DEBUG") == w:
        for _h in (0, 1):
            for _mu in (0, 1):
                for _c in best[n][_h][_mu]:
                    print("  CAND %s hr=%d mu=%d %s q=%.2f valid=%s" % (
                        w, _h, _mu, "+".join(p[2] for p in _c[2]), _c[1], valid(_c[2])))
    if w in NO_SPLIT and best[n][1][0]:
        return best[n][1][0][0], "whole"

    # O3：先要 ≥2 段的解——按偏好顺序逐条试，第一条合法的就是答案
    for cand in best[n][1][1]:
        if valid(cand[2]):
            return cand, "rule"
    for cand in best[n][1][0]:
        if valid(cand[2]):
            return cand, "whole"

    if best[n][0][0] or best[n][0][1]:
        return None, "只有词缀拼合，缺词根"
    reach = max(i for i in range(n + 1)
                if any(best[i][h][m] for h in (0, 1) for m in (0, 1)))
    return None, f"断在 {reach}/{n}（{w[:reach] or '词首'} 之后无词元）"


# ---------------------------------------------------------------- 建表
out.executescript("""
DROP TABLE IF EXISTS split_part;
DROP TABLE IF EXISTS word_split;
CREATE TABLE word_split (
  id           INTEGER PRIMARY KEY,
  word_id      TEXT NOT NULL,
  lemma        TEXT NOT NULL,
  method       TEXT NOT NULL,
  n_parts      INTEGER NOT NULL DEFAULT 0,
  segmentation TEXT,
  confidence   REAL,
  status       TEXT NOT NULL,
  reason       TEXT,
  needs_review INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE split_part (
  id           INTEGER PRIMARY KEY,
  split_id     INTEGER NOT NULL REFERENCES word_split(id) ON DELETE CASCADE,
  part_index   INTEGER NOT NULL,
  surface      TEXT NOT NULL,
  morpheme_id  TEXT,
  role         TEXT,
  is_variant   INTEGER NOT NULL DEFAULT 0,
  orth_rule    TEXT,
  gloss_zh     TEXT,
  start_offset INTEGER,
  end_offset   INTEGER
);
CREATE INDEX ix_sp_split ON split_part(split_id);
CREATE INDEX ix_ws_word ON word_split(word_id);
CREATE INDEX ix_ws_status ON word_split(status);
""")


def render(parts):
    """词缀带连字符；词根加中线；变体按实际词面显示（efficient 显示 fic 而不是 fac）"""
    buf = []
    for _i, _j, seg, m, is_var, orth in parts:
        name = seg if (is_var and not orth) else m["form"]
        if m["mtype"] == "prefix":
            buf.append(name + "-")
        elif m["mtype"] in ("suffix", "inflection"):
            buf.append("-" + name)
        elif m["mtype"] == "root":
            buf.append("-" + name + "-")
        else:
            buf.append(name)
    return " + ".join(buf)


WORDS = lex.execute("select id, lemma from words order by id").fetchall()
cur = out.cursor()
stats = collections.Counter()
conf_sum = 0.0
fails = []

for wid, lemma in WORDS:
    if lemma in FUNC or POS.get(lemma) in FUNC_POS:
        cur.execute("""insert into word_split(word_id,lemma,method,n_parts,
                       segmentation,confidence,status,reason)
                       values (?,?,?,?,?,?,?,?)""",
                    (wid, lemma, "function", 1, lemma, 0.99, "ok", "功能词，不拆"))
        # 功能词也是一段：不写 split_part 会让下游质检拿到空 parts
        cur.execute("""insert into split_part(split_id,part_index,surface,morpheme_id,
                       role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                       values (?,?,?,?,?,?,?,?,?,?)""",
                    (cur.lastrowid, 0, lemma, None, "function", 0, "", "功能词",
                     0, len(lemma)))
        stats["function"] += 1
        continue
    path, method = split(lemma)
    if path is None:
        if lemma in POS:                     # 是真实英语词，只是切不开 → 原子词
            cur.execute("""insert into word_split(word_id,lemma,method,n_parts,
                           segmentation,confidence,status,reason)
                           values (?,?,?,?,?,?,?,?)""",
                        (wid, lemma, "atomic", 1, lemma, 0.5, "ok", method))
            sid = cur.lastrowid
            cur.execute("""insert into split_part(split_id,part_index,surface,
                           morpheme_id,role,is_variant,orth_rule,gloss_zh,
                           start_offset,end_offset) values (?,?,?,?,?,?,?,?,?,?)""",
                        (sid, 0, lemma, None, "whole", 0, "", "", 0, len(norm(lemma))))
            stats["atomic"] += 1
            continue
        cur.execute("""insert into word_split(word_id,lemma,method,n_parts,
                       segmentation,confidence,status,reason)
                       values (?,?,?,?,?,?,?,?)""",
                    (wid, lemma, "failed", 0, "", 0.0, "failed", method))
        stats["failed"] += 1
        if len(fails) < 600:
            fails.append((lemma, method))
        continue
    nseg, q, parts = path
    conf = round(min(0.99, 0.55 + 0.12 * q / max(nseg, 1)), 2)
    review = 1 if any(p[5] for p in parts) else 0
    cur.execute("""insert into word_split(word_id,lemma,method,n_parts,
                   segmentation,confidence,status,reason,needs_review)
                   values (?,?,?,?,?,?,?,?,?)""",
                (wid, lemma, method, nseg, render(parts), conf, "ok", "", review))
    sid = cur.lastrowid
    for k, (i, j, seg, m, is_var, orth) in enumerate(parts):
        cur.execute("""insert into split_part(split_id,part_index,surface,morpheme_id,
                       role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                       values (?,?,?,?,?,?,?,?,?,?)""",
                    (sid, k, seg, m["id"], m["mtype"], is_var, orth, m["gloss"], i, j))
    stats[method] += 1
    stats["parts_%d" % min(nseg, 5)] += 1
    conf_sum += conf

out.commit()

# ---------------------------------------------------------------- 报告
total = len(WORDS)
ok = stats["rule"] + stats["whole"] + stats["function"] + stats["atomic"]
print(f"词条 {total}　拆解成功 {ok}（{ok/total*100:.1f}%）　失败 {stats['failed']}\n")
print("== 方法 ==")
print(f"  rule 规则拆解      {stats['rule']}")
print(f"  whole 整词即词元   {stats['whole']}")
print(f"  function 功能词     {stats['function']}")
print(f"  atomic 原子词       {stats['atomic']}")
print(f"  failed             {stats['failed']}")
print("\n== 段数分布 ==")
for k in range(1, 6):
    c = stats.get("parts_%d" % k, 0)
    print(f"  {k}{'+' if k == 5 else ' '} 段  {c:5d}  {c/total*100:5.1f}%")
print(f"\n平均置信度 {conf_sum/max(ok,1):.2f}")

print("\n== 失败原因 TOP 8 ==")
for k, c in collections.Counter(r for _w, r in fails).most_common(8):
    print(f"  {k:44s} {c}")

print("\n== 抽样 ==")
for lemma in ("impossible", "incoming", "coming", "become", "bookshelf",
              "national", "international", "unhappy", "reporter", "government",
              "comic", "possible", "creation", "happiness", "committed"):
    r = out.execute("select segmentation,method,confidence from word_split where lemma=?",
                    (lemma,)).fetchone()
    print(f"  {lemma:14s} {r[1] if r else '-':6s} {(r[0] if r else '-')[:56]:56s} {r[2] if r else ''}")

print("\n== 最常用词元 ==")
for r in out.execute("""select p.morpheme_id, count(*) c from split_part p
                        group by 1 order by c desc limit 10"""):
    print(f"  {str(r[0]):26s} {r[1]}")

print(f"\n写出 {SPLIT_DB} :: word_split / split_part")
