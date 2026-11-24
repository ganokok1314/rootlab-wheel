---
name: english-word-root-splitter
description: 按字根表与权威词典词源对英文单词做批量构词拆分（前缀/词根/后缀/词典词干）的工作流。当用户要求对英文词表做词根拆分、字根分析、构词分析，或要求两名代理并行拆分并逐词验收、不合格打回重做时使用。支持五状态判定、词典证据链、拼写拼回校验；默认只拆分不讲解。
agent_created: true
---

# 英语单词字根拆分（v3.3 工作流）

## 用途

按用户提供的字根表与权威词典词源，对英文词表逐一做构词拆分。核心是「两名 hy4-flash 代理并行拆分 → 主理人机械＋人工验收 → 不合格打回原代理重做 → 验收合格才发下一批」。默认只输出拆分，不输出讲解（用户明确要求时再启用讲解）。

## 何时使用

- 用户给出英文单词列表（如 `word500.txt`）并要求「拆分 / 构词分析 / 词根拆分」。
- 用户要求「唤起 2 名代理并行执行」「按我的要求验收，不合格重做」「合格才发下一批」。
- 用户追问某词为何不拆、要求修改拆分规则、要求补充字根表词元。

## 核心铁律（最高优先级）

> **凡在权威词典中查到明确词源的词，都可以分拆，而且必须拆好。**

- 查到词源即按词源拆开，成分/含义/来源类型/词典证据（`evidence`）齐全；「查到词源却拒绝拆分」＝违规，验收直接打回。
- 通道①（字根表内词元）与通道②（权威词典明确写出的词干）**地位平等**；「词干不在字根表」不再是否决理由。
- 词典标 probably／存疑仍可拆，但 `reason` 必须如实写明存疑点，不得编造精确义。
- 字母碎片禁令仍有效：词典给整体词干（如 `agger`）就整体用，不得切成表里碰巧存在的碎片（`ag`+`ger`）。
- 准确性优先于拆分率；不确定标 `NEEDS_REVIEW`，不猜。

## 工作流

1. **准备材料**：读词典与词元表。词元表来自 `references/roots_table_v2.txt`（通道①：字根 723 / 变体 157 / 前缀 138 / 后缀 117）。若用户提供新的字根表 xlsx，用 openpyxl 导出为同样四段纯文本。
2. **提取批次**：运行 `python3 scripts/extract_batch.py --dictionary <词典.txt> --start <起始序号> --count 20 --outdir <工作目录>`，生成两名代理的派发词表（各 10 词）。
3. **分发任务**：把 `assets/代理任务模板_v3.txt` 中的 `{{RULES}}`、`{{LEXICON}}`、`{{WORDS}}`、`{{OUT}}` 替换后，用两个 `Agent` 调用并发发给两名 `model="hy4-flash"` 代理，各 10 词。`name` 用 `splitter_a_bN` / `splitter_b_bN` 便于后续 resume 打回。
4. **机械验收**：运行 `python3 scripts/validate_batch.py --inputs <代理A.json> <代理B.json> --lexicon references/roots_table_v2.txt --words <派发词表A.txt> <派发词表B.txt> [--expect <预期状态.json>]`。校验覆盖：词序、字段、五状态、拼写拼回、词元在表、通道②证据、无讲解字段、状态一致性。
5. **人工复核**：逐词检查三重门槛第③条、铁律执行（该拆却没拆）、同形异源、字母碎片、存疑如实注明。甄别脚本误报（词尾 e 脱落、含义表述差异）后再决定是否返工。**只打回不合格词给原代理 resume**，其余原样保留。
6. **合并交付**：运行 `python3 scripts/render_result.py --inputs <代理A.json> <代理B.json> --output <成果.json> --md <成果.md> --start <起始序号> --title "第 N 批 21–40 词 · 构词拆分"`。确认全部合格后 present_files 交付；**本批未合格前不发下一批**。

## 判定口径速查

- **五状态**：`ANALYZED`（三重门槛全过）｜`NEEDS_REVIEW`（表外成分/待确认规则）｜`HISTORICAL`（词典只给来源语言、未写出可辨认成分，或民间词源/字母硬拆）｜`COMPOUND`（无权威词源或词源存疑的复合词）｜`NOT_ANALYZABLE`（单纯词/专名/音译名/纯屈折）。
- **三重门槛**：① 按实际拼写切分、各段拼回吻合（词尾不发音 `-e` 例外；`-ate`+`-ed`→`-at`、`dine`+`-er`→`din` 等脱落须在 `form` 体现）；② 每词元满足通道①或②；③ 词源证据证明该词元在现代构词中承担所标含义（一票否决）。
- **通道②证据格式**：`source="权威词典词源"` 且必填 `evidence{dictionary, entry, note}`；词典白名单见规则 §1，Etymonline 须注明词条。
- **同形异源**：`col` 大肠≠耕种；`ten` 持有≠`tend` 拉伸；`enter` 肠≠`entre-`；`port` 运送≠大门；`fest` 节日≠`-festus`（manifest 用词典「抓/击」义，且词干须写 `mani-` 才能拼回）；`caut` 燃烧≠precaution 的「小心」。
- **屈折/派生后缀（v3.3）**：`-ing`/`-ed`/`-er`/`-ly`/`-s`/`-es` 必须拆出并计入 `morphemes`，不得以「语法标记」为由不拆（freezing=freeze+-ing、sitting=sit+-ing、sitted=sit+-ed、locker=lock+-er）。
- **讲解**（仅用户要求时）：≤30 汉字、口语化、禁验收行话；暂不拆分的词不得做半截合成。

## 资源

- `references/拆分规则v3.md`：完整规则 v3.3（第 0 条铁律、§0.2 改判条款、五状态、验收清单、第一批判定表与三词规格）。**规则唯一来源**，与模板冲突时以它为准。
- `references/roots_table_v2.txt`：通道①词元表（四段纯文本），代理必读、用 Grep 逐项核验。
- `references/字根表补录清单.md`：A 类 27 条补录的权威依据（Merriam-Webster `-ious`、Etymonline 等），用于回答「为何补录」「为何不补」。
- `references/workflow_notes.md`：本工作流的实测经验——常见误报、返工模式、Windows 环境坑。
- `assets/代理任务模板_v3.txt`：代理分发正文模板（含占位符）。
- `assets/字根表补录清单.xlsx`：按原表列结构生成的可追加清单。
- `assets/examples/`：前两批已验收成果，作为输出格式示范。
- `scripts/`：上述三个通用脚本，可直接执行、无需读入上下文。

## 验收清单（交付前逐项确认）

- 词数齐全、顺序与词典一致；每个词都有结果（含暂不拆分）。
- ANALYZED 的 `split`、`morphemes`、`reason` 一致，拼写严格拼回；通道②词元均有真实词典证据。
- 非 ANALYZED 一律 `split="暂不拆分"`、`morphemes=[]`、`reason` 写明原因。
- 无 `teacher_explanation`（本批只拆分时）；无字母碎片硬拆、无同形异源混用。
- 本批全部合格后才交付，未激活下一批。
