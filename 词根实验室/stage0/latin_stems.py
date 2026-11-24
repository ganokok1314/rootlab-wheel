#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
拉丁/希腊语词干的英语词面形态表（种子知识）

为什么需要它：
    拉丁动词的"完成分词词干"是不规则变化，规则推不出来：
        evolvō   → 完成分词 evolūtus   → 英语 evolution 的词干 evolut
        expellō  → 完成分词 expulsus  → 英语 expulsion 的词干 expuls
        mittō    → 完成分词 missus    → 英语 mission   的词干 miss
    这类变化在 Wiktionary 的拉丁条目里以 forms 字段存在，但抽取成本高；
    而它们是**封闭集合**（拉丁动词约 900 个，高频的不到 100 个），
    所以用一张人工整理的种子表覆盖，比全量抽取更划算。

来源：Lewis & Short 拉丁词典的动词变位表、Wiktionary 拉丁语动词条目。
每个词根给出「完成分词词干 + 现在词干 + 其他常见英语形态」，
按可信度降序（完成分词词干最常用于 -tion/-sion/-ive 派生）。

注意：这张表只描述**形态学规则**，不涉及任何具体英语单词的人工核验。
"""
import re, unicodedata

def norm(form):
    """与 align_surface.norm 一致：去变音符、去连字符/星号、只留 a-z"""
    s = "".join(c for c in unicodedata.normalize("NFD", form)
                if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z]", "", s)

# 拉丁动词/名词 → 英语词面可能形态（按可信度降序）
_RAW = {
    # ---- 最核心的 20 个（覆盖绝大多数 -tion/-sion/-ive/-al 派生）----
    "volvo":     ["volut", "volv"],
    "pello":     ["puls", "pell"],
    "mitto":     ["miss", "mit"],
    "cedo":      ["cess", "ced"],
    "gradior":   ["gress", "grad"],
    "traho":     ["tract", "trah"],
    "duco":      ["duct", "duc"],
    "scribo":    ["script", "scrib"],
    "specio":    ["spect", "spec", "spic"],
    "verto":     ["vers", "vert"],
    "struo":     ["struct", "stru"],
    "rumpo":     ["rupt", "rump"],
    "frango":    ["fract", "frang"],
    "solvo":     ["solut", "solv"],
    "sequor":    ["secut", "sequ"],
    "claudo":    ["clus", "clos", "claud"],
    "plico":     ["plic", "plex"],
    "teneo":     ["tent", "ten"],
    "video":     ["vis", "vid"],
    "venio":     ["vent", "ven"],
    "capio":     ["capt", "cept", "ceiv", "cip"],
    "facio":     ["fact", "fect", "fac", "fic"],
    "iacio":     ["iect", "ject"],
    "sto":       ["stat", "stant", "stance", "stit", "sist"],
    "sisto":     ["sist", "stat"],

    # ---- 高频次级 ----
    "flecto":    ["flex", "flect"],
    "plecto":    ["plex", "plect"],
    "stringo":   ["strict", "string"],
    "pungo":     ["punct", "pung"],
    "rapio":     ["rapt", "rap"],
    "emo":       ["empt", "em"],
    "sumo":      ["sumpt", "sum"],
    "cado":      ["cas", "cad"],
    "cerno":     ["cret", "cern"],
    "torqueo":   ["tort", "torqu"],
    "quaero":    ["quisit", "quaesit", "quer", "quir"],
    "nosco":     ["not", "nosc"],
    "cresco":    ["cret", "cresc"],
    "suadeo":    ["suas", "suad"],
    "spondeo":   ["spons", "spond"],
    "gero":      ["gest", "ger"],
    "uro":       ["ust", "ur"],
    "rego":      ["rect", "reg"],
    "tego":      ["tect", "teg"],
    "ago":       ["act", "ag"],
    "lego":      ["lect", "leg"],
    "premo":     ["press", "prem"],
    "tendo":     ["tens", "tent", "tend"],
    "pendo":     ["pens", "pend"],
    "censeo":    ["cens"],
    "sentio":    ["sens", "sent"],
    "salio":     ["sult", "sali"],
    "haereo":    ["hes", "haer"],
    "coquo":     ["coct"],
    "statuo":    ["stitut", "statu"],
    "sterno":    ["strat"],
    "spargo":    ["spers", "sparg"],
    "tergeo":    ["ters"],
    "augeo":     ["auct", "aug"],
    "fingo":     ["fict", "fing"],
    "pingo":     ["pict", "ping"],
    "vivo":      ["vict", "viv"],
    "vinco":     ["vict", "vinc"],
    "figo":      ["fix", "fig"],
    "necto":     ["nex", "nect"],
    "pecto":     ["pex", "pect"],
    "fluo":      ["flux", "flu"],
    "loquor":    ["locut", "loqu"],
    "maneo":     ["mans", "man"],
    "sedeo":     ["sess", "sed"],
    "mereo":     ["merit", "mer"],
    "placeo":    ["placit", "plac"],
    "noceo":     ["nox", "noc"],
    "doceo":     ["doct", "doc"],
    "vinco":     ["vict"],
    "solvo":     ["solut"],
    "cognosco":  ["cognit", "cognosc"],
    "intellego": ["intellect", "intelleg"],
    "proficiscor": ["profect"],
    "nascor":    ["nat", "nasc"],
    "morior":    ["mort", "mor"],
    "patior":    ["pass", "pat"],
    "fateor":    ["fass", "fat"],
    "vereor":    ["verit"],
    "tueor":     ["tuit", "tut"],
    "utor":      ["us", "ut"],
    "frango":    ["fract"],
    "tango":     ["tact", "tang"],
    "linquo":    ["lict", "linqu"],
    "relinquo":  ["relict", "relinqu"],
    "parco":     ["pars", "parc"],
    "carpo":     ["carpt", "carp"],
    "scando":    ["scans", "scand"],
    "pando":     ["pans", "pand"],
    "fundo":     ["fus", "fund"],
    "mando":     ["mans", "mand"],
    "vello":     ["vuls", "vell"],
    "sisto":     ["sist"],
    "haurio":    ["haust", "haur"],
    "sentio":    ["sens"],
    "aperio":    ["apert", "aper"],
    "operio":    ["opert", "oper"],
    "salio":     ["salt", "sult", "sali"],
    "consulo":   ["consult", "consul"],
    "cerno":     ["cret"],
    "sperno":    ["spret", "spern"],
    "sero":      ["sit", "ser"],
    "texo":      ["text", "tex"],
    "veho":      ["vect", "veh"],
    "traho":     ["tract"],
    "nubo":      ["nupt", "nub"],
    "repo":      ["rept", "rep"],
    "sculpo":    ["sculpt", "sculp"],
    "scindo":    ["sciss", "scind"],
    "findo":     ["fiss", "find"],
    "pario":     ["part", "par"],
    "satio":     ["sat"],
    "sisto":     ["sist"],
}

# norm 化 key，去重保序
SEED_VARIANTS = {}
for _k, _vs in _RAW.items():
    _key = norm(_k)
    if not _key:
        continue
    _seen, _out = set(), []
    for _v in _vs:
        _v = norm(_v)
        if _v and _v not in _seen:
            _seen.add(_v)
            _out.append(_v)
    SEED_VARIANTS[_key] = _out

if __name__ == "__main__":
    print(f"种子变体表 {len(SEED_VARIANTS)} 个词根，"
          f"{sum(len(v) for v in SEED_VARIANTS.values())} 个形态")
    for k in ("sto", "mitto", "capio", "volvo", "pello", "duco", "rego"):
        print(f"  {k:10s} -> {SEED_VARIANTS.get(k)}")
