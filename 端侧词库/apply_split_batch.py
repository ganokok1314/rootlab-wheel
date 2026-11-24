# -*- coding: utf-8 -*-
"""通用批量入库：把一个 dispatch 目录下所有 result_N.json 写入 lexicon.db / split.db。

用法：
  python apply_split_batch.py out/dispatch200 5     # 200 词（5 组）
  python apply_split_batch.py out/dispatch500 13    # 500 词（13 组）

规则：
 - ANALYZED -> verdict=pass/fix（按切分串比对），写词元；否则 verdict=whole，整词保留。
 - rule_gap 词按非 ANALYZED 处理（不硬拆），rule_gap 内容写进审计 reason 尾部。
 - 讲解：用户要求「暂不加讲解」——word_explanation 仅写 basic_meaning(=synthesis) 与
   narrative(=合成义或基本义，<30字)，不生成引申讲解；kind 照 status。
 - 编号 rule_seq = word_id 数字，避开前 100。
 - 幂等：按词先删旧 word_audit / word_explanation / SRC:LLM_AUDIT 分析。
"""
import glob
import json
import os
import re
import shutil
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(HERE, "out", "split.db")
LX = os.path.join(HERE, "out", "lexicon.db")

ROLE = {"stem": "root", "root": "root", "prefix": "prefix", "suffix": "suffix", "whole": "whole"}
MTYPE = {"stem": "free_base", "root": "root", "prefix": "prefix", "suffix": "suffix"}

# 验收修正：form 取实际拼写（三重门槛第①条）。键=词，值=按 morphemes 顺序的实际 form。
# table_form / meaning / reason 保留代理原文，仅覆盖 surface form，保证拼回吻合。
FORM_FIX = {
    "gambling": ["gambl", "ing"],
    "prosecute": ["pro", "secut", "e"],
    "integral": ["in", "tegr", "al"],  # in-+tegr(触)+-al；tegr 为实际拼写（integr=in+tegr）
    "differentiate": ["dif", "fer", "ent", "iate"],
    "pesticide": ["pest", "icide"],  # 连接元音 i 并入后缀 form；table_form 仍为 cide
    "upcoming": ["up-", "com", "-ing"],  # come 词尾不发音 -e 脱落
    "assassination": ["assassin", "at", "ion"],  # -ate 词尾 -e 脱落，at+ion=ation
    "ironic": ["iron", "ic"],  # irony 的 y→i
    "formulation": ["form", "ul", "at", "ion"],  # -ate 去 e
    "disciplinary": ["disciplin", "ary"],  # discipline 去 e
    "angrily": ["angri", "ly"],  # angry 的 y→i
    "accused": ["accus", "ed"],  # accuse 去 e
    "settler": ["settl", "er"],  # settle 去 e
    "realization": ["real", "iz", "ation"],  # -ize 去 e + -ation
    "collision": ["col", "lis", "ion"],  # laed 变体 lis + -ion
    "agreed": ["agre", "ed"],  # agree 去 e
    "packaging": ["pack", "ag", "ing"],  # -age 的 e 脱落，pack+ag+ing=packaging
}


def norm(s):
    return (s or "").strip().lower().lstrip("-")


def load_group(path):
    """word(lower)->word_id"""
    d = {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"\s*\d+\.\s+(\S+)\s*\|\s*(W\d+)", line)
        if m:
            d[m.group(1).lower()] = m.group(2)
    return d


