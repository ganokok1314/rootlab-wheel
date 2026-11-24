#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0 · 500 词分层抽样验证
从第①步的 5 万词表按词频分层抽样，跑完整回溯链，统计真实覆盖率。
"""
import csv, json, os, random, sys, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("rc", os.path.join(HERE, "resolve_chain.py"))
rc = importlib.util.module_from_spec(spec); spec.loader.exec_module(rc)

CSV_IN = os.environ.get("IN_CSV_FILE") or os.path.join(ROOT, "out", "candidates_50k.csv")
OUT_CSV = os.path.join(HERE, os.environ.get("OUT_CSV", "stage0_results.csv"))

BUCKETS = [(1, 3000, "1-3k"), (3001, 10000, "3k-10k"),
           (10001, 20000, "10k-20k"), (20001, 50000, "20k-50k")]
PER = int(os.environ.get("PER", "125"))

def load_sample(seed=42):
    rows = list(csv.DictReader(open(CSV_IN, encoding="utf-8-sig")))
    # RANGE=1-3000 时按频段全量抓（不抽样），用于生成基础包
    rng = os.environ.get("RANGE", "")
    if rng:
        lo, hi = (int(x) for x in rng.split("-"))
        sample = [r for r in rows if lo <= int(r["rank"] or 10**9) <= hi]
        for r in sample:
            r["bucket"] = f"{lo}-{hi}"
        return sample
    random.seed(seed)
    sample = []
    for lo, hi, name in BUCKETS:
        pool = [r for r in rows if lo <= int(r["rank"] or 10**9) <= hi]
        take = random.sample(pool, min(PER, len(pool)))
        for r in take:
            r["bucket"] = name
        sample += take
    return sample

def judge(status, hit):
    """按可信度分级：重构校验 + 是否含重构形式(*) + 成分语言"""
    if not hit:
        return "none", "", 0
    parts = hit["parts"]
    forms = [p["form"] for p in parts]
    has_star = any(f.startswith("*") for f in forms)
    ok, how = rc.pe.reconstruct(parts, "x")   # 用真实词校验时再传词
    return ("star" if has_star else "ok"), how, len(forms)

def run_one(row):
    w = row["word"]
    st, hit, path = rc.resolve(w, "English")
    rec = {"word": w, "rank": row["rank"], "bucket": row["bucket"],
           "zh": (row.get("zh") or "")[:40], "status": st}
    if hit:
        forms = [p["form"] for p in hit["parts"]]
        ok, how = rc.pe.reconstruct(hit["parts"], w)
        rec.update({
            "kind": hit["kind"], "n_parts": len(forms),
            "parts": " + ".join(forms),
            "check": how if ok else "fail",
            "has_star": any(f.startswith("*") for f in forms),
            "chain": " ".join(f"{l}:{x}[{n}]" for l, x, n in path)[:120],
        })
    else:
        rec.update({"kind": "", "n_parts": 0, "parts": "", "check": "",
                    "has_star": False,
                    "chain": " ".join(f"{l}:{x}[{n}]" for l, x, n in path)[:120]})
    return rec

if __name__ == "__main__":
    sample = load_sample()
    print(f"抽样 {len(sample)} 词，开始解析（12 并发）...", flush=True)
    t0 = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(run_one, r): r for r in sample}
        for i, f in enumerate(as_completed(futs), 1):
            try:
                results.append(f.result())
            except Exception as e:
                r = futs[f]
                results.append({"word": r["word"], "rank": r["rank"], "bucket": r["bucket"],
                                "zh": "", "status": "error", "kind": "", "n_parts": 0,
                                "parts": "", "check": "", "has_star": False, "chain": str(e)[:80]})
            if i % 200 == 0:
                print(f"  {i}/{len(sample)}  {time.time()-t0:.0f}s", flush=True)

    cols = ["word", "rank", "bucket", "zh", "status", "kind", "n_parts",
            "parts", "check", "has_star", "chain"]
    with open(OUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=cols)
        wr.writeheader()
        for r in sorted(results, key=lambda x: int(x["rank"] or 10**9)):
            wr.writerow({k: r.get(k, "") for k in cols})

    # ---------- 统计 ----------
    n = len(results)
    st = Counter(r["status"] for r in results)
    print(f"\n=== 总体（{n} 词，{time.time()-t0:.0f}s）===")
    for k, c in st.most_common():
        print(f"  {k:10s} {c:4d} ({c/n*100:.1f}%)")

    usable = [r for r in results if r["status"] in ("local", "ancestor") and not r["has_star"]]
    print(f"\n可用拆解（local/ancestor 且不含 * 重构形式）: {len(usable)} ({len(usable)/n*100:.1f}%)")

    print("\n=== 按词频分层 ===")
    print(f"{'频段':10s} {'词数':>5s} {'可用':>5s} {'覆盖率':>7s} {'自带':>5s} {'回溯':>5s} {'原子':>5s} {'断链':>5s}")
    for _, _, name in BUCKETS:
        sub = [r for r in results if r["bucket"] == name]
        if not sub:
            continue
        u = sum(1 for r in sub if r["status"] in ("local", "ancestor") and not r["has_star"])
        print(f"{name:10s} {len(sub):5d} {u:5d} {u/len(sub)*100:6.1f}% "
              f"{sum(1 for r in sub if r['status']=='local'):5d} "
              f"{sum(1 for r in sub if r['status']=='ancestor'):5d} "
              f"{sum(1 for r in sub if r['status']=='atom'):5d} "
              f"{sum(1 for r in sub if r['status'] in ('deadend','error')):5d}")

    print("\n=== 构词类型（可用部分）===")
    for k, c in Counter(r["kind"] for r in usable).most_common():
        print(f"  {str(k):12s} {c}")

    print("\n=== 成分段数分布（可用部分）===")
    for k, c in sorted(Counter(r["n_parts"] for r in usable).items()):
        print(f"  {k} 段: {c} ({c/len(usable)*100:.0f}%)")

    print("\n=== 重构校验（可用部分）===")
    for k, c in Counter(r["check"] for r in usable).most_common():
        print(f"  {k:8s} {c} ({c/len(usable)*100:.0f}%)")

    print(f"\n结果已写入 {OUT_CSV}")
