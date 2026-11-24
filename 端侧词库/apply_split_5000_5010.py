# -*- coding: utf-8 -*-
"""把词频 5000-5010 的 6 词拆分结果回写词库。

来源：out/batch_5000_5010_a.json / _b.json（两名代理按 v3.2 拆分 + 主理人验收）
落库：
  split.db  :: word_split / split_part
  lexicon.db :: word_audit / word_explanation / word_analyses / analysis_parts
编号：rule_seq = word_id 的数字部分（5134..5139），避开前 100 词的 1..100。
幂等：重跑前先清掉这 6 词的审计/讲解/分析行。
"""
import json
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(HERE, "out", "split.db")
LX = os.path.join(HERE, "out", "lexicon.db")

# 词 -> 本会话 verdict / 原则 / 切分段（morpheme_id 缺库则为 None，置 is_variant 标注）
CONF = {
    "authentic": dict(
        verdict="fix", principles="0,1,2,3,4",
        seg="aut- + hent + -ic",
        parts=[("aut", "MIN:prefix:auto", "prefix", 1, "autos 结合式，o 脱落", 0, 3, "自己"),
               ("hent", None, "root", 0, "", 3, 7, "做者"),
               ("ic", "MIN:suffix:ic", "suffix", 0, "", 7, 9, "…的")]),
    "tenure": dict(
        verdict="fix", principles="0,1,2,3,4",
        seg="ten + -ure",
        parts=[("ten", "MIN:free_base:ten", "free_base", 0, "", 0, 3, "持有"),
               ("ure", "MIN:suffix:ure", "suffix", 0, "", 3, 6, "…的行为")]),
    "dome": dict(
        verdict="fix", principles="0,2,4",
        seg="dom(房屋) + 不发音-e",
        parts=[("dome", None, "whole", 0, "", 0, 4, "房屋；屋顶")], whole=True),
    "editorial": dict(
        verdict="fix", principles="0,1,2,3,4",
        seg="edit + -or + -ial",
        parts=[("edit", "MIN:free_base:edit", "free_base", 0, "", 0, 4, "编辑"),
               ("or", "MIN:suffix:or", "suffix", 0, "", 4, 6, "…的人"),
               ("ial", "MIN:suffix:ial", "suffix", 0, "", 6, 9, "与…有关的")]),
    "locker": dict(
        verdict="pass", principles="0,2,3,4",
        seg="lock + -er", parts=[]),
    "surroundings": dict(
        verdict="whole", principles="0,1,2,4",
        seg="surroundings",
        parts=[("surroundings", None, "whole", 0, "", 0, 12, "周围的事物；环境")], whole=True),
}

ROLE_MAP = {"free_base": "root", "prefix": "prefix", "suffix": "suffix",
            "root": "root", "whole": "whole", "combining_form": "combining_form",
            "stem": "root"}


def min_to_m_id(mid, role):
    if not mid or not mid.startswith("MIN:"):
        return None
    bits = mid.split(":", 2)
    mrole = bits[1] if len(bits) > 2 else role
    form = bits[2] if len(bits) > 2 else bits[1]
    for r in (mrole, "free_base", "root", "suffix", "prefix"):
        cand = "M:%s:%s:0" % (r, form)
        if lx.execute("select 1 from morphemes where id=?", (cand,)).fetchone():
            return cand
    return None


