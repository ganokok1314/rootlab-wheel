#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 candidates_50k.csv 生成数据质量看板（单文件 HTML，无外部依赖）"""
import csv, json, os, html
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "out")

rows = list(csv.DictReader(open(os.path.join(OUT, "candidates_50k.csv"), encoding="utf-8-sig")))
roots = json.load(open(os.path.join(OUT, "root_index.json"), encoding="utf-8"))

n = len(rows)
base = sum(1 for r in rows if r["is_base"] == "True")
split = sum(1 for r in rows if r["split"])
dec = n - base
prec4, prec3 = 86, 66

funnel = [("ECDICT 原始条目", 770611), ("纯小写字母词", 285016), ("入选 5 万表", n)]
tag_cnt = Counter(t for r in rows for t in r["tag"].split())
TAGNAME = {"zk": "中考", "gk": "高考", "cet4": "四级", "cet6": "六级",
           "ky": "考研", "toefl": "托福", "ielts": "雅思", "gre": "GRE"}
buckets = [("1–3k", 1, 3000), ("3k–10k", 3001, 10000), ("10k–20k", 10001, 20000),
           ("20k–50k", 20001, 50000), ("无词频", 0, 0)]
bstat = [(name, sum(1 for r in rows if lo <= int(r["rank"]) <= hi)) for name, lo, hi in buckets]
pos_cnt = Counter(r["pos"] for r in rows).most_common(8)

top_roots = roots[:20]
maxc = top_roots[0]["count"]

# 抽查样例：定向抽样，便于判断切分质量
import random
random.seed(11)
sp_rows = [r for r in rows if r["split"]]
ba_rows = [r for r in rows if r["is_base"] == "True"]
no_rows = [r for r in rows if not r["split"] and r["is_base"] != "True"]
sample = random.sample(sp_rows[:300], 18) + random.sample(ba_rows[:300], 6) + random.sample(no_rows[:300], 6)


def bar(label, val, total, color, note=""):
    pct = val / total * 100
    return f"""<div class="brow"><div class="blab">{label}</div>
    <div class="btrack"><div class="bfill" style="width:{max(pct,0.4):.2f}%;background:{color}"></div></div>
    <div class="bval">{val:,}{f' <span class="muted">{note}</span>' if note else ''}</div></div>"""


def rootbar(it):
    pct = it["count"] / maxc * 100
    return f"""<div class="rrow"><div class="rroot">{html.escape(it['root'])}</div>
    <div class="rtrack"><div class="rfill" style="width:{pct:.1f}%"></div></div>
    <div class="rnum">{it['count']}</div>
    <div class="rmean">{html.escape(it['meaning'][:26])}</div></div>"""


def srow(i, r):
    if r["split"]:
        parts = r["split"].split("|")
        seg = (f'<span class="pfx">{html.escape(parts[0])}</span>'
               f'<span class="rt">{html.escape(parts[1])}</span>'
               f'<span class="sfx">{html.escape(parts[2])}</span>') if any(parts) else ""
        seg = seg.replace("><span", "><span")
        cls, tag = "ok", "已切分"
    elif r["is_base"] == "True":
        seg, cls, tag = '<span class="muted">本身即词根/基础词</span>', "base", "基础词"
    else:
        seg, cls, tag = '<span class="muted">—</span>', "no", "未切出"
    return (f'<tr class="{cls}"><td class="idx">{i}</td><td class="wd">{html.escape(r["word"])}</td>'
            f'<td class="sp">{seg}</td><td class="zh">{html.escape(r["zh"][:34])}</td>'
            f'<td class="tg">{tag}</td></tr>')


H = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>第①步 · 数据质量看板</title>
<style>
:root{{
  --bg:#f6f7f9; --card:#fff; --line:#e6e8ec; --txt:#16181d; --dim:#6b7280;
  --indigo:#4f46e5; --green:#0d9488; --amber:#d97706; --red:#dc2626; --blue:#2563eb;
}}
@media (prefers-color-scheme:dark){{
  :root{{ --bg:#0f1115; --card:#171a21; --line:#262b36; --txt:#e8eaee; --dim:#9aa3b2;
    --indigo:#818cf8; --green:#2dd4bf; --amber:#fbbf24; --red:#f87171; --blue:#60a5fa; }}
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--txt);
 font:14px/1.6 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1080px;margin:0 auto;padding:40px 24px 64px}}
h1{{font-size:26px;margin:0 0 6px;letter-spacing:-.3px}}
.sub{{color:var(--dim);font-size:13px;margin-bottom:28px}}
h2{{font-size:16px;margin:36px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}}
h2 span{{color:var(--dim);font-weight:400;font-size:13px;margin-left:8px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.kpi{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}}
.kpi .n{{font-size:26px;font-weight:650;letter-spacing:-.5px;line-height:1.2}}
.kpi .l{{color:var(--dim);font-size:12px;margin-top:4px}}
.kpi .h{{font-size:11px;margin-top:8px;color:var(--dim)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 20px}}
.brow{{display:grid;grid-template-columns:150px 1fr 130px;align-items:center;gap:12px;margin:9px 0}}
.blab{{font-size:13px;color:var(--dim)}}
.btrack{{height:20px;background:color-mix(in srgb,var(--line) 55%,transparent);border-radius:5px;overflow:hidden}}
.bfill{{height:100%;border-radius:5px;transition:width .6s}}
.bval{{font-size:13px;font-variant-numeric:tabular-nums;text-align:right}}
.muted{{color:var(--dim)}}
.rrow{{display:grid;grid-template-columns:70px 1fr 40px 210px;align-items:center;gap:10px;margin:6px 0}}
.rroot{{font-family:ui-monospace,Menlo,monospace;font-size:13px;color:var(--indigo);font-weight:600}}
.rtrack{{height:14px;background:color-mix(in srgb,var(--line) 55%,transparent);border-radius:4px;overflow:hidden}}
.rfill{{height:100%;background:linear-gradient(90deg,var(--indigo),var(--blue));border-radius:4px}}
.rnum{{font-size:12px;text-align:right;font-variant-numeric:tabular-nums}}
.rmean{{font-size:11.5px;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{text-align:left;font-weight:500;color:var(--dim);font-size:12px;padding:8px 10px;border-bottom:1px solid var(--line)}}
td{{padding:7px 10px;border-bottom:1px solid color-mix(in srgb,var(--line) 60%,transparent)}}
tr:last-child td{{border-bottom:none}}
.idx{{color:var(--dim);width:34px;font-variant-numeric:tabular-nums}}
.wd{{font-family:ui-monospace,Menlo,monospace;width:170px}}
.sp{{font-family:ui-monospace,Menlo,monospace;font-size:12.5px;width:210px}}
.zh{{color:var(--dim);font-size:12.5px}}
.tg{{width:70px;font-size:11.5px;color:var(--dim)}}
.pfx,.rt,.sfx{{padding:1px 3px;border-radius:4px;margin-right:1px}}
.pfx{{color:var(--amber);background:color-mix(in srgb,var(--amber) 13%,transparent)}}
.rt{{color:var(--indigo);font-weight:650;background:color-mix(in srgb,var(--indigo) 12%,transparent)}}
.sfx{{color:var(--green);background:color-mix(in srgb,var(--green) 13%,transparent)}}
tr.ok .tg{{color:var(--green)}} tr.no .tg{{color:var(--dim)}} tr.base .tg{{color:var(--blue)}}
.note{{background:color-mix(in srgb,var(--amber) 10%,transparent);border-left:3px solid var(--amber);
 border-radius:0 8px 8px 0;padding:12px 16px;font-size:13px;margin:14px 0;color:var(--txt)}}
.concl li{{margin:8px 0}}
.concl b{{color:var(--indigo)}}
.tagrow{{display:flex;flex-wrap:wrap;gap:8px}}
.chip{{border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:12.5px;background:var(--card)}}
.chip b{{font-variant-numeric:tabular-nums}}
.foot{{margin-top:36px;color:var(--dim);font-size:12px;text-align:center}}
</style></head><body><div class="wrap">

<h1>第 ① 步 · 数据质量看板</h1>
<div class="sub">ECDICT 770,611 条 → 5 万词候选表 &nbsp;·&nbsp; 目标：先确认数据够不够支撑"全词根扩展"</div>

<div class="kpis">
  <div class="kpi"><div class="n">{n:,}</div><div class="l">候选词</div><div class="h">全部带中文释义</div></div>
  <div class="kpi"><div class="n">{base:,}</div><div class="l">基础词（不切分）</div><div class="h">本身即学习起点</div></div>
  <div class="kpi"><div class="n">{split:,}</div><div class="l">成功切出词根</div><div class="h">精度 ≈{prec4}%</div></div>
  <div class="kpi"><div class="n">{len(roots)}</div><div class="l">覆盖词根数</div><div class="h">平均 {split/max(1,len(roots)):.1f} 词/根</div></div>
</div>

<h2>清洗漏斗 <span>每级保留多少</span></h2>
<div class="card">
{bar("ECDICT 原始", 770611, 770611, "var(--dim)", "100%")}
{bar("纯小写字母词", 285016, 770611, "var(--blue)", "37.0%")}
{bar("入选 5 万表", n, 770611, "var(--indigo)", "6.5%")}
</div>
<div class="note">剔除的 48.5 万条主要是：带空格/连字符/大写的词组与专名 <b>43.9 万</b>、人名地名 <b>3.7 万</b>、缩写 <b>0.9 万</b>。</div>

<h2>词根切分：覆盖率 vs 精度 <span>纯规则方案的天花板</span></h2>
<div class="two">
  <div class="card">
    <div style="font-size:13px;font-weight:600;margin-bottom:4px">词根 ≥3 字母 · 高覆盖</div>
    <div class="muted" style="font-size:12px;margin-bottom:12px">518 词根 / 6,459 词</div>
    {bar("可拆解词覆盖", 6459, dec, "var(--amber)", f"{6459/dec*100:.1f}%")}
    {bar("目检精度（%）", prec3, 100, "var(--red)")}
    <div class="muted" style="font-size:12px;margin-top:10px">假切分多：<code>start→sta</code>、<code>costa→sta</code>、<code>hypothesis→the</code></div>
  </div>
  <div class="card">
    <div style="font-size:13px;font-weight:600;margin-bottom:4px">词根 ≥4 字母 · 高精度 <span style="color:var(--green);font-size:11px">已采用</span></div>
    <div class="muted" style="font-size:12px;margin-bottom:12px">354 词根 / 3,590 词</div>
    {bar("可拆解词覆盖", 3590, dec, "var(--green)", f"{3590/dec*100:.1f}%")}
    {bar("目检精度（%）", prec4, 100, "var(--green)")}
    <div class="muted" style="font-size:12px;margin-top:10px">代价：覆盖从 17.3% 降到 9.6%，只有 3,590 词可用</div>
  </div>
</div>
<div class="note"><b>结论：</b>3 字母词根（sta / par / mon / the / tri / mar）在词源学上成立，但构词上极度泛化。
把下限提到 4 字母，精度 66%→86%，覆盖 6.5k→3.6k。<b>纯规则方案最多做到 3,600 词、86% 精度</b>，
再往上必须换成人工核验过的切分数据（Wiktionary 模板 / MorphoLex）。</div>

<h2>派生词最多的 20 个词根 <span>页面"词根列"的数据基础</span></h2>
<div class="card">
{''.join(rootbar(it) for it in top_roots)}
</div>

<h2>词频分布 &amp; 考试标签</h2>
<div class="two">
  <div class="card">
    <div class="muted" style="font-size:12px;margin-bottom:10px">按 ECDICT COCA/BNC 排名</div>
    {''.join(bar(k, v, n, "var(--indigo)", f"{v/n*100:.0f}%") for k, v in bstat)}
  </div>
  <div class="card">
    <div class="muted" style="font-size:12px;margin-bottom:10px">带考试标签的词数（学习价值信号）</div>
    <div class="tagrow">
    {''.join(f'<div class="chip">{TAGNAME.get(k,k)} <b>{v:,}</b></div>' for k, v in tag_cnt.most_common())}
    </div>
    <div class="muted" style="font-size:12px;margin-top:14px">词性覆盖 {sum(v for _,v in pos_cnt):,} / {n:,}：
    {', '.join(f'{k or "空"} {v:,}' for k, v in pos_cnt)}</div>
  </div>
</div>

<h2>切分抽查 <span>18 个已切分 + 6 个基础词 + 6 个未切出，颜色区分 前缀 / 词根 / 后缀</span></h2>
<div class="card" style="padding:6px 14px">
<table><thead><tr><th>#</th><th>单词</th><th>切分</th><th>中文释义</th><th>状态</th></tr></thead>
<tbody>{''.join(srow(i, r) for i, r in enumerate(sample, 1))}</tbody></table>
</div>

<h2>这次摸底得到的三条结论</h2>
<div class="card concl"><ol>
<li><b>词表和释义够用。</b>5 万词 100% 有中文释义、86.9% 有词性、88% 是词元（非屈折形式），
高考 3,543 / 四级 3,794 / 六级 5,343 / 考研 4,782 —— 作为学习产品的底表可以直接用。</li>
<li><b>切分不够用，这是真正的瓶颈。</b>ECDICT 自带的 <code>wordroot.txt</code> 只有 423 个词根，
是"词源学词典"而非"构词法词典"，纯规则切分只能覆盖 3,590 词（86% 精度）。
距离"扩展到所有单词"还差一个数量级。</li>
<li><b>第 ② 步必须换数据源。</b>要用 Wiktionary 的每词形态学模板 + MorphoLex（人工核验切分），
规则切分退化为兜底。否则词根列会大量出现 <code>start→sta</code> 这类错误引导。</li>
</ol></div>

<div class="foot">生成于 词根实验室 · build_candidates.py + make_dashboard.py</div>
</div></body></html>"""

open(os.path.join(OUT, "数据质量看板.html"), "w", encoding="utf-8").write(H)
print("OK", os.path.join(OUT, "数据质量看板.html"), f"{len(H)/1024:.0f} KB")
