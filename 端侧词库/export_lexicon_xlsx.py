# -*- coding: utf-8 -*-
"""把词库主要数据按词（word_id）汇总成一张 Excel 表。

一个词一行，列覆盖：基本信息 / 词频 / 释义 / 考试标签 / 词形 / 切分 /
审计 / 讲解 / 权威分析 / 关联词。默认按词频序（word_id）排列。
"""
import collections
import json
import os
import sqlite3

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "out", "lexicon.db")
SPLIT = os.path.join(HERE, "out", "split.db")
OUT = os.path.join(HERE, "out", "词库总表.xlsx")


def group(rows, key=0):
    d = collections.defaultdict(list)
    for r in rows:
        d[r[key]].append(r[1:] if key == 0 else r)
    return d


def jload(s, default):
    try:
        return json.loads(s) if s else default
    except (ValueError, TypeError):
        return default


def join_defs(items):
    out = []
    for sense_no, pos, definition, example in items:
        if not definition:
            continue
        head = "%s" % definition
        if pos:
            head = "[%s] %s" % (pos, head)
        out.append("%s. %s" % (sense_no or len(out) + 1, head))
        if example:
            out.append("   例: %s" % " ".join(str(example).split()))
    return " | ".join(out[:8]) + (" | …" if len(out) > 8 else "")


def main():
    lx = sqlite3.connect(LEX)
    sp = sqlite3.connect(SPLIT)

    words = list(lx.execute(
        "select id,lemma,lemma_norm,pos,ipa,syllables,hyphenation,is_compound,note from words order by id"))
    freq = {r[0]: r[1:] for r in lx.execute(
        "select word_id,rank,cefr,grade_band,collins,oxford,zipf,per_million,corpus from frequencies")}
    defs = group(lx.execute(
        "select word_id,sense_no,pos,definition,example from definitions order by word_id,sense_no,id"))
    exams = collections.defaultdict(list)
    for wid, name in lx.execute(
            "select distinct word_id,exam_name from exam_word_tags order by word_id,exam_name"):
        exams[wid].append(name)
    forms = group(lx.execute("select word_id,form,form_type from word_forms order by word_id,id"))
    rels = collections.defaultdict(list)
    for wid, target in lx.execute(
            "select r.source_word_id,w.lemma from word_relations r "
            "left join words w on w.id=r.target_word_id order by r.source_word_id,r.strength desc"):
        rels[wid].append(target)

    audit = {r[0]: r[1:] for r in lx.execute(
        "select word_id,script_seg,audit_seg,verdict,reason,principles from word_audit")}
    expl = {r[0]: r[1:] for r in lx.execute(
        "select word_id,kind,parts_json,synthesis,extensions,narrative from word_explanation")}

    # 权威分析：每个词取一条，来源优先级 LLM_AUDIT > MANUAL > RULE > 其他
    pri = {"SRC:LLM_AUDIT": 0, "SRC:MANUAL": 1, "SRC:RULE": 2}
    an = {}
    for wid, segmentation, source, conf in lx.execute(
            "select word_id,segmentation,source_id,confidence from word_analyses "
            "where is_primary=1 and analysis_type in ('synchronic','whole') "
            "order by word_id,is_primary desc,display_rank,id"):
        rank = pri.get(source, 3)
        if wid not in an or rank < an[wid][0]:
            an[wid] = (rank, segmentation, source, conf)

    sp_rows = {r[0]: r[1:] for r in sp.execute(
        "select word_id,method,n_parts,segmentation,confidence,status,reason,needs_review,rule_seq,id "
        "from word_split")}
    parts = group(sp.execute(
        "select split_id,part_index,surface,gloss_zh,role,morpheme_id from split_part order by split_id,part_index"))

    HEAD = ["word_id", "单词", "词性", "音标", "音节", "词频排名", "学段", "CEFR",
            "柯林斯星级", "牛津3000", "中文释义与例句", "考试标签", "词形变化",
            "切分方式", "脚本切分", "段数", "置信度", "切分词元（脚本）",
            "审计判定", "原切分", "审计切分", "审计理由", "讲解类型", "讲解词元",
            "合成义", "引申义", "讲解文本", "权威分析", "分析来源", "关联词"]

    wb = Workbook()
    ws = wb.active
    ws.title = "词库总表"
    ws.append(HEAD)

    for w in words:
        wid, lemma, norm, pos, ipa, syl, hyph, comp, note = w
        f = freq.get(wid, (None,) * 8)
        f_rank, cefr, band, collins, oxford, zipf, pm, corpus = f
        s = sp_rows.get(wid)
        if s:
            method, n_parts, seg, conf, status, reason, needs, rule_seq, sid = s
            seg_parts = " + ".join(
                "%s(%s)" % (surface, gloss or "")
                for _, surface, gloss, role, mid in parts.get(sid, []))
        else:
            method = n_parts = seg = conf = status = reason = rule_seq = None
            needs, seg_parts = None, ""
        a = audit.get(wid)
        if a:
            old_seg, new_seg, verdict, a_reason, principles = a
        else:
            old_seg = new_seg = verdict = a_reason = principles = ""
        e = expl.get(wid)
        if e:
            kind, parts_json, syn, exts, narrative = e
            pstr = "；".join("%s=%s" % (p.get("s", ""), p.get("g", ""))
                            for p in jload(parts_json, []))
            extstr = "、".join(jload(exts, []))
        else:
            kind = syn = extstr = narrative = pstr = ""
        aa = an.get(wid)
        a_seg, a_src = (aa[1], aa[2]) if aa else ("", "")
        frm = "、".join("%s(%s)" % (x[0], x[1] or "") for x in forms.get(wid, []))
        rel = list(dict.fromkeys(x for x in rels.get(wid, []) if x))
        ws.append([
            wid, lemma, pos or "", ipa or "", syl,
            f_rank, band or "", cefr or "", collins, oxford,
            join_defs(defs.get(wid, [])), "、".join(exams.get(wid, [])), frm,
            method or "", seg or "", n_parts, conf, seg_parts,
            verdict, old_seg, new_seg, a_reason, kind, pstr,
            syn or "", extstr, narrative or "",
            a_seg, a_src, "、".join(rel[:12]) + ("…" if len(rel) > 12 else ""),
        ])

    # 样式：表头 + 冻结 + 筛选 + 列宽
    head_fill = PatternFill("solid", fgColor="DDEBF7")
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(HEAD)), ws.max_row)
    sample = list(ws.iter_rows(min_row=2, max_row=min(ws.max_row, 800), values_only=True))
    for i in range(len(HEAD)):
        w = max([len(str(HEAD[i]))] + [len(str(r[i])) if r[i] is not None else 0 for r in sample])
        ws.column_dimensions[get_column_letter(i + 1)].width = min(max(w + 2, 8), 55)
    for col in (1, 2, 6, 9, 10, 16):
        for row in ws.iter_rows(min_row=2, min_col=col, max_col=col):
            row[0].alignment = Alignment(horizontal="left" if col in (1, 2) else "center")

    wb.save(OUT)
    print("导出完成：%s" % OUT)
    print("词数 %d，列数 %d" % (len(words), len(HEAD)))
    print("审计词 %d，讲解词 %d，权威分析 %d" % (len(audit), len(expl), len(an)))
    lx.close(); sp.close()


if __name__ == "__main__":
    main()
