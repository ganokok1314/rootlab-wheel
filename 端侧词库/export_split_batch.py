# -*- coding: utf-8 -*-
"""通用导出分拆结果 md（词义/切分/词元/判定依据，暂不加讲解）。数据从库读取。
用法：python export_split_batch.py out/dispatch200 5 分拆结果_200词.md 200
"""
import os
import re
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SP = sqlite3.connect(os.path.join(HERE, "out", "split.db"))
LX = sqlite3.connect(os.path.join(HERE, "out", "lexicon.db"))


def group_defs(d, n):
    """word -> 词义（按 group 顺序）"""
    g = {}
    for i in range(1, n + 1):
        p = os.path.join(HERE, d, "group_%d.txt" % i)
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*W\d+.*?词义:(.*)", line)
            if m:
                g[m.group(1).lower()] = m.group(2).strip().replace("|", "／")
    return g


def main():
    d = sys.argv[1]
    n = int(sys.argv[2])
    outname = sys.argv[3]
    title = sys.argv[4] if len(sys.argv) > 4 else "%d 词" % (n * 40)
    defs = group_defs(d, n)

    # 按 group 顺序收集词
    words = []
    for i in range(1, n + 1):
        p = os.path.join(HERE, d, "group_%d.txt" % i)
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*(W\d+)", line)
            if m:
                words.append((m.group(1).lower(), m.group(2)))
    print("导出词数", len(words))

    buf = ["# 分拆结果（%s）\n" % title,
           "规则：拆分规则 v3.4。代理并行拆分＋主理人验收（form 按实际拼写修正、rule_gap 按 §5.6 处理），全部结果已入库。讲解暂不生成。\n",
           "## 速览表\n",
           "| # | 词 | 词义 | 切分 | 判定 |\n|---:|---|---|---|---|"]
    for i, (w, wid) in enumerate(words, 1):
        sp = SP.execute("select segmentation from word_split where word_id=?", (wid,)).fetchone()
        au = LX.execute("select verdict from word_audit where word_id=?", (wid,)).fetchone()
        seg = sp[0] if sp else "—"
        verdict = au[0] if au else "—"
        buf.append("| %d | %s | %s | %s | %s |" % (i, w, defs.get(w, "—"), seg, verdict))
    buf.append("")

    buf.append("## 逐词明细\n")
    for i, (w, wid) in enumerate(words, 1):
        sp = SP.execute("select method,n_parts,segmentation,confidence from word_split where word_id=?", (wid,)).fetchone()
        au = LX.execute("select verdict,script_seg,audit_seg,reason from word_audit where word_id=?", (wid,)).fetchone()
        buf.append("### %d. %s（%s）\n" % (i, w, wid))
        buf.append("- **词义**：%s" % defs.get(w, "—"))
        if sp:
            buf.append("- **切分**：`%s`（%d 段，%s，置信度 %.2f）" % (sp[2], sp[1], sp[0], sp[3]))
        ps = list(SP.execute("""select surface,morpheme_id,role,gloss_zh from split_part
            where split_id=(select id from word_split where word_id=?) order by part_index""", (wid,)))
        if ps:
            buf.append("- **词元**：")
            for p in ps:
                g = "—"
                if p[1]:
                    r = SP.execute("select gloss_zh from min_morpheme_v03 where id=?", (p[1],)).fetchone()
                    g = r[0] if r and r[0] else p[3]
                buf.append("  - `%s` → %s 〔%s，%s〕" % (p[0], g or p[3], p[1] or "未挂库", p[2]))
        if au:
            buf.append("- **判定**：%s；原切分 `%s` → `%s`" % (au[0], au[1], au[2]))
            buf.append("- **判定依据**：%s" % au[3])
        buf.append("")

    out = os.path.join(HERE, "out", outname)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(buf))
    print("导出", out, "|", len(words), "词")
    SP.close()
    LX.close()


if __name__ == "__main__":
    main()
