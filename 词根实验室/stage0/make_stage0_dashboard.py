#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""从 stage0_graded.csv 生成阶段 0 可行性看板（单文件 HTML，无外部依赖）"""
import csv, os, html
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "stage0_graded.csv"), encoding="utf-8-sig")))
n = len(rows)

G = Counter(r["grade"] for r in rows)
A, Am, B, Bm, C, D = G["A"], G["A-"], G["B"], G["B-"], G["C"], G["D"]
usable = A + B
soft = A + Am + B + Bm

# 频段
BUCKETS = ["1-3k", "3k-10k", "10k-20k", "20k-50k"]
bk = defaultdict(Counter)
for r in rows:
    bk[r["bucket"]][r["grade"]] += 1

# 构词类型
kinds = Counter(r["kind"] for r in rows if r["grade"] in ("A", "B", "A-", "B-") and r["kind"])

# 命中语言
def hit_lang(chain):
    import re
    m = re.findall(r"([A-Z][A-Za-z\- ]+?):[^\[]*\[(HIT|atom)\]", chain)
    return m[-1][0].strip() if m else ""

langs = Counter(hit_lang(r["chain"]) for r in rows if r["status"] == "ancestor")
HIGH = {"Latin", "French", "Ancient Greek", "Old French", "Middle French", "Italian", "Spanish"}
LOW = {"Middle English", "Old English", "Middle Dutch", "Old Dutch", "Old High German", "Middle High German"}

# 状态
st = Counter(r["status"] for r in rows)


def bar(label, val, total, color, note=""):
    pct = val / total * 100 if total else 0
    return f"""<div class="brow"><div class="blab">{label}</div>
    <div class="btrack"><div class="bfill" style="width:{max(pct,0.4):.2f}%;background:{color}"></div></div>
    <div class="bval">{val:,}<span class="muted"> · {pct:.1f}%</span></div></div>"""


def seg(word, spans, cls_list):
    """按区间给词面上色"""
    out, pos = [], 0
    for (s, e), cls in zip(spans, cls_list):
        if s > pos:
            out.append(html.escape(word[pos:s]))
        out.append(f'<span class="{cls}">{html.escape(word[s:e])}</span>')
        pos = e
    if pos < len(word):
        out.append(html.escape(word[pos:]))
    return "".join(out)


def parse_spans(txt, word):
    import re
    sp = []
    for m in re.finditer(r"\[(\d+),(\d+)\)", txt or ""):
        sp.append((int(m.group(1)), int(m.group(2))))
    return sp


def case(word, parts, spans_txt, note, kind, cls_map):
    r = next((x for x in rows if x["word"] == word), None)
    spans = parse_spans(spans_txt, word)
    if spans:
        vis = seg(word, spans, cls_map[:len(spans)])
    else:
        vis = html.escape(word)
    chip = "".join(f'<span class="c{cls_map[i]}">{html.escape(p.strip())}</span>'
                   for i, p in enumerate(parts.split("+")))
    return f"""<div class="case">
      <div class="cword">{vis}</div>
      <div class="cparts">{chip}</div>
      <div class="cnote">{note}</div>
      <div class="ckind">{html.escape(kind)}</div>
    </div>"""


CHAIN = [
    ("exist", ["English exist", "der", "French exister", "der", "Latin existō", "lemma", "exsistō"], "ex- + sistō"),
    ("consist", ["English consist", "uder", "Latin consistō"], "con- + sistō"),
    ("resist", ["English resist", "inh", "Middle English resisten", "der", "Latin resistō"], "re- + sistō"),
    ("correct", ["English correct", "bor", "French correct", "lbor", "Latin correctus", "lemma", "corrigō"], "con- + regō"),
    ("submit", ["English submit", "inh", "Middle English submitten", "bor", "Latin submittere", "lemma", "submittō"], "sub- + mittō"),
]