class MAp:
    """form -> min_morpheme id，动态查表 + 常见同化形态兜底"""

    def __init__(self, sp):
        self.rows = list(sp.execute(
            "select id,form,canonical,mtype,gloss_zh,variants from min_morpheme_v03"))
        self.by_form = {}
        for r in self.rows:
            mid, form, canonical, mtype, gloss, variants = r
            self.by_form.setdefault(norm(form), mid)
            if canonical:
                self.by_form.setdefault(norm(canonical), mid)
            if variants:
                for v in re.split(r"[,，;；/|]", variants):
                    v = norm(v)
                    if v:
                        self.by_form.setdefault(v, mid)
        # lexicon morphemes 也建一份（id 形如 M:root:xxx:0）
        lx = sqlite3.connect(LX)
        self.mid_by_canonical = {}
        for cid, cf, mt in lx.execute("select id,canonical_form,morpheme_type from morphemes"):
            self.mid_by_canonical.setdefault(norm(cf), cid)
        lx.close()

    def resolve(self, m):
        f = norm(m.get("form"))
        tf = norm(m.get("table_form")) or f
        for key in (tf, f):
            if key in self.by_form:
                return self.by_form[key]
        # 常见后缀/前缀词典词干：尝试 lexicon morphemes
        for key in (tf, f):
            if key in self.mid_by_canonical:
                return self.mid_by_canonical[key]
        return None


