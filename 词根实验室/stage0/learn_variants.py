#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段2-A · 词根变体表自动学习（零人工核验）

问题：
    Wiktionary 给的是构词学形式  capiō、sistō、regō
    英语词面是                  ceive、sist、rect
    字符级对不上 → 阶段0 对齐率只有 44%

方案：同词族差分（paradigm differencing）
    同一个拉丁词根 R 派生出的全部英语词 W₁…Wₙ，各自搭配不同词缀 A₁…Aₙ
        receive  = re-  + capiō
        deceive  = de-  + capiō
        conceive = con- + capiō
        perceive = per- + capiō
    用词缀的（含同化）变体切掉词面，剩余部分就是 R 在英语中的实际形态：
        receive  - re  = ceive
        deceive  - de  = ceive
        conceive - con = ceive
        perceive - per = ceive
    → capiō ⇒ ceive（4 票一致）

零人工核验：每个映射的置信度 = 众数票数 / 总票数，完全由数据决定。
"""
import csv, json, os, re, unicodedata
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- 前缀同化表：构词学形式 → 词面可能形式 ----
ASSIM = {
    "ad":  ["ad", "ac", "af", "ag", "al", "ap", "ar", "as", "at", "a"],
    "con": ["con", "com", "col", "cor", "co"],
    "in":  ["in", "im", "il", "ir", "en", "em"],
    "sub": ["sub", "suc", "suf", "sug", "sum", "sup", "sur", "sus"],
    "ob":  ["ob", "oc", "of", "op", "os"],
    "ex":  ["ex", "e", "ef", "ec"],
    "dis": ["dis", "dif", "di"],
    "syn": ["syn", "sym", "syl", "sy"],
    "en":  ["en", "em"],
    "com": ["com", "con", "col", "cor"],
    "per": ["per", "pel"],
    "trans": ["trans", "tran"],
    "inter": ["inter", "intel"],
}

# 后缀词面变体（英语内部拼写调整）
SUF_ALT = {
    "ing": ["ing"],
    "ed":  ["ed", "d", "t"],
    "er":  ["er", "r", "or", "ar"],
    "al":  ["al", "ial", "ual"],
    "ous": ["ous", "ious", "eous"],
    "ity": ["ity", "ty"],
    "tion": ["tion", "sion", "ation", "ition"],
    "ive": ["ive", "ative", "itive"],
    "able": ["able", "ible"],
    "ment": ["ment"],
    "ness": ["ness"],
    "ly":  ["ly", "ally", "ily"],
}

def strip_acc(s):
    return "".join(c for c in unicodedata.normalize("NFD", s)
                   if unicodedata.category(c) != "Mn")

def norm(form):
    """构词学形式 → 裸小写串"""
    s = strip_acc(form).lower()
    s = re.sub(r"[^a-z]", "", s)
    return s

def parse_parts(s):
    """'re- + capiō' → [('re','prefix'), ('capiō','root')]"""
    raw = [x.strip() for x in s.split("+") if x.strip()]
    out = []
    for i, f in enumerate(raw):
        bare = norm(f)
        if not bare:
            continue
        if f.endswith("-") and not f.startswith("-"):
            role = "prefix"
        elif f.startswith("-") and not f.endswith("-"):
            role = "suffix"
        elif f.startswith("-") and f.endswith("-"):
            role = "circumfix"
        else:
            # 裸词一律是词根/词基。Wiktionary 用 `-` 明确标记词缀，
            # 没标的就是实词成分（capiō、dure、other 都是）
            role = "root"
        out.append((bare, role, f))
    return out

def strip_inflect(s):
    """剥英语屈折词尾。样本里混着 committed / scripting / parties 这类形式，
    不剥就会把 mitted / scripted 当成词根形态投票。"""
    for t in ("ingly", "edly", "ing", "ied", "ies", "ed", "es", "s", "ly", "er", "est"):
        if s.endswith(t) and len(s) - len(t) >= 3:
            base = s[: -len(t)]
            if t in ("ied", "ies"):
                base += "y"
            return base
    return s

def learn(rows):
    """
    返回：
      table[root] = {"main": 主变体, "conf": 置信度, "votes": {形式:票数}, "n": 样本数}
      orphan     = 无法定票的组（样本全被切空）
    """
    groups = defaultdict(list)   # root_form -> [(word, affix_form, side)]
    for r in rows:
        if not r.get("parts"):
            continue
        ps = parse_parts(r["parts"])
        if len(ps) != 2:
            continue
        (f0, r0, raw0), (f1, r1, raw1) = ps
        w = norm(r["word"])
        if not w:
            continue
        # 前缀 + 词根
        if r0 == "prefix" and r1 == "root":
            groups[f1].append((w, f0, "prefix"))
        # 词根 + 后缀
        elif r0 == "root" and r1 == "suffix":
            groups[f0].append((w, f1, "suffix"))
        # 双词根（合成词）：英语内部拼写，不需要变体映射，跳过

    table, orphan = {}, []
    for root, items in groups.items():
        votes = Counter()
        for w, affix, side in items:
            if side == "prefix":
                vs = ASSIM.get(affix, [affix])
                if affix not in vs:
                    vs = vs + [affix]
                # 只取最长匹配：congress 应切 con 而非 co，否则剩 ngress
                hit = [v for v in vs if v and w.startswith(v) and len(w) - len(v) >= 2]
                if hit:
                    v = max(hit, key=len)
                    votes[w[len(v):]] += 1
            else:
                vs = SUF_ALT.get(affix, [affix])
                if affix not in vs:
                    vs = vs + [affix]
                hit = [v for v in vs if v and w.endswith(v) and len(w) - len(v) >= 2]
                if hit:
                    v = max(hit, key=len)
                    votes[w[: -len(v)]] += 1
        if not votes:
            orphan.append((root, len(items)))
            continue
        # 剥屈折词尾后合并同形态票数
        merged = Counter()
        for form, c in votes.items():
            merged[strip_inflect(form)] += c
        votes = merged
        main, cnt = votes.most_common(1)[0]
        total = sum(votes.values())
        table[root] = {
            "main": main,
            "conf": round(cnt / total, 3),
            "votes": dict(votes.most_common(6)),
            "n": len(items),
            # 拉丁形式与英语形态相同 → 该词根本来就是英语词，映射无信息量
            "informative": main != root,
        }
    return table, orphan

def self_check(table, rows):
    """
    自检：用学到的变体表回代，看能对齐多少词
    规则：词面必须以 main 形式包含该词根（允许 1 字符容差）
    """
    ok = bad = 0
    fails = []
    for r in rows:
        if not r.get("parts"):
            continue
        ps = parse_parts(r["parts"])
        if len(ps) != 2:
            continue
        (f0, r0, _), (f1, r1, _) = ps
        root = f1 if r1 == "root" else (f0 if r0 == "root" else None)
        if not root or root not in table:
            continue
        main = table[root]["main"]
        w = norm(r["word"])
        # 词根形态必须出现在词面里
        if main in w or (len(main) > 3 and main[:-1] in w) or (len(main) > 3 and main[1:] in w):
            ok += 1
        else:
            bad += 1
            if len(fails) < 15:
                fails.append((r["word"], root, main))
    return ok, bad, fails

if __name__ == "__main__":
    IN_CSV = os.environ.get("IN_CSV", "stage0_results.csv")
    rows = list(csv.DictReader(open(os.path.join(HERE, IN_CSV), encoding="utf-8-sig")))
    table, orphan = learn(rows)

    print(f"=== 变体表学习结果 ===")
    print(f"样本词 {len(rows)}  有拆解 {sum(1 for r in rows if r.get('parts'))}")
    print(f"学到映射 {len(table)} 条（覆盖 {sum(v['n'] for v in table.values())} 个词）")
    print(f"无法定票 {len(orphan)} 条")

    conf_hi = [k for k, v in table.items() if v["conf"] >= 0.8]
    conf_mid = [k for k, v in table.items() if 0.5 <= v["conf"] < 0.8]
    conf_lo = [k for k, v in table.items() if v["conf"] < 0.5]
    print(f"\n置信度分布：≥0.8 有 {len(conf_hi)} 条 / 0.5–0.8 有 {len(conf_mid)} 条 / <0.5 有 {len(conf_lo)} 条")

    print(f"\n=== 高频词根变体（按样本数排序，前 30）===")
    print(f"{'拉丁形式':14s} {'英语词面':12s} {'置信':>5s} {'样本':>4s}  其它候选")
    for root, v in sorted(table.items(), key=lambda x: -x[1]["n"])[:30]:
        others = [f"{k}({c})" for k, c in v["votes"].items() if k != v["main"]][:3]
        print(f"{root:14s} {v['main']:12s} {v['conf']:5.2f} {v['n']:4d}  {', '.join(others)}")

    print(f"\n=== 低置信度样例（<0.5，需注意）===")
    for root in conf_lo[:12]:
        v = table[root]
        print(f"  {root:14s} → {v['main']:10s} conf={v['conf']:.2f}  votes={v['votes']}")

    print(f"\n=== 无法定票 ===")
    for root, n in orphan[:10]:
        print(f"  {root:14s} 样本 {n}")

    ok, bad, fails = self_check(table, rows)
    print(f"\n=== 回代自检 ===")
    print(f"  词面含词根主形态：{ok} / {ok+bad} = {ok/(ok+bad)*100:.1f}%")
    print(f"  不符 {bad} 条，样例：")
    for w, r, m in fails:
        print(f"    {w:18s} root={r:10s} main={m}")

    outp = os.path.join(HERE, "root_variants.json")
    # 合并种子表（拉丁完成分词词干，不规则变化）——数据没覆盖到的词根由它兜底
    try:
        from latin_stems import SEED_VARIANTS
    except Exception:
        SEED_VARIANTS = {}
    seeded = 0
    for root, vs in SEED_VARIANTS.items():
        if root in table:
            # 已有数据学习结果：把 seed 变体补进候选（低票），不动 main/conf
            for v in vs:
                if v not in table[root]["votes"]:
                    table[root]["votes"][v] = 0.5
                    seeded += 1
        else:
            table[root] = {
                "main": vs[0],
                "conf": 0.6,
                "votes": {v: 0.5 for v in vs},
                "n": 0,
                "src": "seed",
            }
            seeded += 1

    json.dump({
        "meta": {
            "source": "stage0_results.csv 同词族差分 + latin_stems 种子表",
            "samples": len(rows),
            "mappings": len(table),
            "from_data": sum(1 for v in table.values() if v.get("src") != "seed"),
            "from_seed": sum(1 for v in table.values() if v.get("src") == "seed"),
            "conf_ge_0.8": len(conf_hi),
            "conf_0.5_0.8": len(conf_mid),
            "conf_lt_0.5": len(conf_lo),
        },
        "variants": table,
    }, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n已写入 {outp}")
    print(f"  合计 {len(table)} 条映射（数据 {len(table)-sum(1 for v in table.values() if v.get('src')=='seed')} + 种子 {sum(1 for v in table.values() if v.get('src')=='seed')}），"
          f"补充候选 {seeded} 个")
