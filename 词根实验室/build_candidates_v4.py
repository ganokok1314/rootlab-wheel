#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
候选表 v4：COCA/BNC ∪ wordfreq，融合排名

为什么合并
----------
- COCA/BNC（ECDICT 的 frq/bnc）：书面语权威，但只收 4.8 万词
- wordfreq zipf：覆盖 10 万词，含口语/网络语料，但掺专名噪音

单用任何一个都做不出 3 万可拆词：COCA 上限 2.2 万，wordfreq 过滤后
46,666 个候选（可拆约 2.5 万）。两者交集只有 26,700，并集 69,966 ——
互补性很强，合并后按 50-55% 可拆率正好能到 3.5-3.8 万。

融合排名
--------
    score = 0.6 × COCA归一化 + 0.4 × zipf归一化
COCA 权重给高，因为背单词 App 的书面语需求更强；wordfreq 补口语和
COCA 未收录的现代词。两个信号都没有的词不会进表。
"""
import csv, os, math

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
csv.field_size_limit(10 * 1024 * 1024)

W_COCA, W_ZIPF = 0.6, 0.4
ZIPF_MAX = 7.73      # 'the' 的 zipf
COCA_MAX = 50000.0

# COCA 排名 ↔ zipf 的实测对应（中位数，样本 3.47 万词）。
# 两个信号必须换算到同一尺度才能加权：COCA 排名是线性量（372/50000=0.0074），
# zipf 是对数量（(7.73-4.85)/7.73=0.37），直接平均会让 zipf 完全压过 COCA，
# 结果 receive 这种 COCA 前 400 的词被排到 1600 名开外。
ANCHORS = [(5.81, 100), (5.13, 500), (4.82, 1000), (4.18, 3000), (3.84, 5000),
           (3.31, 10000), (2.67, 20000), (2.23, 30000), (1.79, 45000)]


def zipf_to_coca(z):
    """把 zipf 换算成等效 COCA 排名（分段线性插值，两端外推）"""
    if z >= ANCHORS[0][0]:
        return ANCHORS[0][1]
    if z <= ANCHORS[-1][0]:
        # 低端按指数外推：zipf 每降 0.45 名次翻倍
        return int(ANCHORS[-1][1] * 2 ** ((ANCHORS[-1][0] - z) / 0.45))
    for i in range(len(ANCHORS) - 1):
        z1, r1 = ANCHORS[i]
        z2, r2 = ANCHORS[i + 1]
        if z2 <= z <= z1:
            t = (z1 - z) / (z1 - z2)
            return int(r1 + t * (r2 - r1))
    return ANCHORS[-1][1]


def main():
    coca = {}
    for r in csv.DictReader(open(os.path.join(OUT, "candidates_50k.csv"), encoding="utf-8-sig")):
        rk = int(r["rank"] or 0)
        if rk > 0:
            coca[r["word"]] = rk

    wf = {}
    for r in csv.DictReader(open(os.path.join(OUT, "candidates_v3.csv"), encoding="utf-8-sig")):
        wf[r["word"]] = {
            "zipf": float(r["zipf"]), "pos": r["pos"], "zh": r["zh"],
            "coca": int(r["coca"] or 0),
        }

    # 已有的 ECDICT 释义/词性，给只有 COCA 排名的词补上
    meta = {}
    for r in csv.DictReader(open(os.path.join(OUT, "candidates_50k.csv"), encoding="utf-8-sig")):
        meta[r["word"]] = (r.get("pos") or "", (r.get("zh") or "")[:60])

    allw = set(coca) | set(wf)
    rows = []
    for w in allw:
        cr = coca.get(w, 0)
        info = wf.get(w)
        z = info["zipf"] if info else 0.0

        # zipf 换算到 COCA 尺度后再融合，两个信号才等价可比
        zeq = zipf_to_coca(z) if z else 0
        if cr and zeq:
            key = W_COCA * cr + W_ZIPF * zeq
        elif cr:
            key = cr                        # 只有 COCA：按书面语排名
        else:
            key = zeq                       # 只有 wordfreq：用等效排名
        rows.append({
            "word": w, "score": round(key, 2), "zipf": z, "coca": cr,
            "zeq": zeq,
            "pos": info["pos"] if info else meta.get(w, ("", ""))[0],
            "zh": info["zh"] if info else meta.get(w, ("", ""))[1],
            "rank_src": "coca+wordfreq" if (cr and z) else ("coca" if cr else "wordfreq"),
        })

    rows.sort(key=lambda x: (x["score"], x["word"]))
    for i, x in enumerate(rows, 1):
        x["rank"] = i

    dst = os.path.join(OUT, "candidates_v4.csv")
    with open(dst, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=["word", "rank", "pos", "zh",
                                           "zipf", "coca", "zeq", "score", "rank_src"])
        wr.writeheader()
        wr.writerows(rows)

    from collections import Counter
    print(f"合并候选 {len(rows):,}")
    print(f"  来源 {dict(Counter(x['rank_src'] for x in rows))}")
    print(f"  已写入 {dst}")

    print("\n融合排名抽样：")
    for pos in (1, 3000, 10000, 20000, 30000, 45000, 60000, 69966):
        if pos <= len(rows):
            x = rows[pos - 1]
            print(f"  #{pos:<6d} {x['word']:16s} 融合={x['score']:<8.0f} "
                  f"coca={x['coca'] or '-':<6} zipf={x['zipf']:.2f} "
                  f"(等效 {x['zeq'] or '-'})  {x['zh'][:24]}")

    # 待抓量
    seen = set()
    s0 = os.path.join(HERE, "stage0")
    for fn in os.listdir(s0):
        if fn.startswith("stage0_results_") and fn.endswith(".csv"):
            for r in csv.DictReader(open(os.path.join(s0, fn), encoding="utf-8-sig")):
                seen.add(r["word"])
    todo = [x for x in rows if x["word"] not in seen]
    print(f"\n已抓 {len(seen):,}  本表内已抓 {len(rows)-len(todo):,}  待抓 {len(todo):,}")

    dst2 = os.path.join(OUT, "candidates_todo.csv")
    with open(dst2, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=["word", "rank", "pos", "syllables",
                                           "zh", "root", "split", "is_base"])
        wr.writeheader()
        for x in todo:
            wr.writerow({"word": x["word"], "rank": x["rank"], "pos": x["pos"],
                         "syllables": "", "zh": x["zh"], "root": "", "split": "",
                         "is_base": ""})
    print(f"待抓清单 {dst2}")


if __name__ == "__main__":
    main()