def main():
    global lx
    rows = []
    for f in ("out/batch_5000_5010_a.json", "out/batch_5000_5010_b.json"):
        rows += json.load(open(os.path.join(HERE, f), encoding="utf-8"))
    assert len(rows) == 6
    sp = sqlite3.connect(SP)
    lx = sqlite3.connect(LX)

    wids = {}
    for x in rows:
        r = sp.execute("select word_id,id,segmentation from word_split where lemma=?", (x["word"],)).fetchone()
        assert r, x["word"]
        wids[x["word"]] = (r[0], r[1], r[2])

    # 幂等清理
    for wid, _, _ in wids.values():
        lx.execute("delete from word_audit where word_id=?", (wid,))
        lx.execute("delete from word_explanation where word_id=?", (wid,))
        # 外键级联默认未开启，必须显式先删子表，否则重跑撞 ux(analysis_id,part_index)
        lx.execute("""delete from analysis_parts where analysis_id in
                      (select id from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT')""", (wid,))
        lx.execute("delete from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT'", (wid,))

    for x in rows:
        w = x["word"]
        wid, sid, script_seg = wids[w]
        seq = int(wid[1:])                       # W005134 -> 5134
        c = CONF[w]
        verdict = c["verdict"]
        seg = c["seg"]
        reason = x["reason"]

        # 1) 审计表
        lx.execute("""insert into word_audit
            (rule_seq,word_id,lemma,script_seg,audit_seg,verdict,reason,principles,auditor,audited_at)
            values(?,?,?,?,?,?,?,?,'llm-hunyuan',datetime('now'))""",
            (seq, wid, w, script_seg, seg, verdict, reason, c["principles"]))

        # 2) 讲解表（v2 两档）
        kind = x["kind"]
        parts = x["parts"]
        syn = x["synthesis"]
        exts = x["extensions"]
        narrative = syn if kind == "whole" else x["narrative"]
        assert len(narrative) <= 30, (w, len(narrative), narrative)
        lx.execute("""insert or replace into word_explanation
            (word_id,lemma,rule_seq,basic_meaning,derivation,narrative,generation,created_at,
             kind,parts_json,synthesis,extensions)
            values(?,?,?,?,?,?,'llm-hunyuan',datetime('now'),?,?,?,?)""",
            (wid, w, seq, syn, "；".join(exts), narrative,
             kind, json.dumps(parts, ensure_ascii=False), syn, json.dumps(exts, ensure_ascii=False)))

        # 3) 切分表：fix 才改；pass 保持脚本切分；whole 整词
        if verdict == "fix":
            method = "rule" if not c.get("whole") else "whole"
            n = len(c["parts"]) if not c.get("whole") else 1
            sp.execute("""update word_split set method=?,n_parts=?,segmentation=?,confidence=?,
                          status='ok',reason=?,needs_review=0 where id=?""",
                       (method, n, seg, 0.92, "v3.2 词源审计：" + reason[:180], sid))
            sp.execute("delete from split_part where split_id=?", (sid,))
            for i, (surface, mid, role, isv, orth, a, b, zh) in enumerate(c["parts"]):
                gloss = zh
                if mid:
                    g = sp.execute("select gloss_zh from min_morpheme_v03 where id=?", (mid,)).fetchone()
                    if g and g[0]:
                        gloss = g[0]
                sp.execute("""insert into split_part
                    (split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                    values(?,?,?,?,?,?,?,?,?,?)""",
                    (sid, i, surface, mid, role, isv, orth, gloss, a, b))

        # 4) 权威分析
        lx.execute("""update word_analyses set is_primary=0,is_type_primary=0
                      where word_id=? and source_id='SRC:RULE' and analysis_type='synchronic'""", (wid,))
        atype = "whole" if c.get("whole") or verdict == "whole" else "synchronic"
        cur = lx.execute("""insert into word_analyses
            (word_id,analysis_type,surface,segmentation,source_id,confidence,evidence_note,
             is_primary,is_type_primary,display_rank,review_status,method,model_version,reviewer,reviewed_at,created_at)
            values(?,?,?,?,'SRC:LLM_AUDIT',0.95,?,1,1,5,'human_verified','model','v3.2-split','llm-hunyuan',datetime('now'),datetime('now'))""",
            (wid, atype, w, seg, "v3.2 词源拆分：%s；%s" % (verdict, x["status"])))
        aid = cur.lastrowid
        if verdict == "fix":
            for i, (surface, mid, role, isv, orth, a, b, zh) in enumerate(c["parts"]):
                lx.execute("""insert into analysis_parts
                    (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                     start_offset,end_offset,gloss_zh,is_residue,note)
                    values(?,?,?,?,?,1,?,?,?,0,?)""",
                    (aid, i, min_to_m_id(mid, role), surface, ROLE_MAP.get(role, "root"),
                     a, b, zh, orth or None))
        else:
            lx.execute("""insert into analysis_parts
                (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                 start_offset,end_offset,gloss_zh,is_residue,note)
                values(?,0,NULL,?,'whole',1,0,?,?,0,?)""",
                (aid, w, len(w), syn, x["status"]))

    sp.commit(); lx.commit()
    print("回写完成：6 词")
    for x in rows:
        w = x["word"]
        print("  %-14s %-4s %-6s %s" % (w, CONF[w]["verdict"], x["kind"], CONF[w]["seg"]))
    sp.close(); lx.close()


if __name__ == "__main__":
    for p in (SP, LX):
        dst = p + ".bak.split5000"
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    main()