def main():
    dispatch = sys.argv[1]
    ngroup = int(sys.argv[2])
    rows = []
    wid_map = {}
    for i in range(1, ngroup + 1):
        gf = os.path.join(HERE, dispatch, "group_%d.txt" % i)
        rf = os.path.join(HERE, dispatch, "result_%d.json" % i)
        wid_map.update(load_group(gf))
        data = json.load(open(rf, encoding="utf-8"))
        rows.extend(data)
    print("读入结果", len(rows), "词，来自", ngroup, "组")

    sp = sqlite3.connect(SP)
    lx = sqlite3.connect(LX)
    ma = MAp(sp)

    # 备份
    for p in (SP, LX):
        dst = p + ".bak.batch"
        if not os.path.exists(dst):
            shutil.copy2(p, dst)

    n_pass = n_fix = n_whole = 0
    rule_gaps = []
    for x in rows:
        w = str(x["word"]).lower()
        wid = wid_map.get(w)
        r = sp.execute("select id,segmentation from word_split where word_id=?", (wid,)).fetchone()
        assert r and wid, "未找到词 %s (%s)" % (w, wid)
        sid, script_seg = r
        seq = int(wid[1:])
        st = x["status"]
        has_gap = bool(x.get("rule_gap"))  # 仅非空 rule_gap 才算 gap（代理可能写 null）
        analyzed = (st == "ANALYZED") and not has_gap
        if has_gap:
            rule_gaps.append((w, x["rule_gap"]))

        reason = x["reason"]
        if has_gap:
            rg = x["rule_gap"]
            reason += " ｜rule_gap：%s；建议：%s" % (
                rg.get("why_cannot_split", ""), rg.get("suggestion", ""))

        ms = x.get("morphemes", []) if analyzed else []
        # 验收修正：form 取实际拼写（三重门槛第①条）。只覆盖 form，保留 table_form/meaning/reason。
        if w in FORM_FIX and analyzed:
            fix_forms = FORM_FIX[w]
            if len(fix_forms) == len(ms):
                for m, nf in zip(ms, fix_forms):
                    m["form"] = nf
            else:
                print("  警告 %s FORM_FIX 长度 %d != morphemes %d，跳过" % (w, len(fix_forms), len(ms)))
        # seg 由 morphemes 拼出，拼回时 form 保留实际拼写（freez/sitt 等变形）
        seg = " + ".join(m["form"] for m in ms) if analyzed else w

        # verdict
        if not analyzed:
            verdict = "whole"
            n_whole += 1
        else:
            parts = [norm(m["form"]) for m in ms]
            old = script_seg.replace(" + ", "").replace("-", "")
            joined = "".join(parts)
            verdict = "pass" if (joined == old or joined + "e" == old or
                                 len(joined) >= len(old) - 1 and old.startswith(joined[:len(old) - 1])) else "fix"
            if verdict == "pass":
                n_pass += 1
            else:
                n_fix += 1

        # 幂等清理
        lx.execute("delete from word_audit where word_id=?", (wid,))
        lx.execute("delete from word_explanation where word_id=?", (wid,))
        lx.execute("""delete from analysis_parts where analysis_id in
                      (select id from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT')""", (wid,))
        lx.execute("delete from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT'", (wid,))

        # 1) 审计
        lx.execute("""insert into word_audit
            (rule_seq,word_id,lemma,script_seg,audit_seg,verdict,reason,principles,auditor,audited_at)
            values(?,?,?,?,?,?,?,'0-4','llm-hunyuan',datetime('now'))""",
            (seq, wid, w, script_seg, seg, verdict, reason))

        # 2) 讲解（暂不加引申讲解，仅基本义；<30字）
        syn = str(x.get("gloss_zh", w))[:30]
        narrative = syn
        lx.execute("""insert or replace into word_explanation
            (word_id,lemma,rule_seq,basic_meaning,derivation,narrative,generation,created_at,
             kind,parts_json,synthesis,extensions)
            values(?,?,?,?,?,?,'llm-hunyuan',datetime('now'),?,?,?,?)""",
            (wid, w, seq, syn, "", narrative, "split" if analyzed else "whole",
             "[]", syn, "[]"))

        # 3) 切分表
        sp.execute("""update word_split set method=?,n_parts=?,segmentation=?,confidence=?,
                      status='ok',reason=?,needs_review=0 where id=?""",
                   ("rule" if analyzed else "whole", len(ms) if analyzed else 1,
                    seg, 0.92 if analyzed else 0.64, "v3.3：" + reason[:180], sid))
        sp.execute("delete from split_part where split_id=?", (sid,))
        if analyzed:
            pos = 0
            for i, m in enumerate(ms):
                form = norm(m["form"])
                surface = form
                a, b = pos, pos + len(surface); pos = b
                mid = ma.resolve(m)
                role = MTYPE.get(m["type"], "root")
                zh = str(m.get("meaning", "")).split("（")[0].split("，")[0]
                if mid:
                    g = sp.execute("select gloss_zh from min_morpheme_v03 where id=?", (mid,)).fetchone()
                    if g and g[0]:
                        zh = g[0]
                sp.execute("""insert into split_part
                    (split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                    values(?,?,?,?,?,0,'',?,?,?)""",
                    (sid, i, surface, mid, role, zh, a, b))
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
            values(?,'synchronic',?,?,'SRC:LLM_AUDIT',0.95,?,1,1,5,'human_verified','model','v3.3-batch','llm-hunyuan',datetime('now'),datetime('now'))""",
            (wid, w, seg, "v3.3 词源拆分：" + reason[:200]))
        aid = cur.lastrowid
        if analyzed:
            pos = 0
            for i, m in enumerate(ms):
                form = norm(m["form"])
                a, b = pos, pos + len(form); pos = b
                zh = str(m.get("meaning", "")).split("（")[0].split("，")[0]
                lx.execute("""insert into analysis_parts
                    (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                     start_offset,end_offset,gloss_zh,is_residue,note)
                    values(?,?,?,?,?,1,?,?,?,0,?)""",
                    (aid, i, ma.resolve(m), form, ROLE.get(m["type"], "root"), a, b, zh, None))
        else:
            lx.execute("""insert into analysis_parts
                (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,
                 start_offset,end_offset,gloss_zh,is_residue,note)
                values(?,0,NULL,?,'whole',1,0,?,?,0,?)""",
                (aid, w, len(w), syn, st))

    sp.commit(); lx.commit()
    print("入库完成：pass %d / fix %d / whole %d = %d 词" % (n_pass, n_fix, n_whole, len(rows)))
    print("rule_gap 词数：", len(rule_gaps))
    for w, rg in rule_gaps:
        print("  GAP", w, "|", rg.get("why_cannot_split", "")[:60])
    sp.close(); lx.close()


if __name__ == "__main__":
    main()
