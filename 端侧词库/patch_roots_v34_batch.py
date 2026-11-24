# -*- coding: utf-8 -*-
"""v3.4 批量补词元到 roots_table_v2.txt（第500词批 rule_gap）。
按段落插入到段末，幂等（已存在则跳过）。
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOTS = os.path.join(HERE, "..", "会话产物包_20261123", "03_规则与词表", "roots_table_v2.txt")

# 段 -> [(form, meaning, note)]
ADD = {
    "root": [
        ("formid", "恐惧；畏惧", "源 formido/formidare；formidable"),
        ("explos", "爆发；驱出", "源 explodere 过去分词词干；explosive/explosion"),
        ("volut", "滚动；展开", "源 volvere；evolve/evolution/evolutionary"),
        ("jac", "躺；位于", "源 jacere 'to lie'；adjacent；与现有 jac|投掷 同形异源，分开登记"),
        ("voc", "呼喊；声音", "源 vocare/vox；invoke/vocal"),
        ("vok", "呼喊；声音", "voc 变体；invoke"),
        ("und", "波浪", "源 unda/undare；abundance/undulate"),
        ("iatr", "治疗；医生", "源 iatros/iatreia；psychiatric/psychiatry"),
    ],
    "prefix": [
        ("e-", "出；向外（ex- 在辅音前同化形）", "源 ex-；evolve/evade"),
    ],
    "suffix": [
        ("-ity", "…的状态／性质（抽象名词后缀）", "源 Latin -itas；clarity/locality/solidarity/ethnicity"),
        ("-iency", "…的状态／缺乏（抽象名词后缀）", "源 Latin -entia；deficiency/efficiency"),
        ("-ence", "…的状态／性质（抽象名词后缀）", "源 Latin -entia，-ance 变体；innocence/difference"),
        ("-oir", "…的场所／集合（名词后缀）", "源 Latin -orium（-ory 同源）；reservoir"),
        ("-iatric", "…治疗的；…医学的", "源 Greek iatreia；psychiatric/geriatric"),
    ],
}


def main():
    lines = open(ROOTS, encoding="utf-8").read().splitlines()
    # 找段边界
    marks = {}
    for i, l in enumerate(lines):
        s = l.strip()
        if s == "# 字根-变体":
            marks["root_end"] = i
        elif s == "# 前缀":
            marks["variant_end"] = i
        elif s == "# 后缀":
            marks["prefix_end"] = i
    ends = {"root": marks["root_end"] - 1, "prefix": marks["prefix_end"] - 1, "suffix": len(lines) - 1}
    secname = {"root": "字根-中文含义", "prefix": "前缀", "suffix": "后缀"}

    added = []
    # 从后往前插，避免行号错位
    for sec in ("suffix", "prefix", "root"):
        ins = ends[sec]
        block = []
        for form, meaning, note in ADD[sec]:
            # 幂等：全表查 form 是否已登记为词形
            if any(re.match(r"\s*" + re.escape(form) + r"\s*\|", l) for l in lines):
                continue
            line = "%s | %s | v3.4补录：%s" % (form, meaning, note)
            block.append(line)
            added.append((secname[sec], form))
        if block:
            # 跳过段末空行，插到最后一个非空行之后
            while ins >= 0 and not lines[ins].strip():
                ins -= 1
            lines[ins + 1:ins + 1] = [""] + block

    with open(ROOTS, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("补录词元", len(added), "个")
    for sec, form in added:
        print("  [%s] %s" % (sec, form))


if __name__ == "__main__":
    main()
