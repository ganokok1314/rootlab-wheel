#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
扩展候选词表：50k → 65k

背景：ECDICT 里只有 48,101 个词带 COCA/BNC 词频。按 50% 可拆率，
只靠这一源最多做到 2.3 万词，够不到 3 万。而 ECDICT 全表有 33 万个
合法词形（都有中文释义），其中大量词只是没被 COCA/BNC 收录。

做法：用 OpenSubtitles 词频表（hermitdave FrequencyWords，5 万条）给
「ECDICT 有释义但无词频」的词补一个排序依据，追加到 48,102 之后。

为什么不插到中间：字幕语料偏口语（yeah / gonna 排名很高），对背单词
App 来说书面语排名更权威。所以 ECDICT 原有排名一律不动，新增词续在后面，
并在 rank_src 字段标注来源，前端可以按需区分。
"""
import csv, re, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "out")
csv.field_size_limit(10 * 1024 * 1024)

WORD_RE = re.compile(r"^[a-z]{3,}$")
# 字幕语料特有的噪音：拖长的感叹词 aaaah / hmmm、拼写错误
REPEAT3 = re.compile(r"(.)\1\1")
NOISE_ZH = re.compile(r"[（(][^）)]{0,10}名[）)]|人名|地名|姓氏|城市名|国名|州名|郡名|商标")

# 口语缩写与 n't 残片：字幕里频次极高，但不是词条
CONTRACTION = {
    "wanna", "gonna", "gotta", "lemme", "gimme", "kinda", "sorta", "outta",
    "dunno", "ya", "yeah", "okay", "ok", "hmm", "mmm", "uh", "um", "ah", "oh",
    "isn", "wasn", "aren", "doesn", "didn", "don", "won", "couldn", "wouldn",
    "shouldn", "haven", "hasn", "hadn", "ain", "mustn", "needn", "shan",
}


def load_subtitles():
    """OpenSubtitles 词频 → {word: 名次}"""
    out = {}
    path = os.path.join(DATA, "en_50k.txt")
    if not os.path.exists(path):
        return out
    for i, line in enumerate(open(path, encoding="utf-8")):
        p = line.split()
        if len(p) == 2 and WORD_RE.match(p[0]):
            out.setdefault(p[0], i + 1)
    return out


def load_ecdict():
    """ECDICT → {word: (pos, zh, rank)}，rank=0 表示无词频
    同时返回屈折形式集合：exchange 里的 `0:原型` 说明这个词是某词的变化形式"""
    out = {}
    inflected = set()
    for r in csv.DictReader(open(os.path.join(DATA, "ecdict.csv"), encoding="utf-8")):
        w = r["word"]
        if not WORD_RE.match(w):
            continue
        rk = [int(x) for x in (r.get("frq") or "0", r.get("bnc") or "0")
              if x.isdigit() and int(x) > 0]
        out[w] = (r.get("pos") or "", (r.get("translation") or "")[:60], min(rk) if rk else 0)
        # exchange 形如 '0:happen/1:pd'，0: 后面是原型 → 本词是屈折形式
        ex = r.get("exchange") or ""
        if "0:" in ex:
            inflected.add(w)
    return out, inflected


def main():
    sub = load_subtitles()
    ec, inflected = load_ecdict()
    print(f"ECDICT 合法词形 {len(ec):,}  字幕词频 {len(sub):,}  屈折形式 {len(inflected):,}")

    # 原有 5 万表原样保留
    src = os.path.join(OUT, "candidates_50k.csv")
    base = list(csv.DictReader(open(src, encoding="utf-8-sig")))
    have = {r["word"] for r in base}
    max_rank = max(int(r["rank"] or 0) for r in base)
    print(f"已有候选 {len(base):,}  最大 rank {max_rank:,}")

    # 待补：ECDICT 有释义、无词频、字幕有频次、且不在已有表里
    cand = []
    skipped = {"屈折形式": 0, "缩写": 0, "无释义": 0, "噪音": 0}
    for w, (pos, zh, rk) in ec.items():
        if rk or w in have or w not in sub:
            continue
        if w in inflected:
            skipped["屈折形式"] += 1
            continue
        if w in CONTRACTION:
            skipped["缩写"] += 1
            continue
        if len(w) > 18 or REPEAT3.search(w):
            skipped["噪音"] += 1
            continue
        if not zh.strip() or NOISE_ZH.search(zh):
            skipped["无释义"] += 1
            continue
        cand.append((sub[w], w, pos, zh))
    print(f"可补入 {len(cand):,}  过滤掉 {skipped}")

    cand.sort()
    rows = []
    for i, (srank, w, pos, zh) in enumerate(cand, 1):
        rows.append({
            "word": w, "rank": max_rank + i, "pos": pos,
            "syllables": "", "zh": zh, "root": "", "split": "",
            "is_base": "", "rank_src": "opensubtitles",
        })

    # 已有行补上来源标记
    for r in base:
        r["rank_src"] = "coca" if r.get("rank") and r["rank"] != "0" else "none"

    cols = ["word", "rank", "pos", "syllables", "zh", "root", "split", "is_base", "rank_src"]
    dst = os.path.join(OUT, "candidates_65k.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=cols)
        wr.writeheader()
        for r in base + rows:
            wr.writerow({k: r.get(k, "") for k in cols})

    print(f"\n已写入 {dst}")
    print(f"  总候选 {len(base)+len(rows):,}  其中 COCA 排名 {len(base):,} / 字幕补位 {len(rows):,}")
    print("\n补入样例（前 20，按字幕频次）：")
    for srank, w, pos, zh in cand[:20]:
        print(f"  {w:16s} 字幕#{srank:<6d} {pos:8s} {zh[:26]}")


if __name__ == "__main__":
    main()
