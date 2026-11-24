#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
人工精修词条 —— 用来固定「一个词允许多条分析路径」的样板。

每条分析都必须回答四个问题，缺一条就不许入库：
  1. 这是什么性质的分析？      analysis_type
  2. 依据是什么？              evidence_note
  3. 有多可信？来源是谁？      confidence + source
  4. 谁来背书？                review_status

parts 里的 aligned=False 表示该段无法按现代拼写线性切分（音变、同化、拉丁词尾），
这类分段不写 offsets，只展示重构形式 —— 不硬凑一个假区间。
"""

SOURCES = [
    # id, type, title, edition, author, year, url, license, reliability, note
    ("SRC:ECDICT", "dictionary", "ECDICT 英汉词典", "2023", "", 2023,
     "https://github.com/skywind3000/ECDICT", "MIT", 0.80,
     "词条、词性、中文释义、考试标签、柯林斯/牛津标记的主要来源"),
    ("SRC:WORDROOT", "dictionary", "英语词根词典（wordroot）", "", "", 2020, "", "", 0.70,
     "词根英文释义与来源语"),
    ("SRC:ETY", "etymology", "Online Etymology Dictionary", "", "Douglas Harper", 2024,
     "https://www.etymonline.com", "CC BY-SA 4.0", 0.85,
     "历史词源分析的主要依据；引用时保留词条链接"),
    ("SRC:RULE", "manual", "构词规则引擎", "v1", "", 2026, "", "", 0.70,
     "按词面切分 + 词典释义回填，未人工复核"),
    ("SRC:MANUAL", "manual", "人工精修", "v1", "", 2026, "", "", 0.95,
     "逐条核对构词与词源后录入"),
    ("SRC:EXAM", "exam_syllabus", "考试大纲词表", "2024", "", 2024, "", "", 0.90,
     "中考/高考/四六级/考研/雅思托福 GRE 词表映射"),
    ("SRC:MODEL", "model", "模型辅助生成", "", "", 2026, "", "", 0.55,
     "仅作候选，必须经规则或人工复核才可提升置信度"),
]

# ---------------------------------------------------------------------------
# 拼写规则：变体为什么长这样
# ---------------------------------------------------------------------------
RULES = [
    # code, type, description, from, to, applies_to_morpheme, example
    ("ASSIM_IN_PBM", "assimilation", "in- 在 p / b / m 前同化为 im-", "in-", "im-",
     "M:prefix:in:1", "impossible, import, immune"),
    ("ASSIM_IN_L", "assimilation", "in- 在 l 前同化为 il-", "in-", "il-",
     "M:prefix:in:1", "illegal, illusion"),
    ("ASSIM_IN_R", "assimilation", "in- 在 r 前同化为 ir-", "in-", "ir-",
     "M:prefix:in:1", "irregular, irrigate"),
    ("ASSIM_SUB", "assimilation", "sub- 在 c / f / p / s 前同化为 suc- / suf- / sup- / sus-", "sub-", "suc-/suf-/sup-/sus-",
     "M:prefix:sub:1", "succeed, suffer, support, suspect"),
    ("ASSIM_EX_F", "assimilation", "ex- 在 f 前同化为 ef-", "ex-", "ef-",
     "M:prefix:ex:1", "effect, efficient"),
    ("ELISION_EX", "elision", "ex- 在辅音前省略 x，写作 e-", "ex-", "e-",
     "M:prefix:ex:1", "emit, eject, elect"),
    ("MIT_MISS", "consonant_change", "mit- 在名词化/形容词化前变为 miss-", "mit", "miss",
     "M:root:mit:1", "mission, permission, admission"),
    ("GREEK_IA_Y", "vowel_change", "希腊 -ia 经法语进入英语后作 -y / -ie", "-ia", "-y",
     "M:suffix:ia:1", "biography, philosophy, history"),
    ("Y_TO_I", "y_to_i", "以辅音字母 + y 结尾的词加后缀时 y 变 i", "y", "i",
     "", "happy → happiness, carry → carried"),
    ("E_DROP", "e_drop", "以不发音 e 结尾的词加元音开头后缀时去 e", "e", "",
     "", "create → creation, move → movable"),
]

# ---------------------------------------------------------------------------
# 词元：同形不同义必须分号（sense_no 不同 = 不同词元）
# ---------------------------------------------------------------------------
MORPHEMES = [
    # id, canonical, norm, type, sense_no, sense_label, zh, en, origin, etymon, productivity, status, source, note
    ("M:prefix:in:1", "in-", "in", "prefix", 1, "否定", "不；非", "not, opposite of",
     "latin", "in-", "high", "verified", "SRC:ETY",
     "与 in-（进入）同形异义，必须分号建模，否则 impossible 与 inspect 会被算成同一个前缀"),
    ("M:prefix:in:2", "in-", "in", "prefix", 2, "进入", "进入；在内", "into, in, on",
     "latin", "in-", "high", "verified", "SRC:ETY",
     "同形义项 2：inspect / include / invade；与否定 in- 无意义上的派生关系"),
    ("M:prefix:ex:1", "ex-", "ex", "prefix", 1, "向外", "出；向外；以前的", "out, out of, former",
     "latin", "ex-", "high", "verified", "SRC:ETY", ""),
    ("M:prefix:sub:1", "sub-", "sub", "prefix", 1, "在下", "在下；次；接近", "under, below",
     "latin", "sub-", "high", "verified", "SRC:ETY", ""),
    ("M:prefix:trans:1", "trans-", "trans", "prefix", 1, "穿过", "穿过；转变", "across, through",
     "latin", "trans-", "high", "verified", "SRC:ETY", ""),
    ("M:prefix:un:1", "un-", "un", "prefix", 1, "否定", "不；相反动作", "not, reverse",
     "old_english", "un-", "high", "verified", "SRC:ETY", "本族语前缀，与拉丁 in- 同功能但来源不同"),

    ("M:root:sist:1", "-sist-", "sist", "root", 1, "站立", "站立；使站住", "stand, make stand",
     "latin", "sistere", "medium", "verified", "SRC:ETY",
     "拉丁 sistere（stare 的反复态）；exist / consist / insist / persist / resist / subsist 共用"),
    ("M:root:spect:1", "-spect-", "spect", "root", 1, "看", "看；注视", "look, observe",
     "latin", "specere", "high", "verified", "SRC:ETY", "变体 spec / spic，如 suspect / conspicuous"),
    ("M:root:mit:1", "-mit-", "mit", "root", 1, "送", "送；放出", "send, let go",
     "latin", "mittere", "high", "verified", "SRC:ETY",
     "动词多用 mit（submit/transmit/permit），名词化多用 miss（mission/permission）"),
    ("M:root:port:1", "-port-", "port", "root", 1, "携带", "携带；搬运", "carry",
     "latin", "portare", "high", "verified", "SRC:ETY", ""),
    ("M:root:graph:1", "-graph-", "graph", "root", 1, "写", "写；画；记录", "write, draw",
     "greek", "graphein", "high", "verified", "SRC:ETY", ""),
    ("M:root:histor:1", "histor-", "histor", "root", 1, "探究", "探究；记述", "inquiry, narrative",
     "greek", "historia", "low", "verified", "SRC:ETY", "粘着词根，仅见于 history / historian / historic"),
    ("M:combining_form:bio:1", "bio-", "bio", "combining_form", 1, "生命", "生命；生物", "life",
     "greek", "bios", "high", "verified", "SRC:ETY", "希腊组合形式，需与另一词根组合成词"),

    ("M:suffix:ion:1", "-ion", "ion", "suffix", 1, "名词化", "名词后缀：动作或结果", "noun: act or result",
     "latin", "-ionem", "high", "verified", "SRC:ETY", ""),
    ("M:suffix:ia:1", "-ia", "ia", "suffix", 1, "名词化", "名词后缀（经法语常作 -y / -ie）", "noun: state, condition",
     "greek", "-ia", "medium", "verified", "SRC:ETY", "biography / philosophy 词尾的 y 即此"),
    ("M:suffix:y:1", "-y", "y", "suffix", 1, "名词化", "名词后缀：状态、性质", "noun: state, quality",
     "latin", "-ia", "medium", "verified", "SRC:ETY", "history / victory 中的 -y"),
    ("M:suffix:ing:1", "-ing", "ing", "suffix", 1, "分词/形容词化", "现在分词、动名词；也可作形容词后缀",
     "present participle; adjective-forming", "old_english", "-ing", "high", "verified", "SRC:ETY", ""),
    ("M:free:miss:1", "miss", "miss", "free_base", 1, "自由词基", "错过；未击中；思念",
     "fail to hit, fail to catch", "old_english", "missan", "high", "verified", "SRC:ETY",
     "与拉丁 mittere 的变体 miss- 同形异源：missing 的 miss 是『错过』，mission 的 miss 是『送』。"
     "这是全库最典型的同形异源冲突，靠 analysis_parts 指到不同词元来消歧。"),

    ("M:free:possible:1", "possible", "possible", "free_base", 1, "自由词基", "可能的", "that can be done",
     "latin", "possibilis", "high", "verified", "SRC:ETY", "本身是独立词条，同时可作构词词基"),
    ("M:free:happy:1", "happy", "happy", "free_base", 1, "自由词基", "快乐的", "feeling pleasure",
     "old_norse", "happ", "high", "verified", "SRC:ETY", ""),
    ("M:free:book:1", "book", "book", "free_base", 1, "自由词基", "书", "book",
     "old_english", "bōc", "high", "verified", "SRC:ETY", ""),
    ("M:free:shelf:1", "shelf", "shelf", "free_base", 1, "自由词基", "架子", "shelf",
     "old_english", "scelf", "high", "verified", "SRC:ETY", ""),
]

# 变体：canonical, variant_form, type, condition, phon_env, rule_code, confidence, is_canonical, source, note
VARIANTS = [
    ("M:prefix:in:1", "in-", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:prefix:in:1", "im-", "assimilation", "用于 p / b / m 之前", "next:p|b|m", "ASSIM_IN_PBM", 0.99, 0, "SRC:MANUAL",
     "impossible / import / immune"),
    ("M:prefix:in:1", "il-", "assimilation", "用于 l 之前", "next:l", "ASSIM_IN_L", 0.99, 0, "SRC:MANUAL", "illegal / illusion"),
    ("M:prefix:in:1", "ir-", "assimilation", "用于 r 之前", "next:r", "ASSIM_IN_R", 0.99, 0, "SRC:MANUAL", "irregular / irrigate"),
    ("M:prefix:in:2", "in-", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:prefix:ex:1", "ex-", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:prefix:ex:1", "ef-", "assimilation", "用于 f 之前", "next:f", "ASSIM_EX_F", 0.95, 0, "SRC:MANUAL", "effect / efficient"),
    ("M:prefix:ex:1", "e-", "elision", "用于辅音之前（x 脱落）", "next:cons", "ELISION_EX", 0.9, 0, "SRC:MANUAL", "emit / eject / elect"),
    ("M:prefix:sub:1", "sub-", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:prefix:sub:1", "suc-", "assimilation", "用于 c 之前", "next:c", "ASSIM_SUB", 0.95, 0, "SRC:MANUAL", "succeed"),
    ("M:prefix:sub:1", "suf-", "assimilation", "用于 f 之前", "next:f", "ASSIM_SUB", 0.95, 0, "SRC:MANUAL", "suffer"),
    ("M:prefix:sub:1", "sup-", "assimilation", "用于 p 之前", "next:p", "ASSIM_SUB", 0.95, 0, "SRC:MANUAL", "support"),
    ("M:prefix:sub:1", "sus-", "assimilation", "用于 s 之前", "next:s", "ASSIM_SUB", 0.9, 0, "SRC:MANUAL", "suspect"),
    ("M:root:mit:1", "mit", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:root:mit:1", "miss", "allomorph", "名词化 / 形容词化时", "suffix:-ion|-ive", "MIT_MISS", 0.95, 0, "SRC:MANUAL",
     "mission / permission / admission；与 mit 是同一词元，不是两个词根"),
    ("M:suffix:ia:1", "-ia", "allomorph", "规范形", "", None, 1.0, 1, "SRC:MANUAL", ""),
    ("M:suffix:ia:1", "-y", "orthographic", "经法语 -ie 进入英语后作 -y", "word_final", "GREEK_IA_Y", 0.9, 0, "SRC:MANUAL",
     "biography / philosophy"),
]

# ---------------------------------------------------------------------------
# 词条：一个词 = 多条分析，每条分析带证据
# parts: (surface, morpheme_id|None, role, gloss_in_this_word, aligned)
# ---------------------------------------------------------------------------
WORDS = [
    {
        "lemma": "impossible", "pos": "adj.", "ipa": "/ɪmˈpɒsəbl/", "hyphenation": "im-pos-si-ble",
        "analyses": [
            dict(type="synchronic", parts=[("im", "M:prefix:in:1", "prefix", "不", True),
                                           ("possible", "M:free:possible:1", "root", "可能的", True)],
                 confidence=0.97, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="in- 在 p 前同化为 im-；possible 是自由词基，否定前缀直接加在其上，"
                          "整体语义可由成分推出（不 + 可能的），属最透明的共时构词。"),
            dict(type="allomorph", parts=[("im", "M:prefix:in:1", "prefix", "不", True),
                                          ("possible", "M:free:possible:1", "root", "可能的", True)],
                 confidence=0.99, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=20,
                 evidence="im- 不是独立前缀，而是 in- 在 /p b m/ 前的语音同化形式；"
                          "词元仍为 in-（M:prefix:in:1），im- 记录在 morpheme_variants 并绑定同化规则。"),
            dict(type="etymological", parts=[("in-", None, "prefix", "不", False),
                                             ("possibilis", "M:free:possible:1", "root", "可能的", False)],
                 confidence=0.92, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 impossibilis < in-（不）+ possibilis（可能的）< posse（能够）；"
                          "英语经古法语 impossible 借入。词源链与共时切分结论一致，但分段形式不同，故单列一条。"),
        ],
        "definitions": [
            ("en", 1, "not able to be done or to happen", "It is impossible to finish in one day.", "一天内完成是不可能的。"),
        ],
        "relations": [
            ("possible", "derivative", "M:free:possible:1", 0.95, "im- + possible 的直接派生"),
            ("possible", "antonym", None, 0.9, ""),
        ],
    },
    {
        "lemma": "exist", "pos": "vi.", "ipa": "/ɪɡˈzɪst/", "hyphenation": "ex-ist",
        "analyses": [
            dict(type="whole", parts=[("exist", None, "whole", "存在", True)],
                 confidence=0.95, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="共时层面不可再切分：ex- 在此不承担能产的『向外』义，-sist 也不能独立成词或自由复用，"
                          "整体作为一个词素使用。标记 whole 而不是硬拆，是对学习者的诚实。"),
            dict(type="pedagogical", parts=[("ex-", "M:prefix:ex:1", "prefix", "出", False),
                                            ("-sist-", "M:root:sist:1", "root", "站立", False)],
                 confidence=0.55, source="SRC:MANUAL", status="needs_review", method="manual",
                 primary=False, type_primary=True, rank=20,
                 evidence="教学记忆钩子：ex-（出）+ -sist-（站）→『站出来 → 存在』。"
                          "注意这是记忆关联，不是共时构词：sist 不成词，且 exist 的现代语义无法由成分直接推出。"
                          "拉丁 exsistere 中 s 属词根，所以连词源切分也不是 e|xist。"),
            dict(type="etymological", parts=[("ex-", "M:prefix:ex:1", "prefix", "出", False),
                                             ("sistere", "M:root:sist:1", "root", "站立", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 existere / exsistere『出现、站出来』< ex-（出）+ sistere（站住，stare 的反复态）。"
                          "同族：consist / insist / persist / resist / subsist。"),
        ],
        "definitions": [
            ("en", 1, "to be real or present", "Such a rule does not exist.", "这样的规则并不存在。"),
        ],
        "relations": [
            ("existence", "derivative", None, 0.9, "exist + -ence"),
            ("consist", "word_family", "M:root:sist:1", 0.75, "共用 -sist-（站立）"),
            ("insist", "word_family", "M:root:sist:1", 0.75, ""),
            ("persist", "word_family", "M:root:sist:1", 0.75, ""),
            ("resist", "word_family", "M:root:sist:1", 0.75, ""),
            ("subsist", "word_family", "M:root:sist:1", 0.7, ""),
        ],
    },
    {
        "lemma": "inspect", "pos": "vt.", "ipa": "/ɪnˈspekt/", "hyphenation": "in-spect",
        "analyses": [
            dict(type="synchronic", parts=[("in", "M:prefix:in:2", "prefix", "进入", True),
                                           ("spect", "M:root:spect:1", "root", "看", True)],
                 confidence=0.96, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="in- 此处是『进入』义（M:prefix:in:2），不是否定义（M:prefix:in:1）；"
                          "spect 为可复用粘着词根。合起来『看进去 → 检查』。"
                          "这个例子说明同形前缀必须按义项分号，否则会和 impossible 归成一类。"),
            dict(type="etymological", parts=[("in-", "M:prefix:in:2", "prefix", "进入", False),
                                             ("specere", "M:root:spect:1", "root", "看", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 inspicere『向里看、检查』< in-（进入）+ specere（看）。"),
        ],
        "definitions": [
            ("en", 1, "to look at something closely in order to check it", "Officials inspected the factory.", "官员检查了工厂。"),
        ],
        "relations": [
            ("inspection", "derivative", None, 0.9, "inspect + -ion"),
            ("spectator", "word_family", "M:root:spect:1", 0.8, "共用 -spect-（看）"),
            ("aspect", "word_family", "M:root:spect:1", 0.7, ""),
            ("expect", "word_family", "M:root:spect:1", 0.7, "ex- + spectare（注视）"),
            ("suspect", "word_family", "M:root:spect:1", 0.7, ""),
        ],
    },
    {
        "lemma": "submit", "pos": "vt.", "ipa": "/səbˈmɪt/", "hyphenation": "sub-mit",
        "analyses": [
            dict(type="synchronic", parts=[("sub", "M:prefix:sub:1", "prefix", "在下", True),
                                           ("mit", "M:root:mit:1", "root", "送", True)],
                 confidence=0.90, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="sub-（在下）+ mit（送）→『送到下面 → 呈交 / 屈服』。mit 不独立成词，但可跨词复用，"
                          "属可分析的粘着词根，故仍标 synchronic 而非 pedagogical。"),
            dict(type="allomorph", parts=[("sub", "M:prefix:sub:1", "prefix", "在下", True),
                                          ("mit", "M:root:mit:1", "root", "送", True)],
                 confidence=0.88, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=20,
                 evidence="同一词元在名词化时取 miss-：submission。mit / miss 不是两个词根，"
                          "是 morpheme_variants 里的一条 allomorph 记录（规则 MIT_MISS）。"),
            dict(type="etymological", parts=[("sub-", "M:prefix:sub:1", "prefix", "在下", False),
                                             ("mittere", "M:root:mit:1", "root", "送", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 submittere『使低下、呈交、屈服』< sub-（在下）+ mittere（送、放出）。"),
        ],
        "definitions": [
            ("en", 1, "to give a document or proposal to someone for consideration", "Submit your report by Friday.", "周五前提交报告。"),
        ],
        "relations": [
            ("submission", "derivative", "M:root:mit:1", 0.9, "submit + -ion，mit → miss"),
            ("permit", "word_family", "M:root:mit:1", 0.75, ""),
            ("admit", "word_family", "M:root:mit:1", 0.75, ""),
            ("transmit", "word_family", "M:root:mit:1", 0.75, ""),
            ("mission", "word_family", "M:root:mit:1", 0.7, "miss 为 mit 的变体"),
        ],
    },
    {
        "lemma": "mission", "pos": "n.", "ipa": "/ˈmɪʃn/", "hyphenation": "mis-sion",
        "analyses": [
            dict(type="synchronic", parts=[("miss", "M:root:mit:1", "root", "送", True),
                                           ("ion", "M:suffix:ion:1", "suffix", "名词后缀", True)],
                 confidence=0.93, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="miss（mit 的变体，『送』）+ -ion（名词化）→『被送出的事 → 任务、使命』。"),
            dict(type="allomorph", parts=[("miss", "M:root:mit:1", "root", "送", True),
                                          ("ion", "M:suffix:ion:1", "suffix", "名词后缀", True)],
                 confidence=0.92, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=20,
                 evidence="miss 与 mit 同属 M:root:mit:1。输入 mit 也应能检索到 mission —— 变体归并的检索价值就在这里。"),
            dict(type="etymological", parts=[("missio", "M:root:mit:1", "root", "送", False),
                                             ("-ion", "M:suffix:ion:1", "suffix", "名词后缀", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 missio（发送）< mittere；经古法语 mission 进入英语。"),
        ],
        "definitions": [
            ("en", 1, "an important task, especially one that involves travelling", "a rescue mission", "救援任务"),
        ],
        "relations": [
            ("permission", "word_family", "M:root:mit:1", 0.8, "per- + miss + -ion"),
            ("emission", "word_family", "M:root:mit:1", 0.75, ""),
            ("dismiss", "word_family", "M:root:mit:1", 0.7, "dis- + miss"),
        ],
    },
    {
        "lemma": "transmit", "pos": "vt.", "ipa": "/trænzˈmɪt/", "hyphenation": "trans-mit",
        "analyses": [
            dict(type="synchronic", parts=[("trans", "M:prefix:trans:1", "prefix", "穿过", True),
                                           ("mit", "M:root:mit:1", "root", "送", True)],
                 confidence=0.94, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="trans-（穿过）+ mit（送）→『送过去 → 传输 / 传播』，语义透明。"),
            dict(type="etymological", parts=[("trans-", "M:prefix:trans:1", "prefix", "穿过", False),
                                             ("mittere", "M:root:mit:1", "root", "送", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 transmittere『送过去、移交』< trans-（穿过）+ mittere（送）。"),
        ],
        "definitions": [
            ("en", 1, "to send out signals, messages, or diseases", "The station transmits on FM.", "该电台用调频播出。"),
        ],
        "relations": [
            ("transmission", "derivative", None, 0.9, "transmit + -ion"),
            ("transmitter", "derivative", None, 0.85, ""),
        ],
    },
    {
        "lemma": "export", "pos": "vt.", "ipa": "/ɪkˈspɔːt/", "hyphenation": "ex-port",
        "analyses": [
            dict(type="synchronic", parts=[("ex", "M:prefix:ex:1", "prefix", "向外", True),
                                           ("port", "M:root:port:1", "root", "携带", True)],
                 confidence=0.95, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="ex-（向外）+ port（携带）→『运出去 → 出口』；与 import / transport / portable 共用 port。"),
            dict(type="etymological", parts=[("ex-", "M:prefix:ex:1", "prefix", "向外", False),
                                             ("portare", "M:root:port:1", "root", "携带", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 exportare『运出』< ex-（出）+ portare（搬运）。"),
        ],
        "definitions": [
            ("en", 1, "to send goods to another country for sale", "They export coffee to Europe.", "他们向欧洲出口咖啡。"),
        ],
        "relations": [
            ("import", "word_family", "M:root:port:1", 0.8, "im-（进入）+ port，方向相反"),
            ("transport", "word_family", "M:root:port:1", 0.8, ""),
            ("portable", "word_family", "M:root:port:1", 0.7, ""),
        ],
    },
    {
        "lemma": "biography", "pos": "n.", "ipa": "/baɪˈɒɡrəfi/", "hyphenation": "bi-og-ra-phy",
        "analyses": [
            dict(type="synchronic", parts=[("bio", "M:combining_form:bio:1", "combining_form", "生命", True),
                                           ("graph", "M:root:graph:1", "root", "写", True),
                                           ("y", "M:suffix:ia:1", "suffix", "名词后缀", True)],
                 confidence=0.90, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="三词元：bio-（生命）+ -graph-（写）+ -y（< 希腊 -ia，名词后缀）。"
                          "刻意保留这条三段以上的分析——拆解结构不设固定段数上限。"),
            dict(type="etymological", parts=[("bios", "M:combining_form:bio:1", "combining_form", "生命", False),
                                             ("graphein", "M:root:graph:1", "root", "写", False),
                                             ("-ia", "M:suffix:ia:1", "suffix", "名词后缀", False)],
                 confidence=0.88, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="希腊 biographia < bios（生命）+ graphein（写）+ -ia；17 世纪经拉丁进入英语。"),
        ],
        "definitions": [
            ("en", 1, "the story of a person's life written by someone else", "a biography of Einstein", "爱因斯坦传"),
        ],
        "relations": [
            ("biology", "word_family", "M:combining_form:bio:1", 0.75, "共用 bio-"),
            ("geography", "word_family", "M:root:graph:1", 0.7, "共用 -graph-"),
            ("biographer", "derivative", None, 0.85, ""),
        ],
    },
    {
        "lemma": "bookshelf", "pos": "n.", "ipa": "/ˈbʊkʃelf/", "hyphenation": "book-shelf",
        "analyses": [
            dict(type="compound", parts=[("book", "M:free:book:1", "root", "书", True),
                                         ("shelf", "M:free:shelf:1", "root", "架子", True)],
                 confidence=0.98, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="本族语复合词：book + shelf 直接并置，无连接元、无音变、无词性后缀。"
                          "复合词单列 compound，不与拉丁词根拆解混排。"),
        ],
        "definitions": [
            ("en", 1, "a shelf on which books are kept", "Put it back on the bookshelf.", "放回书架上。"),
        ],
        "relations": [
            ("book", "derivative", "M:free:book:1", 0.9, "复合词成分"),
            ("shelf", "derivative", "M:free:shelf:1", 0.9, "复合词成分"),
        ],
    },
    {
        "lemma": "history", "pos": "n.", "ipa": "/ˈhɪstri/", "hyphenation": "his-to-ry",
        "analyses": [
            dict(type="synchronic", parts=[("histor", "M:root:histor:1", "root", "探究、记述", True),
                                           ("y", "M:suffix:y:1", "suffix", "名词后缀", True)],
                 confidence=0.88, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="histor-（< 希腊 historia『探究、记述』）+ -y（名词后缀）。histor 为粘着词根，"
                          "仅见于 history / historian / historic。"),
            dict(type="folk", parts=[("his", None, "residue", "他的", True),
                                     ("tory", None, "residue", "（被误认为 story）", True)],
                 confidence=0.03, source="SRC:MODEL", status="rejected", method="manual",
                 primary=False, type_primary=True, rank=90,
                 evidence="民间词源『his story』——错误。history 借自希腊 historia，与英语代词 his 无关；"
                          "story 本身也源自 historia（经古法语 estoire）。"
                          "保留此条且标 rejected，是为了让 App 能主动辟谣，而不是悄悄删掉。"),
            dict(type="etymological", parts=[("historia", "M:root:histor:1", "root", "探究", False),
                                             ("-ia", "M:suffix:ia:1", "suffix", "名词后缀", False)],
                 confidence=0.9, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="希腊 historia『探究、叙述』< histōr『见证人、智者』；经拉丁 historia、古法语 estoire 进入英语。"),
        ],
        "definitions": [
            ("en", 1, "the study of past events", "a book about the history of China", "一本关于中国历史的书"),
        ],
        "relations": [
            ("historical", "derivative", None, 0.9, ""),
            ("historian", "derivative", None, 0.9, ""),
        ],
    },
    {
        "lemma": "nice", "pos": "adj.", "ipa": "/naɪs/", "hyphenation": "nice",
        "analyses": [
            dict(type="whole", parts=[("nice", None, "whole", "令人愉快的", True)],
                 confidence=0.90, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="现代英语中为单词素形容词，不可再拆；任何『拆成 ne + ice』式的分析都是错的。"),
            dict(type="etymological", parts=[("ne-", None, "prefix", "不", False),
                                             ("scius", None, "root", "知道的", False)],
                 confidence=0.85, source="SRC:ETY", status="human_verified", method="manual",
                 primary=False, type_primary=True, rank=30,
                 evidence="拉丁 nescius『无知的』< ne-（不）+ scire（知道）；经古法语 nice 入英语，"
                          "语义由『愚蠢』→『挑剔』→『精细』→『讨人喜欢』。词源可用于讲故事，不能用于拆词。"),
        ],
        "definitions": [
            ("en", 1, "pleasant or attractive", "a nice day", "美好的一天"),
        ],
        "relations": [],
    },
    {
        "lemma": "unhappy", "pos": "adj.", "ipa": "/ʌnˈhæpi/", "hyphenation": "un-hap-py",
        "analyses": [
            dict(type="synchronic", parts=[("un", "M:prefix:un:1", "prefix", "不", True),
                                           ("happy", "M:free:happy:1", "root", "快乐的", True)],
                 confidence=0.97, source="SRC:MANUAL", status="human_verified", method="manual",
                 primary=True, type_primary=True, rank=10,
                 evidence="un-（不）+ happy（自由词基），本族语前缀直接加在自由词基上，是最透明的构词类型；"
                          "注意 un- 与拉丁 in- 功能相同但来源不同，不可混为一条变体。"),
        ],
        "definitions": [
            ("en", 1, "not happy", "He looked unhappy.", "他看起来不开心。"),
        ],
        "relations": [
            ("happy", "antonym", "M:free:happy:1", 0.95, "un- 否定"),
        ],
    },
]

WORDS.append({
    "lemma": "missing", "pos": "adj.", "ipa": "/ˈmɪsɪŋ/", "hyphenation": "miss-ing",
    "analyses": [
        dict(type="synchronic", parts=[("miss", "M:free:miss:1", "root", "错过", True),
                                       ("ing", "M:suffix:ing:1", "suffix", "形容词后缀", True)],
             confidence=0.90, source="SRC:MANUAL", status="human_verified", method="manual",
             primary=True, type_primary=True, rank=10,
             evidence="miss（错过、未击中，本族语动词）+ -ing →『正在缺失的』。"
                      "注意：这里的 miss 与 mission 的 miss（拉丁 mittere『送』的变体）同形异源，"
                      "必须指向不同词元，否则 missing 会被错误地并进 mit 词族。"),
    ],
    "definitions": [
        ("en", 1, "not present; lost", "Two pages are missing.", "缺了两页。"),
    ],
    "relations": [
        ("miss", "derivative", "M:free:miss:1", 0.9, "miss + -ing"),
    ],
})

# 媒体资源：只登记磁盘上真实存在的文件（不造假路径）
MEDIA = [
    # owner_type, owner_id, asset_type, lang, accent, rel_path, mime, license, note
    ("morpheme", "M:root:sist:1", "video", "zh-Hans", "", "media/assist-stand-beside.mp4",
     "video/mp4", "内部素材", "sist『站立』的动作示意：assist = as- + sist（站在旁边）"),
]
