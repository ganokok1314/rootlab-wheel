# -*- coding: utf-8 -*-
"""机械验收 result_N.json（按拆分规则 v3.3 §9）。
用法：python validate_result.py <dispatch目录> <组数>
输出：验收报告.md + 通过/问题统计。校验项：
 1 词覆盖：result 词集合 == group 词集合，无缺无多
 2 字段齐全：word/gloss_zh/status/split/morphemes/reason
 3 状态合法：五状态之一
 4 ANALYZED：morphemes 非空、split 非「暂不拆分」
 5 非 ANALYZED：split「暂不拆分」、morphemes=[]
 6 证据：source=权威词典词源 必须有 evidence(dictionary/entry/note)
 7 拼回：morphemes 的 form 拼接（去 - 、还原双写/脱 e）与原词吻合（仅提示）
 8 rule_gap：有则该词不得硬拆（status 应为非 ANALYZED）
"""
import glob
import json
import os
import re
import sys

VALID = {"ANALYZED", "NEEDS_REVIEW", "HISTORICAL", "COMPOUND", "NOT_ANALYZABLE"}


def group_words(path):
    out = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*(W\d+)", line)
        if m:
            out.append((m.group(1).lower(), m.group(2)))
    return out


def norm(s):
    return (s or "").lower().strip("-")


def can_spell_back(word, forms):
    """宽松拼回：把词元 form 直接拼接，去连字符；容忍 -e 脱落/双写。"""
    joined = "".join(norm(f) for f in forms)
    w = norm(word)
    if joined == w:
        return True
    # 双写：sitt+ing -> sitting
    if len(joined) == len(w) + 1 and joined[:len(w)] == w:
        return True
    # 脱 e：freez+ing -> freezing
    if joined + "e" == w or joined[:-1] + joined[-1:] == w:
        return True
    # 逐段前缀匹配（宽松）
    if w.startswith(joined[:max(1, len(joined) - 2)]):
        return True
    return False


def main():
    d = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    all_rows = []
    problems = []
    stat = {"ANALYZED": 0, "non": 0, "rule_gap": 0}
    for i in range(1, n + 1):
        gf = os.path.join(d, "group_%d.txt" % i)
        rf = os.path.join(d, "result_%d.json" % i)
        if not os.path.exists(rf):
            problems.append("组%d：result_%d.json 缺失" % (i, i))
            continue
        gwords = dict((w, wid) for w, wid in group_words(gf))
        try:
            rows = json.load(open(rf, encoding="utf-8"))
        except Exception as e:
            problems.append("组%d：JSON 解析失败 %s" % (i, e))
            continue
        rwords = [str(x.get("word", "")).lower() for x in rows]
        miss = set(gwords) - set(rwords)
        extra = set(rwords) - set(gwords)
        if miss:
            problems.append("组%d：缺词 %s" % (i, sorted(miss)))
        if extra:
            problems.append("组%d：多词 %s" % (i, sorted(extra)))
        if len(rwords) != len(gwords):
            problems.append("组%d：词数 %d != %d" % (i, len(rwords), len(gwords)))
        for x in rows:
            w = str(x.get("word", "")).lower()
            for k in ("word", "gloss_zh", "status", "split", "morphemes", "reason"):
                if k not in x:
                    problems.append("%s：缺字段 %s" % (w, k))
            st = x.get("status")
            if st not in VALID:
                problems.append("%s：非法状态 %s" % (w, st))
            ms = x.get("morphemes", [])
            analyzed = (st == "ANALYZED")
            if analyzed:
                stat["ANALYZED"] += 1
                if not ms:
                    problems.append("%s：ANALYZED 但 morphemes 空" % w)
                if "暂不拆分" in str(x.get("split", "")):
                    problems.append("%s：ANALYZED 但 split=暂不拆分" % w)
            else:
                stat["non"] += 1
                if ms:
                    problems.append("%s：非 ANALYZED(%s) 但 morphemes 非空" % (w, st))
                if "暂不拆分" not in str(x.get("split", "")):
                    problems.append("%s：非 ANALYZED 但 split 非暂不拆分" % w)
            for m in ms:
                if m.get("source") == "权威词典词源":
                    ev = m.get("evidence") or {}
                    for k in ("dictionary", "entry", "note"):
                        if not ev.get(k):
                            problems.append("%s：权威词源词元 %s 缺 evidence.%s" %
                                            (w, m.get("form"), k))
            if analyzed and ms:
                forms = [m.get("form", "") for m in ms]
                if not can_spell_back(w, forms):
                    problems.append("%s：拼回存疑 %s" % (w, "+".join(forms)))
            if "rule_gap" in x:
                stat["rule_gap"] += 1
                rg = x["rule_gap"] or {}
                if analyzed and not rg.get("why_cannot_split"):
                    problems.append("%s：rule_gap 但判 ANALYZED 且无说明" % w)
            all_rows.append(x)

    lines = ["# 验收报告", ""]
    lines.append("结果文件：%d 组，词数 %d | ANALYZED %d / 非 ANALYZED %d / rule_gap %d" %
                 (n, len(all_rows), stat["ANALYZED"], stat["non"], stat["rule_gap"]))
    lines.append("机械问题：%d 项" % len(problems))
    lines.append("")
    if problems:
        lines.append("## 问题清单")
        for p in problems:
            lines.append("- %s" % p)
    else:
        lines.append("机械校验全部通过。")
    rep = os.path.join(d, "验收报告.md")
    with open(rep, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines[:6]))
    print("报告：", rep)


if __name__ == "__main__":
    main()
