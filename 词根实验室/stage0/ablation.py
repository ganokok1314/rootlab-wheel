#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阶段0.5 · 消融实验（Ablation）

逐项关闭修复，测量每一项对「能对齐词面的比例」的独立贡献。
方法：每项修复由环境变量 DISABLE 控制，用子进程跑 evaluate.py 取数字。

输出一张表：从全关到全开，每一步提升多少。
"""
import os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable

# (显示名, 该步新增的能力, DISABLE 列表)
# 从"全关"开始，逐步打开，最后一行是当前生产配置
STEPS = [
    ("基线（仅剥词尾+同化前缀）", "无",            "variants,seed,suffix,greek,ortho"),
    ("+ 希腊语转写",             "μόνος→mon",      "variants,seed,suffix,ortho"),
    ("+ 正字法规则",             "day+ly→daily",   "variants,seed,suffix"),
    ("+ 拉丁后缀映射",           "-tiō→-tion",     "variants,seed"),
    ("+ 拉丁词干种子表",         "evolvo→evolut",  "variants"),
    ("+ 数据学习变体表",         "capiō→ceive",    ""),
]

def run_eval(disable):
    env = dict(os.environ)
    env["DISABLE"] = disable
    env.setdefault("IN_CSV", "stage0_results.csv")
    env.setdefault("OUT_GRADED", "stage0_graded.csv")
    r = subprocess.run([PY, "evaluate.py"], cwd=HERE, capture_output=True, text=True, env=env)
    out = r.stdout
    m = re.search(r"高价值可用（A\+B，能对齐词面）: (\d+) \(([\d.]+)%\)", out)
    if not m:
        return None, None, out[-400:]
    grades = dict(re.findall(r"^\s+([ABCD]-?)\s+\S+\s+(\d+) \(", out, re.M))
    return int(m.group(1)), float(m.group(2)), grades

if __name__ == "__main__":
    print(f"{'配置':28s} {'A+B':>6s} {'对齐率':>8s} {'累计':>8s} {'逐项':>8s}")
    print("-" * 66)
    base = prev = None
    rows = []
    for name, gain, dis in STEPS:
        n, pct, info = run_eval(dis)
        if n is None:
            print(f"{name:28s} 解析失败\n{info}")
            continue
        if base is None:
            base = prev = pct
            cum = step = "—"
        else:
            cum = f"+{pct - base:.1f}"
            step = f"+{pct - prev:.1f}"
            prev = pct
        print(f"{name:28s} {n:6d} {pct:7.1f}% {cum:>8s} {step:>8s}")
        rows.append((name, gain, n, pct))
    print("-" * 66)
    print("累计 = 相对基线；逐项 = 相对上一行")

    # 恢复默认输出文件
    run_eval("")
    print("\n已用生产配置重跑 evaluate.py，stage0_graded.csv 已更新")

    import json
    json.dump([{"config": a, "adds": b, "n": c, "pct": d} for a, b, c, d in rows],
              open(os.path.join(HERE, "ablation.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("结果写入 ablation.json")
