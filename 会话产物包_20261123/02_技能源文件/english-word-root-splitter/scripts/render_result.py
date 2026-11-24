#!/usr/bin/env python3
"""Merge validated agent JSON files into final JSON + Markdown deliverables."""
import argparse
import json
import os
from collections import Counter


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs', nargs='+', required=True, help='已验收的代理 JSON 文件')
    ap.add_argument('--output', required=True, help='输出最终 JSON 路径')
    ap.add_argument('--md', required=True, help='输出最终 Markdown 路径')
    ap.add_argument('--start', type=int, default=1, help='第一批词序号（用于 Markdown 编号）')
    ap.add_argument('--title', default='构词拆分成果', help='Markdown 标题')
    ap.add_argument('--basis', default='《拆分规则 v3.2》＋ roots_table_v2.txt（通道①）＋ 权威词典词源（通道②）',
                    help='依据说明')
    ap.add_argument('--flow', default='2 名 hy4-flash 代理并行各 10 词；主理人机械＋人工复核，合格才交付。',
                    help='流程说明')
    args = ap.parse_args()

    items = []
    for p in args.inputs:
        items.extend(json.load(open(p, encoding='utf-8')))
    items = [{k: v for k, v in x.items() if k != 'teacher_explanation'} for x in items]
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)

    cnt = Counter(x.get('status') for x in items)
    L = [f'# {args.title}（仅拆分，不含讲解）', '',
         f'**依据**：{args.basis}。', f'**流程**：{args.flow}',
         f"**统计**：ANALYZED {cnt['ANALYZED']} ｜ HISTORICAL {cnt['HISTORICAL']} ｜ "
         f"NEEDS_REVIEW {cnt['NEEDS_REVIEW']} ｜ NOT_ANALYZABLE {cnt['NOT_ANALYZABLE']} ｜ "
         f"COMPOUND {cnt['COMPOUND']} ｜ 合计 {len(items)}（无遗漏）。", '',
         '> 状态说明：ANALYZED＝三重门槛全过（含通道②词典词源词）；HISTORICAL＝词典只给来源语言、未写出可辨认构词成分；'
         'NEEDS_REVIEW＝表外成分或待确认规则；COMPOUND＝无权威词源的复合词；NOT_ANALYZABLE＝单纯词/专名/音译名/纯屈折。', '',
         '---', '']
    for i, x in enumerate(items, args.start):
        L += [f"## {i}. {x['word']}", '', f"**单词**：{x['word']} — {x['gloss_zh']}", '']
        L.append(f"**拆分**：{x['split']}" if x.get('status') == 'ANALYZED'
                 else f"**拆分**：暂不拆分（{x['status']}）")
        L += ['', f"<sub>判定依据：{x['reason'].replace(chr(10), ' ')}</sub>", '']
        for m in x.get('morphemes', []):
            if m.get('source') == '权威词典词源':
                e = m.get('evidence', {})
                L.append(f"<sub>词典证据：{e.get('dictionary', '')} · {e.get('entry', '')} · {e.get('note', '')}</sub>")
                L.append('')
    with open(args.md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))
    print('生成:', args.output, os.path.getsize(args.output), 'bytes')
    print('生成:', args.md, os.path.getsize(args.md), 'bytes')
    print('统计:', dict(cnt))
    print('无讲解字段:', all('teacher_explanation' not in x for x in items))


if __name__ == '__main__':
    main()
