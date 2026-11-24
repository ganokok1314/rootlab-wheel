# -*- coding: utf-8 -*-
"""词频 5012-5018 十词入库（v3.3 规则）。

来源：out/batch_5012_5018_a.json / _b.json（两名代理拆分 + 主理人验收；sheriff 人工改判整词）
规则：ANALYZED -> verdict=fix（若 script 不同）或 pass；非 ANALYZED -> verdict=whole
讲解：v2 两档。编号 rule_seq = word_id 数字（5140..5149），避开前 100。
"""
import json
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(HERE, "out", "split.db")
LX = os.path.join(HERE, "out", "lexicon.db")

# 通道②词干在 min_morpheme_v03 中的挂接（库里没有就 None，靠 surface+gloss 保留）
MID = {
    "follow": "MIN:free_base:follow", "er": "MIN:suffix:er",
    "faith": "MIN:free_base:faith", "ful": "MIN:suffix:ful",
    "spect": "MIN:root:spect", "acle": None,
    "re": "MIN:prefix:re", "ive": "MIN:suffix:ive",
    "prob": "MIN:root:prob", "able": "MIN:suffix:able",
    "miser": None, "du": None, "al": "MIN:suffix:al",
}
TYPE = {"stem": "free_base", "root": "root", "prefix": "prefix", "suffix": "suffix"}
ROLE = {"stem": "root", "root": "root", "prefix": "prefix", "suffix": "suffix", "whole": "whole"}


def min_to_m_id(mid):
    if not mid or not mid.startswith("MIN:"):
        return None
    b = mid.split(":", 2)
    role, form = b[1], b[2]
    for r in (role, "free_base", "root", "suffix", "prefix"):
        c = "M:%s:%s:0" % (r, form)
        if lx.execute("select 1 from morphemes where id=?", (c,)).fetchone():
            return c
    return None


def main():
    global lx
    rows = []
    for f in ("out/batch_5012_5018_a.json", "out/batch_5012_5018_b.json"):
        rows += json.load(open(os.path.join(HERE, f), encoding="utf-8"))
    assert len(rows) == 10
    sp = sqlite3.connect(SP)
    lx = sqlite3.connect(LX)

    for x in rows:
        w = x["word"]
        r = sp.execute("select word_id,id,segmentation from word_split where lemma=?", (w,)).fetchone()
        assert r, w
        wid, sid, script_seg = r
        seq = int(wid[1:])
        st = x["status"]
        analyzed = (st == "ANALYZED")
        verdict = "whole" if not analyzed else ("pass" if script_seg == x["split"].split("(")[0].strip() else "fix")
        # 统一按『切分串是否等于代理 split 的核心』判断过严；改用：段数/表面一致则 pass，否则 fix
        if analyzed:
            ms = [m["form"].strip("-") for m in x["morphemes"]]
            old = script_seg.replace(" + ", "").replace("-", "")
            verdict = "pass" if "".join(ms) == old or "".join(ms) + "e" == old else "fix"
        # seg 必须由 morphemes 拼出（split 串里第一个词元后就带 '(' 说明，不能 split('(')）
        seg = " + ".join(m["form"] for m in x["morphemes"]) if analyzed else w

        # 幂等清理
        lx.execute("delete from word_audit where word_id=?", (wid,))
        lx.execute("delete from word_explanation where word_id=?", (wid,))
        lx.execute("""delete from analysis_parts where analysis_id in
                      (select id from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT')""", (wid,))
        lx.execute("delete from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT'", (wid,))

        # 1) 审计表
        lx.execute("""insert into word_audit
            (rule_seq,word_id,lemma,script_seg,audit_seg,verdict,reason,principles,auditor,audited_at)
            values(?,?,?,?,?,?,?,'0-4','llm-hunyuan',datetime('now'))""",
            (seq, wid, w, script_seg, seg, verdict, x["reason"]))

        # 2) 讲解表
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

        # 3) 切分表：ANALYZED 写词元；否则整词
        sp.execute("""update word_split set method=?,n_parts=?,segmentation=?,confidence=?,
                      status='ok',reason=?,needs_review=0 where id=?""",
                   ("rule" if analyzed else "whole",
                    len(x["morphemes"]) if analyzed else 1,
                    seg, 0.92 if analyzed else 0.64,
                    "v3.3：" + x["reason"][:180], sid))
        sp.execute("delete from split_part where split_id=?", (sid,))
        if analyzed:
            pos = 0
            for i, m in enumerate(x["morphemes"]):
                form = m["form"].strip("-")
                surface = form
                # 词尾不发音 -e 脱落：freez / 双写 sitt 已在 form 里体现
                a, b = pos, pos + len(surface)
                pos = b
                mid = MID.get(form)
                role = TYPE.get(m["type"], "root")
                zh = m["meaning"].split("（")[0].split("，")[0]
                g = sp.execute("select gloss_zh from min_morpheme_v03 where id=?", (mid,)).fetchone() if mid else None
                sp.execute("""insert into split_part
                    (split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                    values(?,?,?,?,?,0,'',?,?,?)""",
                    (sid, i, surface, mid, role, g[0] if g and g[0] else zh, a, b))
        else:
            sp.execute("""insert into split_part
                (split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                values(?,0,?,NULL,'whole',0,'',?,0,?)""",
                (sid, w, syn, len(w)))

        # 4) 权威分析
        lx.execute("""update word_analyses set is_primary=0,is_type_primary=0
                      where word_id=? and source_id='SRC:RULE' and analysis_type='synchronic'""", (wid,))
        cur = lx.execute("""insert into word_analyses
            (word_id,analysis_type,surface,segmentation,source_id,confidence,evidence_note,
             is_primary,is_type_primary,display_rank,review_status,method,model_version,reviewer,reviewed_at,created_at)
            values(?,'synchronic',?,?,'SRC:LLM_AUDIT',0.95,?,1,1,5,'human_verified','model','v3.3-split','llm-hunyuan',datetime('now'),datetime('now'))""",
            (wid, w, seg, "v3.3 词源拆分：" + x["reason"][:200]))
        aid = cur.lastrowid
        if analyzed:
            pos = 0
            for i, m in enumerate(x["morphemes"]):
                form = m["form"].strip("-")
                a, b = pos, pos + len(form); pos = b
                zh = m["meaning"].split("（")[0].split("，")[0]
                lx.execute("""insert into analysis_parts
                    (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                     start_offset,end_offset,gloss_zh,is_residue,note)
                    values(?,?,?,?,?,1,?,?,?,0,?)""",
                    (aid, i, min_to_m_id(MID.get(form)), form, ROLE.get(m["type"], "root"), a, b, zh, None))
        else:
            lx.execute("""insert into analysis_parts
                (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                 start_offset,end_offset,gloss_zh,is_residue,note)
                values(?,0,NULL,?,'whole',1,0,?,?,0,?)""",
                (aid, w, len(w), syn, x["status"]))
        print("  %-12s %-6s %-28s %s" % (w, verdict, seg, narrative))

    sp.commit(); lx.commit()
    print("5012-5018 十词入库完成")
    sp.close(); lx.close()


if __name__ == "__main__":
    for p in (SP, LX):
        dst = p + ".bak.split5012"
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    main()
