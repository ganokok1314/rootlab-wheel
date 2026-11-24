# -*- coding: utf-8 -*-
"""把前 100 词的大模型审计结果回写数据库。

- split.db :: word_split / split_part   —— 修正切分（fix）与假朋友整词（whole）
- lexicon.db :: word_audit              —— 审计结论
- lexicon.db :: word_explanation        —— 大语文讲解文字
- lexicon.db :: word_analyses / analysis_parts —— 同步权威分析（SRC:LLM_AUDIT）
"""
import importlib.util, sqlite3, sys, json

spec = importlib.util.spec_from_file_location('ad', 'audit_data.py')
ad = importlib.util.module_from_spec(spec); spec.loader.exec_module(ad)
AUDIT = ad.AUDIT
ORIG = getattr(ad, 'ORIG', {})

sp = sqlite3.connect('out/split.db'); sp.row_factory = sqlite3.Row
lx = sqlite3.connect('out/lexicon.db'); lx.row_factory = sqlite3.Row

WHOLE_REASON = '大模型审计：词源上不成立（假朋友），整词保留'

def fix_split(x):
    """修正 split.db 中一个词的切分与分段。"""
    wid = sp.execute('select word_id from word_split where rule_seq=?', (x['seq'],)).fetchone()[0]
    row = sp.execute('select * from word_split where rule_seq=?', (x['seq'],)).fetchone()
    sid = row['id']
    if x['verdict'] == 'whole':
        sp.execute("""update word_split set method='whole', n_parts=1, segmentation=?, confidence=0.64,
                      status='ok', reason=?, needs_review=0 where id=?""", (x['word'], x['reason'], sid))
        sp.execute('delete from split_part where split_id=?', (sid,))
        mid = 'MIN:free_base:' + x['word']
        if not sp.execute('select 1 from min_morpheme_v03 where id=?', (mid,)).fetchone():
            mid = None
        gloss = sp.execute('select gloss_zh from min_morpheme_v03 where id=?', (mid,)).fetchone()
        sp.execute("""insert into split_part(split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                      values(?,0,?,?,?,0,'',?,0,?)""",
                   (sid, x['word'], mid, 'free_base', (gloss[0] if gloss else x.get('synthesis','')), len(x['word'])))
        return 'whole'
    # fix
    f = x['fix']
    sp.execute("""update word_split set method='rule', n_parts=?, segmentation=?, confidence=0.92,
                  status='ok', reason=?, needs_review=0 where id=?""",
               (len(f['parts']), f['seg'], x['reason'], sid))
    sp.execute('delete from split_part where split_id=?', (sid,))
    for i, p in enumerate(f['parts']):
        g = sp.execute('select gloss_zh from min_morpheme_v03 where id=?', (p['id'],)).fetchone()
        sp.execute("""insert into split_part(split_id,part_index,surface,morpheme_id,role,is_variant,orth_rule,gloss_zh,start_offset,end_offset)
                      values(?,?,?,?,?,?,?,?,?,?)""",
                   (sid, i, p['surface'], p['id'], p['role'], p.get('isv',0), p['orth'],
                    (g[0] if g else p['zh']), p['a'], p['b']))
    return 'fix'

ROLE_MAP = {'free_base': 'root', 'prefix': 'prefix', 'suffix': 'suffix',
            'root': 'root', 'combining_form': 'combining_form'}

def min_to_m_id(mid, role):
    """MIN:<role>:<form> -> M:<role>:<form>:0；找不到时返回 None。"""
    if not mid or not mid.startswith('MIN:'):
        return None
    parts = mid.split(':', 2)
    mrole = parts[1] if len(parts) > 2 else role
    form = parts[2] if len(parts) > 2 else parts[1]
    cand = 'M:%s:%s:0' % (mrole, form)
    if lx.execute('select 1 from morphemes where id=?', (cand,)).fetchone():
        return cand
    # 词性回退：试其他 role
    for r in ('free_base', 'root', 'suffix', 'prefix'):
        c = 'M:%s:%s:0' % (r, form)
        if lx.execute('select 1 from morphemes where id=?', (c,)).fetchone():
            return c
    return None

