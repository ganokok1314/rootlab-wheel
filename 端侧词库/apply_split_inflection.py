# -*- coding: utf-8 -*-
"""v3.3 屈折/派生后缀四词入库：freezing / sitting / sitted / locker。

- freezing / sitting：脚本切分已符合 v3.3（freez+-ing、sitt+-ing），补审计+讲解+权威分析
- sitted：不在词库，新增 words + word_split 行，再补审计+讲解+权威分析
- locker：上一批已入库且切分符合 v3.3（lock+-er），不重复写
"""
import json
import os
import shutil
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(HERE, "out", "split.db")
LX = os.path.join(HERE, "out", "lexicon.db")

# 词 -> 切分 / 讲解 / 词源理由
DATA = {
    "freezing": dict(
        wid="W006030", seq=6030, old="freeze + -ing", seg="freez + -ing",
        parts=[("freez", "MIN:free_base:freeze", "free_base", 0, 5, "冻结"),
               ("ing", "MIN:suffix:ing", "suffix", 5, 9, "正在…的")],
        kind="split", gloss=["冻结"], syn="正在冻结", exts=["冰冻的", "凝固的"],
        narrative="冻结＋正在…的→正在冻结；冰冻、凝固",
        reason="v3.3：freeze(古英语 freosan 冻结) + -ing(古英语 -ende 现在分词/形容词尾)。词尾不发音 -e 脱落，form 写 freez，拼回 freezing 吻合。"),
    "sitting": dict(
        wid="W006031", seq=6031, old="sit + -ing", seg="sitt + -ing",
        parts=[("sitt", "MIN:free_base:sit", "free_base", 0, 4, "坐"),
               ("ing", "MIN:suffix:ing", "suffix", 4, 9, "正在…的")],
        kind="split", gloss=["坐"], syn="正坐着", exts=["就座的", "开会的"],
        narrative="坐＋正在…的→正坐着；就座、开会",
        reason="v3.3：sit(古英语 sittan 坐) + -ing(现在分词/形容词尾)。闭音节辅音双写，form 写 sitt，拼回 sitting 吻合。"),
    "sitted": dict(
        wid="W014684", seq=14684, old="（词库未收）", seg="sitt + -ed",
        parts=[("sitt", "MIN:free_base:sit", "free_base", 0, 4, "坐"),
               ("ed", "MIN:suffix:ed", "suffix", 4, 7, "已…的")],
        kind="split", gloss=["坐"], syn="坐过了", exts=["已就座的"],
        narrative="坐＋已…的→坐过了；已就座",
        reason="v3.3：sit(坐) + -ed(中古英语 -ede 过去式/过去分词)。按规则化构词 sit+-ed 拆，闭音节双写 t，拼回 sitted 吻合；标准英语过去式为 sat，sitted 为规则化形式，此处只就构词结构拆分。",
        new=True),
}

