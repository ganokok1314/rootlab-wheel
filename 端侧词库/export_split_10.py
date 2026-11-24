# -*- coding: utf-8 -*-
"""导出 10 词分拆结果 md（词频 5000-5010 六词 + v3.3 屈折后缀四词）。数据全部从库读取。"""
import json
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SP = sqlite3.connect(os.path.join(HERE, "out", "split.db"))
LX = sqlite3.connect(os.path.join(HERE, "out", "lexicon.db"))
GLOSS = json.load(open(os.path.join(HERE, "out", "split_gloss.json"), encoding="utf-8"))


def gloss(w):
    return (GLOSS.get(w, "—") or "—").replace("|", "／")

WORDS = ["authentic", "tenure", "dome", "editorial", "locker", "surroundings",
         "freezing", "sitting", "sitted", "locker"]  # locker 两批口径都列出，按词去重展示

# 按 word_id 去重（locker 只展示一次）
seen = set()
order = []
for w in WORDS:
    r = SP.execute("select word_id from word_split where lemma=?", (w,)).fetchone()
    if r and r[0] not in seen:
        seen.add(r[0]); order.append((w, r[0]))


def parts_of(wid):
    return list(SP.execute("""select part_index,surface,morpheme_id,role,gloss_zh
        from split_part where split_id=(select id from word_split where word_id=?) order by part_index""", (wid,)))


def zh_of(mid):
    if not mid:
        return "—"
    r = SP.execute("select gloss_zh from min_morpheme_v03 where id=?", (mid,)).fetchone()
    return r[0] if r and r[0] else "—"


buf = []
buf.append("# 10 词分拆结果（合并展示）\n")
buf.append("按词频排名 5000–5010 的 6 词 + v3.3 屈折后缀 4 词，`locker` 两批重复只列一次，共 9 个唯一词。\n")
buf.append("规则：`english-word-root-splitter` v3.3（2026-11-23）。全部结果已入库（`word_split` / `word_audit` / `word_explanation` / `word_analyses`）。\n")

buf.append("## 速览表\n")
buf.append("| # | 词 | 词义 | 切分 | 判定 | 讲解（≤30 字） |\n|---:|---|---|---|---|---|")
for i, (w, wid) in enumerate(order, 1):
    sp = SP.execute("select segmentation from word_split where word_id=?", (wid,)).fetchone()
    au = LX.execute("select verdict from word_audit where word_id=?", (wid,)).fetchone()
    ex = LX.execute("select narrative from word_explanation where word_id=?", (wid,)).fetchone()
    buf.append("| %d | %s | %s | %s | %s | %s |" % (
        i, w, gloss(w), sp[0] if sp else "—", au[0] if au else "—", ex[0] if ex else "—"))
buf.append("")

buf.append("## 逐词明细\n")
for i, (w, wid) in enumerate(order, 1):
    sp = SP.execute("""select rule_seq,method,n_parts,segmentation,confidence,reason from word_split where word_id=?""", (wid,)).fetchone()
    au = LX.execute("select verdict,script_seg,audit_seg,reason,principles from word_audit where word_id=?", (wid,)).fetchone()
    ex = LX.execute("""select kind,parts_json,synthesis,extensions,narrative from word_explanation where word_id=?""", (wid,)).fetchone()
    buf.append("### %d. %s（%s）\n" % (i, w, wid))
    buf.append("- **切分**：`%s`（%d 段，%s，置信度 %.2f）" % (sp[3], sp[2], sp[1], sp[4]))
    buf.append("- **词元**：")
    for p in parts_of(wid):
        buf.append("  - `%s` → %s 〔%s，%s〕" % (p[1], zh_of(p[2]), p[2] or "未挂库", p[3]))
    if au:
        buf.append("- **审计**：%s；原切分 `%s` → `%s`（原则 %s）" % (au[0], au[1], au[2], au[4]))
        buf.append("- **判定依据**：%s" % au[3])
    if ex:
        buf.append("- **讲解**（%s）：%s" % (ex[0], ex[4]))
        if ex[0] == "split":
            buf.append("  - 合成义：%s；引申：%s" % (ex[2], "、".join(json.loads(ex[3]))))
    if sp[5]:
        buf.append("- **词源依据**：%s" % sp[5])
    buf.append("")

out = os.path.join(HERE, "out", "分拆结果_10词.md")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(buf))
print("导出", out, "| 唯一词", len(order))
