#!/usr/bin/env python3
"""Extract one batch of words from a tab-delimited dictionary into two agent dispatch files."""
import argparse
import csv
import os


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dictionary', required=True, help='词典 txt（制表符分隔，第一行表头）')
    ap.add_argument('--start', type=int, required=True, help='起始词序号（从 1 开始）')
    ap.add_argument('--count', type=int, default=20, help='本批词数（默认 20）')
    ap.add_argument('--outdir', required=True, help='派发文件输出目录')
    ap.add_argument('--prefix', default='dispatch', help='派发文件名前缀')
    args = ap.parse_args()

    with open(args.dictionary, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f, delimiter='\t'))
    header = rows[0]
    end = args.start + args.count - 1
    selected = rows[args.start:end + 1]  # rows[1] is word 1
    if len(selected) < args.count:
        raise SystemExit(f'词典从序号 {args.start} 起只有 {len(selected)} 词，少于 {args.count}')

    groups = [[], []]
    half = args.count // 2
    for offset, row in enumerate(selected):
        idx = args.start + offset
        d = dict(zip(header, row))
        zh = d.get('zh', '').replace('\\n', ' / ').strip()
        line = (f"{idx}. {d['word']} | {d.get('pos', '')} | {zh} | "
                f"词典root={d.get('root', '') or '(空)'} | "
                f"词典split={d.get('split', '') or '(空)'}")
        groups[0 if offset < half else 1].append(line)

    os.makedirs(args.outdir, exist_ok=True)
    for tag, lines in zip(('a', 'b'), groups):
        path = os.path.join(args.outdir, f'{args.prefix}_{tag}.txt')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        print(path)
    print(f'共 {len(selected)} 词，序号 {args.start}–{end}，A/B 各 {half} 词')


if __name__ == '__main__':
    main()
