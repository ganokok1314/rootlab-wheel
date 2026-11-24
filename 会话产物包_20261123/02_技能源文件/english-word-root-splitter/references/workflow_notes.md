# 工作流实测经验（源自前两批 40 词的完整迭代）

## 规则演进（理解「为什么这样判」）

| 版本 | 关键变化 |
|---|---|
| v1 | 只用字根表，表外成分一律不拆；代理讲解把验收行话讲给学生，被打回重做。 |
| v2 | 加「三重门槛」；五状态；补录 A 类 27 条权威词元（`-ious`、`-itis`、`-opsy`、`tort`、`tens/tain/tin` 等）；同形异源清单。 |
| v3 | 放开复合词：有权威词典词源即可拆（`postwar`/`overtake`/`whichever`）；通道②+`evidence`。 |
| v3.1 | 用户原话升为第 0 条铁律：「凡在权威词典中查到明确词源的词，都可以分拆，而且必须拆好」。 |
| v3.2 | 整体借词/历史关联词也按词典词源拆（`intensify`/`exaggerate`/`manifest`）；`HISTORICAL` 收窄。 |

**教训**：用户多次「修改规则」的方向都是**在权威词源证据充分时放宽**，但「准确性优先、错误拆分比不拆分更严重」这条底线从未变。遇到边界词，先查权威词典再判，不要凭字母相似。

## 验收脚本的常见误报（务必人工甄别后再打回）

1. **词尾 e 脱落导致 form ≠ table_form**：`-ate` 接 `-ed` → form 写 `at`（educated）；`dine` 接 `-er` → form 写 `din`（diner）。拼回校验要按 form 拼，不要按 table_form 拼。
2. **同形词元一对多**：如 `col` 在 v2 表里有「大肠」和「耕种」两条，字典索引取后者会误报 `colitis` 含义不符。词元索引必须一对多，且取义要按该词真实来源。
3. **含义表述差异**：表中义「与…有关的」，代理写「与…有关的；…的」属表述问题，合并时规范化即可，不必返工。
4. **词尾不发音 -e 例外**：`upgrade` = `up`+`grad`，拼回 `upgrad`，原词多一个不发音 e，规则允许。
5. **通道②词元全在表**：如 `intensify` 三词元全在表内，不强求通道②证据；只有走通道②的词元才必须有 `evidence`。

## 已发生的真实返工（写代理打回指令时参考）

- **educated**（第 2 批）：`e+duc+ate+ed` 拼成 `educateed` → 第三段 form 改 `at`，`table_form` 保留 `-ate`。
- **vulnerability**（第 2 批）：`-ity` 不在 v2 表却标通道① → 改通道②并补 Etymonline `-ity` 词条证据；`-able`→`abil` 的形态处理原本就是对的。
- **diner**（第 2 批）：`dine+er` 拼成 `dineer` → form 改 `din`，`table_form` 保留 `dine`。
- **manifest**（第 1 批 v3.2）：`man+fest` 拼成 `manfest` → 拉丁 `manus` 在复合中用结合词干 `mani-`（u→i），正确切分 `mani`+`-fest`。
- **讲解文案**（第 1 批 v1）：「字根表/表外/词元/别硬拆」等验收行话进了课堂讲解，且暂不拆分的词做半截合成 → 全部重写。讲解启用时务必强调这条。

## 权威词源核实要点

- 首选 Etymonline 一手词条（`https://www.etymonline.com/word/<词>`），`WebFetch` 直接抽取构词成分与年代；涉及存疑点（如 `manifest` 的 `-festus`）交叉核对 OED/AHD，并在 `reason` 如实写明。
- 词典写 "probably / apparently / not so clear" 时**仍拆**，但不得编造精确义。
- 词典给整体词干就整体用：`agger` 不切 `ag`+`ger`；`creat` 不硬套 `cre`；`sophomore` 的「wise fool」是民间词源，真实来源 `sophister/sophumer`。
- 词典只给来源语言、未写出可辨认成分（如 `skeleton`），才保留 `HISTORICAL`。

## 文件处理注意

- 生成 Markdown 表格时，词元中的 ` | `（如 `tend | tens`）会破坏列，显示层替换为 `/`；不要用跨行正则后处理 Markdown（曾把表格改坏），改为从 xlsx 单一数据源重建。
- Python 在 Windows 用 `open(p,'w')` 写 `\n` 会变 CRLF；生成清单给 `xargs -d '\n'` 时要 `newline=''` 或 `tr -d '\r'`。
- 资料库原表《英文字根表.xlsx》至今**未改动**；补录清单只生成了可追加文件，写回需用户明确确认。
