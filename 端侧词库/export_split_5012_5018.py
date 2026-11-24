# -*- coding: utf-8 -*-
"""导出词频 5012-5018 十词分拆 md（含词义、判定依据）。数据从库读取。"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SP = sqlite3.connect(os.path.join(HERE, "out", "split.db"))
LX = sqlite3.connect(os.path.join(HERE, "out", "lexicon.db"))
GLOSS = json.load(open(os.path.join(HERE, "out", "split_gloss.json"), encoding="utf-8"))

WORDS = ["follower", "faithful", "wit", "haunt", "spectacle",
         "respective", "probable", "sheriff", "miserable", "dual"]


def gloss(w):
    return (GLOSS.get(w, "—") or "—").replace("|", "／")


buf = []
buf.append("# 10 词分拆结果（词频 5012–5018）\n")
buf.append("规则：`english-word-root-splitter` v3.3。两名代理各拆 5 词，主理人验收，`sheriff` 人工改判整词。全部结果已入库。\n")
buf.append("## 速览表\n")
buf.append("| # | 词 | 词义 | 切分 | 判定 | 讲解（≤30 字） |\n|---:|---|---|---|---|---|")
for i, w in enumerate(WORDS, 1):
    wid = SP.execute("select word_id from word_split where lemma=?", (w,)).fetchone()[0]
    sp = SP.execute("select segmentation from word_split where word_id=?", (wid,)).fetchone()[0]
    au = LX.execute("select verdict from word_audit where word_id=?", (wid,)).fetchone()[0]
    ex = LX.execute("select narrative from word_explanation where word_id=?", (wid,)).fetchone()[0]
    buf.append("| %d | %s | %s | %s | %s | %s |" % (i, w, gloss(w), sp, au, ex))
buf.append("")

buf.append("## 逐词明细\n")
for i, w in enumerate(WORDS, 1):
    wid = SP.execute("select word_id from word_split where lemma=?", (w,)).fetchone()[0]
    sp = SP.execute("""select method,n_parts,segmentation,confidence from word_split where word_id=?""", (wid,)).fetchone()
    au = LX.execute("select verdict,script_seg,audit_seg,reason,principles from word_audit where word_id=?", (wid,)).fetchone()
    ex = LX.execute("""select kind,parts_json,synthesis,extensions,narrative from word_explanation where word_id=?""", (wid,)).fetchone()
    buf.append("### %d. %s（%s）\n" % (i, w, wid))
    buf.append("- **词义**：%s" % gloss(w))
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
        buf.append("- **审计**：%s；原切分 `%s` → `%s`（原则 %s）" % (au[0], au[1], au[2], au[4]))
        buf.append("- **判定依据**：%s" % au[3])
    if ex:
        buf.append("- **讲解**（%s）：%s" % (ex[0], ex[4]))
        if ex[0] == "split":
            buf.append("  - 合成义：%s；引申：%s" % (ex[2], "、".join(json.loads(ex[3]))))
    buf.append("")

out = os.path.join(HERE, "out", "分拆结果_5012_5018.md")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))
print("导出", out, "| 词数", len(WORDS))