def chain_html(word, steps, res):
    cells = []
    for i, s in enumerate(steps):
        if s in ("der", "bor", "inh", "uder", "lbor", "lemma"):
            cells.append(f'<span class="arrow">{s}</span>')
        else:
            cls = "node-hit" if i == len(steps) - 1 else "node"
            cells.append(f'<span class="{cls}">{html.escape(s)}</span>')
    cells.append(f'<span class="arrow">=</span><span class="res">{html.escape(res)}</span>')
    return f'<div class="chain"><span class="cw">{word}</span>{"".join(cells)}</div>'


cases = [
    case("exist", "ex- + sistō", "[0,2) [2,5)", "s 脱落：xs → x，词面只写一个", "B · 回溯拉丁 + 对齐成功", ["pfx", "rt"]),
    case("illegal", "il- + legal", "[0,2) [2,7)", "surf 直接给共时分析，比词源 lex+-ālis 有用", "A · 英语内部构词", ["pfx", "rt"]),
    case("consist", "con- + sistō", "[0,3) [3,7)", "sistō 剥词尾 ō → sist，完全对齐", "B · 回溯拉丁 + 对齐成功", ["pfx", "rt"]),
    case("receive", "re- + capiō", "", "capiō ↔ ceive，字符级不可对齐 → 需词根变体表", "B- · 拆解正确但对不上词面", ["pfx", "rt"]),
]

kpi = f"""
<div class="kpis">
  <div class="kpi"><div class="n">{st['local']+st['ancestor']}</div><div class="l">拿到构词结构的词</div>
    <div class="h">local {st['local']} + 回溯 {st['ancestor']} · {(st['local']+st['ancestor'])/n*100:.1f}%</div></div>
  <div class="kpi"><div class="n" style="color:var(--indigo)">{usable}</div><div class="l">高价值可用（A+B）</div>
    <div class="h">能对齐到英语词面 · {usable/n*100:.1f}%</div></div>
  <div class="kpi"><div class="n" style="color:var(--amber)">{soft}</div><div class="l">含降级可用</div>
    <div class="h">A+A-+B+B- · {soft/n*100:.1f}%</div></div>
  <div class="kpi"><div class="n">{st['atom']}</div><div class="l">本身就是原子词元</div>
    <div class="h">无拆解需求 · {st['atom']/n*100:.1f}%</div></div>
</div>"""

grade_bars = (
    bar("A 英语内部构词 · 对齐成功", A, n, "var(--green)")
    + bar("B 回溯拉丁/法语 · 对齐成功", B, n, "var(--blue)")
    + bar("A- 英语内部构词 · 对不齐", Am, n, "color-mix(in srgb,var(--green) 45%,var(--line))")
    + bar("B- 回溯拉丁 · 对不齐", Bm, n, "color-mix(in srgb,var(--blue) 45%,var(--line))")
    + bar("C 回溯中古/古英语 · 教学价值低", C, n, "var(--amber)")
    + bar("D 不可用 · 原子/重构/断链", D, n, "color-mix(in srgb,var(--dim) 40%,var(--line))")
)

bucket_rows = ""
for b in BUCKETS:
    c = bk[b]
    tot = sum(c.values())
    bucket_rows += (f'<tr><td class="wd">{b}</td><td>{tot}</td><td class="g">{c["A"]}</td>'
                    f'<td class="b">{c["B"]}</td><td>{c["A-"]}</td><td>{c["B-"]}</td>'
                    f'<td>{c["C"]}</td><td>{c["D"]}</td>'
                    f'<td class="rate">{(c["A"]+c["B"])/tot*100:.1f}%</td></tr>')

kind_rows = "".join(f'<tr><td class="wd">{html.escape(k)}</td><td>{v}</td></tr>'
                    for k, v in kinds.most_common())

lang_rows = ""
for k, v in langs.most_common(10):
    tag = "高价值" if k in HIGH else ("低价值" if k in LOW else "其它")
    cls = "g" if tag == "高价值" else ("warn" if tag == "低价值" else "muted")
    lang_rows += f'<tr><td class="wd">{html.escape(k or "(未知)")}</td><td>{v}</td><td class="{cls}">{tag}</td></tr>'

chains = "".join(chain_html(*c) for c in CHAIN)