def sync_lexicon(x):
    """把审计后的权威切分同步进 word_analyses / analysis_parts。"""
    wid = sp.execute('select word_id from word_split where rule_seq=?', (x['seq'],)).fetchone()[0]
    seg = x['word'] if x['verdict'] == 'whole' else x['fix']['seg']
    atype = 'whole' if x['verdict'] == 'whole' else 'synchronic'
    # 旧的 RULE 分析降级（保留合法枚举，仅取消 primary）
    lx.execute("""update word_analyses set is_primary=0, is_type_primary=0
                  where word_id=? and source_id='SRC:RULE' and analysis_type='synchronic'""", (wid,))
    # 幂等：先清掉本词上一次的审计分析（analysis_parts 随外键级联删除）
    lx.execute("delete from word_analyses where word_id=? and source_id='SRC:LLM_AUDIT'", (wid,))
    cur = lx.execute("""insert into word_analyses
        (word_id,analysis_type,surface,segmentation,source_id,confidence,evidence_note,
         is_primary,is_type_primary,display_rank,review_status,method,model_version,reviewer,reviewed_at,created_at)
        values(?,?,?,?,'SRC:LLM_AUDIT',0.97,?,1,1,5,'human_verified','model','hunyuan-audit-v1','llm-hunyuan',datetime('now'),datetime('now'))""",
        (wid, atype, x['word'], seg, '大模型逐词审计：%s；%s' % (x['verdict'], x['reason'])))
    aid = cur.lastrowid
    lx.execute('delete from analysis_parts where analysis_id=?', (aid,))
    if x['verdict'] == 'whole':
        parts = [dict(surface=x['word'], id='MIN:free_base:' + x['word'], role='root', orth='',
                      zh=x.get('synthesis', ''), a=0, b=len(x['word']))]
    else:
        parts = x['fix']['parts']
    for i, p in enumerate(parts):
        role = ROLE_MAP.get(p['role'], 'root')
        mid = min_to_m_id(p['id'], p['role'])
        lx.execute("""insert into analysis_parts
            (analysis_id,part_index,morpheme_id,surface_form,role,is_surface_aligned,start_offset,end_offset,gloss_zh,is_residue,note)
            values(?,?,?,?,?,1,?,?,?,0,?)""",
            (aid, i, mid, p['surface'], role, p['a'], p['b'], p['zh'], '审计修正:' + p['orth'] if p.get('orth') else None))

def main():
    # 登记大模型审计来源
    lx.execute("""insert or ignore into sources
        (id,source_type,title,edition,author,year,url,license,reliability,note)
        values('SRC:LLM_AUDIT','model','大模型逐词审计','audit-100','hunyuan',2026,'',
               '',0.8,'前 100 词按权威词源逐词审计的结论，含讲解文字')""")
    lx.commit()
    changed = {'pass': 0, 'fix': 0, 'whole': 0}
    for x in AUDIT:
        wid = sp.execute('select word_id from word_split where rule_seq=?', (x['seq'],)).fetchone()[0]
        # 1) 审计表（全 100 条）
        # script_seg 取固化原文，避免重跑时读到已被改写的切分
        script_seg = ORIG.get(x['seq']) or sp.execute(
            'select segmentation from word_split where rule_seq=?', (x['seq'],)).fetchone()[0]
        if x['verdict'] == 'whole':
            audit_seg = x['word']
        elif x['verdict'] == 'fix':
            audit_seg = x['fix']['seg']
        else:
            audit_seg = script_seg
        lx.execute("""insert or replace into word_audit
            (rule_seq,word_id,lemma,script_seg,audit_seg,verdict,reason,principles,auditor,audited_at)
            values(?,?,?,?,?,?,?,?,'llm-hunyuan',datetime('now'))""",
            (x['seq'], wid, x['word'], script_seg, audit_seg,
             x['verdict'], x['reason'], x['principles']))
        # 2) 讲解表（全 100 条，v2 结构化格式）
        kind = x.get('kind', 'whole')
        parts = x.get('parts', []) or []
        synthesis = x.get('synthesis', '')
        exts = x.get('extensions', []) or []
        parts_json = json.dumps(parts, ensure_ascii=False)
        exts_json = json.dumps(exts, ensure_ascii=False)
        # narrative 供页面显示/朗读：整词只读基本义；可分拆读"词元义→合成义；引申"
        # 硬约束 ≤30 字（用户要求）：先试「全部引申」，再退「只留第一条」，最后丢引申。
        if kind == 'whole':
            narrative = synthesis
        else:
            core = '＋'.join(p['g'] for p in parts) + '→' + synthesis
            narrative = core
            if exts:
                cand = core + '；' + '、'.join(exts)
                if len(cand) <= 30:
                    narrative = cand
                elif len(core + '；' + exts[0]) <= 30:
                    narrative = core + '；' + exts[0]
            if len(narrative) > 30:
                raise SystemExit('讲解超 30 字：%s (%d) %s'
                                 % (x['word'], len(narrative), narrative))
        lx.execute("""insert or replace into word_explanation
            (word_id,lemma,rule_seq,basic_meaning,derivation,narrative,generation,created_at,
             kind,parts_json,synthesis,extensions)
            values(?,?,?,?,?,?,'llm-hunyuan',datetime('now'),?,?,?,?)""",
            (wid, x['word'], x['seq'], synthesis, '；'.join(exts), narrative,
             kind, parts_json, synthesis, exts_json))
        # 3) 切分修正（仅 fix / whole）
        if x['verdict'] in ('fix', 'whole'):
            fix_split(x)
            sync_lexicon(x)
            changed[x['verdict']] += 1
        else:
            changed['pass'] += 1
    sp.commit(); lx.commit()
    print('审计回写完成:', changed)
    print('word_audit 行数:', lx.execute('select count(*) from word_audit').fetchone()[0])
    print('word_explanation 行数:', lx.execute('select count(*) from word_explanation').fetchone()[0])

if __name__ == '__main__':
    main()