ROLE_MAP = {"free_base": "root", "prefix": "prefix", "suffix": "suffix",
            "root": "root", "whole": "whole"}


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
    sp = sqlite3.connect(SP)
    lx = sqlite3.connect(LX)

    for w, d in DATA.items():
        wid = d["wid"]
        # sitted 首次入库：新增 words + word_split 骨架
        if d.get("new"):
            if not lx.execute("select 1 from words where id=?", (wid,)).fetchone():
                lx.execute("""insert into words
                    (id,lemma,lemma_norm,pos,syllables,is_compound,has_analysis,note,created_at)
                    values(?,?,?,?,?,0,1,?,datetime('now'))""",
                    (wid, w, w, "v.", 2, "v3.3 规则化过去式，词库原未收"))
            if not sp.execute("select 1 from word_split where word_id=?", (wid,)).fetchone():
                sp.execute("""insert into word_split
                    (id,word_id,lemma,method,n_parts,segmentation,confidence,status,reason,needs_review,rule_seq)
                    values((select coalesce(max(id),0)+1 from word_split),?,?,?,?,?,?,?,?,?,?)""",
                    (wid, w, "rule", len(d["parts"]), d["seg"], 0.85, "ok", d["reason"], 0, d["seq"]))
        # 切分表写入
        row = sp.execute("select id from word_split where word_id=?", (wid,)).fetchone()
        assert row, w
        sid = row[0]
        sp.execute("""update word_split set method='rule',n_parts=?,segmentation=?,confidence=0.9,
                      status='ok',reason=?,needs_review=0 where id=?""",
                   (len(d["parts"]), d["seg"], d["reason"], sid))
        sp.execute("delete from split_part where split_id=?", (sid,))
        for i, (surface, mid, role, a, b, zh) in enumerate(d["parts"]):
            g = sp.execute("select gloss_zh from min_morpheme_v03 where id=?", (mid,)).fetchone()
            gloss = g[0] if g and g[0] else zh
            sp.execute("""insert into split_part
                (split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                values(?,?,?,?,?,0,'',?,?,?)""",
                (sid, i, surface, mid, role, gloss, a, b))

        # 幂等清理 lexicon 侧
        lx.execute("delete from word_audit where word_id=?", (wid,))
        lx.execute("delete from word_explanation where word_id=?", (wid,))
        lx.execute("""delete from analysis_parts where analysis_id in
                      (select id from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT')""", (wid,))
        lx.execute("delete from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT'", (wid,))

        # 审计表
        lx.execute("""insert into word_audit
            (rule_seq,word_id,lemma,script_seg,audit_seg,verdict,reason,principles,auditor,audited_at)
            values(?,?,?,?,?,'fix',?,'0,1,2,3,4','llm-hunyuan',datetime('now'))""",
            (d["seq"], wid, w, d["old"], d["seg"], d["reason"]))

        # 讲解表
        assert len(d["narrative"]) <= 30, (w, d["narrative"])
        lx.execute("""insert or replace into word_explanation
            (word_id,lemma,rule_seq,basic_meaning,derivation,narrative,generation,created_at,
             kind,parts_json,synthesis,extensions)
            values(?,?,?,?,?,?,'llm-hunyuan',datetime('now'),?,?,?,?)""",
            (wid, w, d["seq"], d["syn"], "；".join(d["exts"]), d["narrative"],
             d["kind"],
             json.dumps([{"s": s, "g": g} for s, _, _, _, _, g in d["parts"]], ensure_ascii=False),
             d["syn"], json.dumps(d["exts"], ensure_ascii=False)))

        # 权威分析
        lx.execute("""update word_analyses set is_primary=0,is_type_primary=0
                      where word_id=? and source_id='SRC:RULE' and analysis_type='synchronic'""", (wid,))
        cur = lx.execute("""insert into word_analyses
            (word_id,analysis_type,surface,segmentation,source_id,confidence,evidence_note,
             is_primary,is_type_primary,display_rank,review_status,method,model_version,reviewer,reviewed_at,created_at)
            values(?,'synchronic',?,?,'SRC:LLM_AUDIT',0.95,?,1,1,5,'human_verified','model','v3.3-inflection','llm-hunyuan',datetime('now'),datetime('now'))""",
            (wid, w, d["seg"], "v3.3 屈折后缀拆出：" + d["reason"]))
        aid = cur.lastrowid
        for i, (surface, mid, role, a, b, zh) in enumerate(d["parts"]):
            lx.execute("""insert into analysis_parts
                (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                 start_offset,end_offset,gloss_zh,is_residue,note)
                values(?,?,?,?,?,1,?,?,?,0,'v3.3 屈折/派生后缀')""",
                (aid, i, min_to_m_id(mid), surface, ROLE_MAP.get(role, "root"), a, b, zh))
        print("  %-10s %s  %s" % (w, d["seg"], d["narrative"]))

    sp.commit(); lx.commit()
    print("v3.3 屈折后缀 3 词入库完成（locker 上一批已入库，未重复写）")
    sp.close(); lx.close()


if __name__ == "__main__":
    for p in (SP, LX):
        dst = p + ".bak.inflect"
        if not os.path.exists(dst):
            shutil.copy2(p, dst)
    main()