html_out = f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>阶段 0 · Wiktionary 可行性验证</title><style>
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
.brow{{display:grid;grid-template-columns:230px 1fr 110px;align-items:center;gap:12px;margin:9px 0}}
.blab{{font-size:13px;color:var(--dim)}}
.btrack{{height:20px;background:color-mix(in srgb,var(--line) 55%,transparent);border-radius:5px;overflow:hidden}}
.bfill{{height:100%;border-radius:5px;transition:width .6s}}
.bval{{font-size:13px;font-variant-numeric:tabular-nums;text-align:right}}
.muted{{color:var(--dim)}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th{{text-align:left;font-weight:500;color:var(--dim);font-size:12px;padding:8px 10px;border-bottom:1px solid var(--line)}}
td{{padding:7px 10px;border-bottom:1px solid color-mix(in srgb,var(--line) 60%,transparent)}}
tr:last-child td{{border-bottom:none}}
.wd{{font-family:ui-monospace,Menlo,monospace}}
.g{{color:var(--green);font-weight:600}} .b{{color:var(--blue);font-weight:600}}
.warn{{color:var(--amber)}} .rate{{font-variant-numeric:tabular-nums;font-weight:600}}
.cases{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.case{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px}}
.cword{{font-family:ui-monospace,Menlo,monospace;font-size:24px;font-weight:600;letter-spacing:.5px;margin-bottom:10px}}
.cparts{{font-family:ui-monospace,Menlo,monospace;font-size:13px;margin-bottom:8px;display:flex;gap:2px;flex-wrap:wrap}}
.cparts span{{padding:2px 6px;border-radius:5px;font-size:12px}}
.cpfx{{color:var(--amber);background:color-mix(in srgb,var(--amber) 14%,transparent)}}
.crt{{color:var(--indigo);background:color-mix(in srgb,var(--indigo) 13%,transparent)}}
.cnote{{font-size:12.5px;color:var(--dim);line-height:1.55}}
.ckind{{font-size:11px;margin-top:8px;color:var(--dim);border-top:1px dashed var(--line);padding-top:7px}}
.pfx{{color:var(--amber);background:color-mix(in srgb,var(--amber) 14%,transparent);padding:1px 3px;border-radius:4px}}
.rt{{color:var(--indigo);font-weight:650;background:color-mix(in srgb,var(--indigo) 13%,transparent);padding:1px 3px;border-radius:4px}}
.chain{{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:9px 0;
 border-bottom:1px solid color-mix(in srgb,var(--line) 60%,transparent);font-size:12.5px}}
.chain:last-child{{border-bottom:none}}
.cw{{font-family:ui-monospace,Menlo,monospace;font-weight:600;width:88px}}
.node{{background:color-mix(in srgb,var(--line) 45%,transparent);border-radius:6px;padding:2px 8px;font-family:ui-monospace,Menlo,monospace}}
.node-hit{{background:color-mix(in srgb,var(--green) 16%,transparent);color:var(--green);
 border-radius:6px;padding:2px 8px;font-family:ui-monospace,Menlo,monospace;font-weight:600}}
.arrow{{color:var(--dim);font-size:11px;font-family:ui-monospace,Menlo,monospace}}
.res{{margin-left:auto;font-family:ui-monospace,Menlo,monospace;font-weight:600;color:var(--indigo)}}
.note{{background:color-mix(in srgb,var(--amber) 10%,transparent);border-left:3px solid var(--amber);
 border-radius:0 8px 8px 0;padding:12px 16px;font-size:13px;margin:14px 0}}
.ok{{background:color-mix(in srgb,var(--green) 9%,transparent);border-left:3px solid var(--green);
 border-radius:0 8px 8px 0;padding:12px 16px;font-size:13px;margin:14px 0}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.concl li{{margin:9px 0}}
.concl b{{color:var(--indigo)}}
.foot{{margin-top:36px;color:var(--dim);font-size:12px;text-align:center}}
@media(max-width:820px){{.kpis{{grid-template-columns:1fr 1fr}}.cases,.two{{grid-template-columns:1fr}}
 .brow{{grid-template-columns:1fr}}.chain{{font-size:11.5px}}}}
</style></head><body><div class="wrap">

<h1>阶段 0 · Wiktionary 可行性验证</h1>
<div class="sub">500 词分层抽样 · kaikki.org 单词条 JSONL · 2026-11-22</div>

{kpi}

<h2>一、分级结果 <span>拆解价值取决于「成分能否映射到现代英语词面」</span></h2>
<div class="card">{grade_bars}</div>
<div class="note"><b>关键读法</b>：A+B 才是真正能用于教学的拆解（能逐段高亮）。
A-/B- 是"拆解正确但拼写对不上"，C 是"追溯到了中古英语、现代看不出关系"，D 里大部分本来就是原子词。</div>

<h2>二、按词频分层 <span>低频词反而更好拆</span></h2>
<div class="card"><table>
<tr><th>频段</th><th>词数</th><th>A</th><th>B</th><th>A-</th><th>B-</th><th>C</th><th>D</th><th>A+B 率</th></tr>
{bucket_rows}
</table></div>
<div class="note">最高频的 3000 词里混了大量基础词（make / take / water），它们本身就是原子；
中低频词多是拉丁借词的派生词，构词痕迹反而清晰。这符合"词元教学"的定位——<b>基础包不该塞满原子词</b>。</div>

<h2>三、回溯链路实测 <span>借词能一路追到拉丁语词素</span></h2>
<div class="card">{chains}</div>
<div class="ok"><b>链路终点判断准确</b>：<code>sistō</code> / <code>ferō</code> / <code>dō</code> 这类本身无拆解的，正是要找的原子词元。
技术上靠 <code>senses[].form_of</code> 解决不规则变位（<code>correctus → corrigō</code> 规则推不出来，但数据里有）。</div>

<h2>四、四个典型案例 <span>为什么"有拆解"不等于"能用"</span></h2>
<div class="cases">{''.join(cases)}</div>
<div class="note"><b>receive 是最大的一块硬伤</b>：<code>capiō</code> 经法语转写成 <code>ceive</code>，字符级不可对齐。
这类占 11%（55/500），拆解本身正确，但学习者看不出关系。<b>必须靠词根变体表</b>（capiō → cap/cep/ceiv/cip）才能落地。</div>

<h2>五、数据构成</h2>
<div class="two">
  <div class="card"><table>
  <tr><th>构词类型（可用部分）</th><th>词数</th></tr>{kind_rows}
  </table></div>
  <div class="card"><table>
  <tr><th>回溯命中语言</th><th>词数</th><th>教学价值</th></tr>{lang_rows}
  </table></div>
</div>

<h2>六、结论</h2>
<div class="card concl"><ul>
<li><b>方案成立</b>：Wiktionary 能给结构、给成分、给释义（<code>t2=</code> 参数），借词回溯链路通畅。</li>
<li><b>重心要改</b>：真正的瓶颈不是"有没有拆解"（66% 有），而是<b>"拉丁语成分 ↔ 英语词面"的映射</b>（只有 44% 对得上）。</li>
<li><b>98% 是二元拆解</b>：要拿到 <code>un + believ + able</code> 必须递归展开，且<b>只展开词基、不展开词缀</b>（否则 <code>-ness</code> 会被当成"海角 ness"）。</li>
<li><b>词根变体表是核心资产</b>：约 1050 个形态（423 词根 / 269 个多形态），规模可人工抽检。建好它，B 类能从 2.2% 提到接近 100%。</li>
<li><b>发布要分级</b>：A/B 可用，C/D 走"整词模式"（正常显示单词释义，不显示拆解）。宁可少显示，不可错显示。</li>
</ul></div>

<div class="foot">数据源：kaikki.org（Wiktionary CC BY-SA 4.0）· 样本：5 万词表四层各 125 词</div>
</div></body></html>"""

outp = os.path.join(HERE, "阶段0看板.html")
open(outp, "w", encoding="utf-8").write(html_out)
print("OK", outp, len(html_out), "bytes")
print(f"A={A} B={B} A-={Am} B-={Bm} C={C} D={D}  可用={usable} ({usable/n*100:.1f}%)")
