#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
端侧词库查询演示 —— 这个 App 的竞争力不在「查词」，而在词元之间的关联。

  python query.py impossible        词条卡：多条拆解路径 + 证据 + 关联
  python query.py -m in-            词元反查：变体自动归并，按词频排
  python query.py -m mit            输入变体形也能找到同一词元
  python query.py -s possib         全文检索（trigram，支持子串）
  python query.py --stats           质量面板
"""
import argparse, os, sqlite3, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "lexicon.db")

TYPE_LABEL = {
    "synchronic": "现代构词", "etymological": "历史词源", "allomorph": "变体归并",
    "pedagogical": "教学关联", "compound": "复合词", "folk": "民间词源", "whole": "不可再拆",
}
STATUS_LABEL = {
    "human_verified": "人工复核", "auto_verified": "自动验证",
    "needs_review": "待复核", "rejected": "已否决",
}
ROLE_LABEL = {"prefix": "前缀", "root": "词根/词基", "suffix": "后缀",
              "combining_form": "组合形式", "linker": "连接元", "residue": "残留", "whole": "整词"}
REL_LABEL = {"derivative": "派生", "word_family": "同族", "synonym": "近义", "antonym": "反义",
             "hypernym": "上位", "hyponym": "下位", "cognate": "同源", "confusable": "易混",
             "inflection": "屈折"}


def connect():
    if not os.path.exists(DB):
        sys.exit(f"找不到 {DB}，先运行 python build_db.py")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def conf_bar(c):
    n = max(0, min(10, round(c * 10)))
    return "▇" * n + "·" * (10 - n) + f" {c:.2f}"


def show_word(con, lemma):
    w = con.execute("SELECT * FROM words WHERE lemma=?", (lemma,)).fetchone()
    if not w:
        rows = con.execute("SELECT lemma FROM words WHERE lemma_norm LIKE ? LIMIT 5",
                           (lemma.lower() + "%",)).fetchall()
        if rows:
            print(f"没有 {lemma!r}，你是不是要找：" + "、".join(r[0] for r in rows))
        else:
            print(f"词库中没有 {lemma!r}")
        return

    freq = con.execute("SELECT * FROM frequencies WHERE word_id=?", (w["id"],)).fetchone()
    exams = [r["exam_name"] for r in con.execute(
        "SELECT exam_name FROM exam_word_tags WHERE word_id=? ORDER BY id", (w["id"],))]
    defs = con.execute("SELECT * FROM definitions WHERE word_id=? ORDER BY lang, sense_no",
                       (w["id"],)).fetchall()

    print(f"\n{w['lemma']}   {w['ipa'] or ''}   {w['pos'] or ''}   {w['id']}")
    print("─" * 66)
    for d in defs:
        tag = "英" if d["lang"] == "en" else "中" if d["lang"].startswith("zh") else d["lang"]
        print(f"  [{tag}] {d['definition']}")
        if d["example"]:
            print(f"       {d['example']}   {d['example_translation'] or ''}")
    meta = []
    if freq and freq["rank"]:
        meta.append(f"词频 #{freq['rank']}")
    if freq and freq["collins"]:
        meta.append(f"柯林斯 {freq['collins']}★")
    if freq and freq["oxford"]:
        meta.append("牛津核心")
    if exams:
        meta.append("考试 " + "/".join(exams))
    if meta:
        print("  " + " · ".join(meta))

    analyses = con.execute(
        "SELECT * FROM word_analyses WHERE word_id=? ORDER BY is_primary DESC, display_rank",
        (w["id"],)).fetchall()
    if not analyses:
        print("\n拆解路径：暂无（诚实留空，不硬拆）")
    else:
        print(f"\n拆解路径（{len(analyses)} 条，每条都带证据）")
        for i, a in enumerate(analyses, 1):
            star = "★" if a["is_primary"] else " "
            print(f" {star}{i}. [{TYPE_LABEL.get(a['analysis_type'], a['analysis_type'])}] "
                  f"{a['segmentation']}")
            print(f"     置信 {conf_bar(a['confidence'])}   {STATUS_LABEL.get(a['review_status'])}"
                  f"   {a['source_id'] or ''}")
            for p in con.execute("SELECT * FROM analysis_parts WHERE analysis_id=?"
                                 " ORDER BY part_index", (a["id"],)):
                span = (f"[{p['start_offset']},{p['end_offset']})"
                        if p["is_surface_aligned"] else "  —  ")
                mor = p["morpheme_id"] or "（无对应词元）"
                gloss = (p["gloss_zh"] or "")[:14]
                print(f"       {p['surface_form']:<12}{span:<10}"
                      f"{ROLE_LABEL.get(p['role'], p['role']):<8}{gloss:<16}{mor}")
            print(f"     依据：{a['evidence_note']}")

    rels = con.execute(
        "SELECT r.relation_type, r.shared_morpheme_id, r.strength, w2.lemma, w2.id,"
        "       f.rank FROM word_relations r"
        " JOIN words w2 ON w2.id = CASE WHEN r.source_word_id=? THEN r.target_word_id"
        "                              ELSE r.source_word_id END"
        " LEFT JOIN frequencies f ON f.word_id = w2.id"
        " WHERE r.source_word_id=? OR r.target_word_id=?"
        " ORDER BY r.relation_type, f.rank", (w["id"], w["id"], w["id"])).fetchall()
    if rels:
        print("\n关联")
        cur, first = None, True
        for r in rels:
            if r["relation_type"] != cur:
                cur = r["relation_type"]
                via = f"（经 {r['shared_morpheme_id']}）" if r["shared_morpheme_id"] else ""
                print(("  " if first else "\n  ") + f"{REL_LABEL.get(cur, cur)}{via}：", end="")
                first = False
            else:
                print("、", end="")
            print(f"{r['lemma']}" + (f"({r['rank']})" if r["rank"] else ""), end="")
        print()

    forms = [r["form"] for r in con.execute(
        "SELECT form FROM word_forms WHERE word_id=? LIMIT 8", (w["id"],))]
    if forms:
        print("  词形：" + "、".join(forms))


def show_morpheme(con, form):
    key = form.strip().lower().strip("-")
    rows = con.execute("SELECT * FROM morphemes WHERE form_norm=? ORDER BY sense_no",
                       (key,)).fetchall()
    hit = None
    if not rows:                                  # 输入的是变体形，先归一到规范形
        hit = con.execute("SELECT v.*, m.form_norm AS canon_norm, m.morpheme_type AS canon_type"
                          " FROM morpheme_variants v"
                          " JOIN morphemes m ON m.id = v.morpheme_id"
                          " WHERE v.variant_norm=? ORDER BY v.is_canonical DESC LIMIT 1",
                          (key,)).fetchone()
        if hit:
            rows = con.execute("SELECT * FROM morphemes WHERE form_norm=? ORDER BY sense_no",
                               (hit["canon_norm"],)).fetchall()
    if not rows:
        print(f"词库中没有词元 {form!r}")
        return

    if hit:                                       # 按变体查时，只看该变体所属的词元类型
        typed = [r for r in rows if r["morpheme_type"] == hit["canon_type"]]
        rows = typed or rows
    canon = rows[0]["canonical_form"]
    head = f"\n词元 {canon}   —— {len(rows)} 个义项"
    if hit:
        head += f"（你输入的 {form} 是它的变体：{hit['condition_note']}）"
    print(head)
    print("─" * 66)

    for m in rows:
        if m["sense_no"] == 0:
            label = "[义项未定] 形态匹配，尚未判定是哪个义项"
        else:
            label = f"[义项 {m['sense_no']}] {m['sense_label'] or ''}"
        print(f"\n  {m['id']}  {ROLE_LABEL.get(m['morpheme_type'], m['morpheme_type'])}   {label}")
        tag = "形态释义（未分义项，仅供参考）" if m["sense_no"] == 0 else "释义"
        print(f"    {tag}：{m['gloss_zh'] or '待补'}   {m['gloss_en'] or ''}")
        origin = " / ".join(x for x in (m["origin_lang"], m["origin_etymon"]) if x)
        if origin:
            print(f"    来源：{origin}")
        vs = con.execute("SELECT * FROM morpheme_variants WHERE morpheme_id=?"
                         " ORDER BY is_canonical DESC, variant_norm", (m["id"],)).fetchall()
        if vs:
            print("    变体：" + " · ".join(
                f"{v['variant_form']}" + (f"（{v['condition_note']}）" if v["condition_note"] else "")
                for v in vs))
        ws = con.execute(
            "SELECT w.lemma, w.id, f.rank, group_concat(DISTINCT p.surface_form) AS surfaces"
            " FROM analysis_parts p JOIN word_analyses a ON a.id = p.analysis_id"
            " JOIN words w ON w.id = a.word_id LEFT JOIN frequencies f ON f.word_id = w.id"
            " WHERE p.morpheme_id=? GROUP BY w.id ORDER BY ifnull(f.rank, 999999) LIMIT 40",
            (m["id"],)).fetchall()
        if ws:
            print(f"    关联词（{len(ws)} 个，按词频）：")
            line = "      "
            for x in ws:
                piece = f"{x['lemma']}({x['rank'] or '-'})"
                if len(line) + len(piece) > 78:
                    print(line)
                    line = "      "
                line += piece + "  "
            print(line)
        else:
            print("    关联词：暂无（该义项还没有词条挂上来）")


def search(con, q):
    q = q.strip()
    print(f"\n检索 {q!r}")
    rows = []
    if len(q) >= 3:
        try:
            rows = con.execute(
                "SELECT w.lemma, w.pos, f.rank, snippet(words_fts,1,'[',']','…',10) AS s"
                " FROM words_fts JOIN words w ON w.lemma = words_fts.lemma"
                " LEFT JOIN frequencies f ON f.word_id = w.id"
                " WHERE words_fts MATCH ? ORDER BY ifnull(f.rank,999999) LIMIT 20",
                (f'"{q}"',)).fetchall()
        except sqlite3.OperationalError:
            rows = []
    if not rows:
        rows = con.execute(
            "SELECT w.lemma, w.pos, f.rank, d.definition AS s FROM words w"
            " LEFT JOIN frequencies f ON f.word_id = w.id"
            " LEFT JOIN definitions d ON d.word_id = w.id AND d.lang='zh-Hans' AND d.sense_no=1"
            " WHERE w.lemma LIKE ? OR d.definition LIKE ?"
            " ORDER BY ifnull(f.rank,999999) LIMIT 20",
            (f"%{q}%", f"%{q}%")).fetchall()
    if not rows:
        print("  无结果")
        return
    for r in rows:
        print(f"  {r['lemma']:<18}{r['pos'] or '':<8}{str(r['rank'] or '-'):<8}{(r['s'] or '')[:46]}")


def stats(con):
    cur = con.execute("SELECT * FROM v_quality_panel")
    panel = dict(zip([d[0] for d in cur.description], cur.fetchone()))
    print("\n质量面板")
    print("─" * 66)
    for k, v in panel.items():
        print(f"  {k:<28}{v:>10,}")
    print("\n  体积：%.2f MB" % (os.path.getsize(DB) / 1048576))
    print("\n  未拆解最多的前缀（说明规则覆盖不到的地方）：")
    for r in con.execute(
            "SELECT m.canonical_form, COUNT(*) n FROM analysis_parts p"
            " JOIN morphemes m ON m.id=p.morpheme_id"
            " WHERE m.sense_no=0 GROUP BY m.id ORDER BY n DESC LIMIT 5"):
        print(f"    {r[0]:<12}{r[1]:>6} 段")


def main():
    ap = argparse.ArgumentParser(add_help=True, description="端侧词库查询演示")
    ap.add_argument("word", nargs="?", help="词条，如 impossible")
    ap.add_argument("-m", "--morpheme", help="词元反查，如 in- / mit")
    ap.add_argument("-s", "--search", help="检索词条或释义")
    ap.add_argument("--stats", action="store_true", help="质量面板")
    args = ap.parse_args()
    con = connect()
    if args.stats:
        stats(con)
    elif args.morpheme:
        show_morpheme(con, args.morpheme)
    elif args.search:
        search(con, args.search)
    elif args.word:
        show_word(con, args.word.lower())
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
