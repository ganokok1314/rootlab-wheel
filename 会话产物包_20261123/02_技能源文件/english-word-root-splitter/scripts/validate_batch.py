#!/usr/bin/env python3
"""Mechanically validate agent JSON output against the v3.2 split rules."""
import argparse
import json
import re
from collections import Counter

STATUSES = {'ANALYZED', 'NEEDS_REVIEW', 'HISTORICAL', 'COMPOUND', 'NOT_ANALYZABLE'}
TABLE_SOURCES = {'字根-中文含义', '字根-变体', '前缀', '后缀'}
DICT_SOURCE = '权威词典词源'
WHITE = {'Etymonline', 'OED', 'Merriam-Webster', 'American Heritage Dictionary', 'AHD',
         'Collins', 'Cambridge', 'Longman', "Webster's New World", 'ODEE'}
# 含义表述合理的例外标记（形同「此处朝向/加强义」「词源存疑」）
MEANING_NOTES = ('此处', '存疑', '复合', '词干', '脱落', '即 -', '词典')


def norm(s):
    return str(s or '').strip().lstrip('-').rstrip('-').lower()


def load_lexicon(path):
    """四段纯文本词元表 → {段名: {词元: [含义, ...]}}"""
    sections, sec = {}, ''
    with open(path, encoding='utf-8') as f:
        for raw in f:
            line = raw.rstrip('\n')
            if line.startswith('# '):
                sec = line[2:].strip()
                sections[sec] = {}
                continue
            if not line.strip() or line.startswith('#'):
                continue
            parts = [p.strip() for p in line.split('|')]
            sections.setdefault(sec, {}).setdefault(norm(parts[0]), []).append(
                parts[1] if len(parts) > 1 else '')
    return sections


def load_words(paths):
    """派发词表 → 词序列表（每行 'N. word | ...'）"""
    words = []
    for path in paths:
        with open(path, encoding='utf-8') as f:
            for line in f:
                m = re.match(r'^\s*\d+\.\s*(\S+)', line)
                if m:
                    words.append(m.group(1))
    return words


def meaning_matches(meaning, meanings):
    """多义表述（如 '与…有关的；…的'）按分隔符切分，任一段命中表中义即算通过。"""
    segments = [s.strip() for s in re.split(r'[；;，,、]', str(meaning or '')) if s.strip()]
    segments = segments or [str(meaning or '')]
    return any(any(seg in v or v in seg for v in meanings) for seg in segments)


def check_item(x, lex, allow_explanation):
    problems = []
    w = x.get('word', '?')
    st = x.get('status')
    for k in ('word', 'gloss_zh', 'status', 'split', 'morphemes', 'reason'):
        if k not in x:
            problems.append('缺字段' + k)
    if st not in STATUSES:
        problems.append('非法状态:' + str(st))
    if st == 'ANALYZED':
        if x.get('split') == '暂不拆分' or not x.get('morphemes'):
            problems.append('状态矛盾')
        parts = [m.get('form', '').lstrip('-').rstrip('-') for m in x.get('morphemes', [])]
        joined = ''.join(parts)
        if joined != w and joined + 'e' != w:
            problems.append(f'拼写不吻合:{joined}≠{w}')
        for m in x.get('morphemes', []):
            src = m.get('source')
            if src == DICT_SOURCE:
                ev = m.get('evidence', {})
                if not ev:
                    problems.append('缺evidence:' + m.get('form', ''))
                elif ev.get('dictionary') not in WHITE:
                    problems.append('词典非白名单:' + str(ev.get('dictionary')))
                elif not ev.get('entry') or not ev.get('note'):
                    problems.append('evidence不全:' + m.get('form', ''))
            elif src in TABLE_SOURCES:
                tf = norm(m.get('table_form'))
                if tf not in lex.get(src, {}):
                    problems.append('词元不在表:' + str(m.get('table_form')))
                else:
                    meanings = lex[src][tf]
                    ok = meaning_matches(m.get('meaning'), meanings)
                    if not ok and not any(n in m.get('meaning', '') for n in MEANING_NOTES):
                        problems.append(f'含义不符:{m.get("table_form")}={m.get("meaning")} vs {meanings}')
            else:
                problems.append('非法来源:' + str(src))
    else:
        if x.get('split') != '暂不拆分' or x.get('morphemes'):
            problems.append('非ANALYZED却给拆分')
    if not allow_explanation and 'teacher_explanation' in x:
        problems.append('含讲解字段')
    if not str(x.get('reason', '')).strip():
        problems.append('reason空')
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs', nargs='+', required=True, help='代理 JSON 文件（一个或多个）')
    ap.add_argument('--lexicon', required=True, help='roots_table_v2.txt 路径')
    ap.add_argument('--words', nargs='*', default=[], help='派发词表，用于校验词序')
    ap.add_argument('--expect', help='预期状态 JSON（可选，{word: status}）')
    ap.add_argument('--allow-explanation', action='store_true', help='允许讲解字段')
    args = ap.parse_args()

    lex = load_lexicon(args.lexicon)
    items = []
    for p in args.inputs:
        items.extend(json.load(open(p, encoding='utf-8')))
    expected = json.load(open(args.expect, encoding='utf-8')) if args.expect else None
    words = load_words(args.words) if args.words else []

    print('总数:', len(items), '| 词序正确:', ([x.get('word') for x in items] == words) if words else '(未提供词表)')
    bad = []
    for x in items:
        w = x.get('word', '?')
        probs = check_item(x, lex, args.allow_explanation)
        if expected and w in expected and x.get('status') != expected[w]:
            probs.append(f'与预期不符(应{expected[w]})')
        print(f"{w:16s} {str(x.get('status')):16s} {'OK' if not probs else ' ❌ ' + '; '.join(probs)}")
        if probs:
            bad.append((w, probs))
    print()
    print('不合格条数:', len(bad))
    for w, probs in bad:
        print(' ', w, probs)
    print('状态统计:', dict(Counter(x.get('status') for x in items)))
    return 1 if bad else 0


if __name__ == '__main__':
    raise SystemExit(main())
