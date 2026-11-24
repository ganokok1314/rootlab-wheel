# 数据契约 · 词库 SQLite Schema（v1）

> 架构师维护。数据层（data-engineer）与 App（flutter-dev）都以此为准；变更需 bump 版本并通知全组。

## 产物

| 库 | 路径 | 用途 | 打开方式 |
|---|---|---|---|
| 全量词库 | `端侧词库/out/lexicon.db` | 上游生产产物，建库源 | 可写（仅数据层脚本） |
| 随包词库 | `rootlab_flutter/assets/db/lexicon100.db` | App 内置 100 词 | 复制到应用目录后 `readOnly: true` |
| 学习记录 | 运行时 `user.db` | 进度/收藏/复习/设置 | 可写，永不入库 |

版本标记：`assets/db/version.txt`。内容结构变化必须 bump；App 启动比对后决定是否重新复制。

## 表结构（`lexicon100.db`）

### `words` — 词条主表（100 行）

| 字段 | 类型 | 说明 |
|---|---|---|
| seq | INTEGER PK | 1..100，学习与转盘顺序 |
| word_id | TEXT UNIQUE | 稳定 ID，如 `W000103` |
| lemma | TEXT | 词形 |
| pos / ipa / syllables | — | 词性 / 音标 / 音节数 |
| grade_band / freq_rank | — | 年级段 / 词频排名 |
| meaning_zh | TEXT | 词典中文释义（前 3 义项） |
| audit_seg | TEXT | 审核后切分，如 `be- + come` |
| verdict | TEXT | `pass` / `fix` / `whole` |
| reason / principles | TEXT | 审计判据与拆分原则 |
| kind | TEXT | `split` / `whole` |
| synthesis / derivation / narrative | TEXT | 合成义 / 推导义 / 讲解文案 |
| example | TEXT | 词典例句（可空） |

### `word_parts` — 词元分段

`word_id + part_index` 主键；`surface` 词面、`gloss` 中文原义、`role ∈ {prefix, root, suffix, whole}`。

### `word_extensions` — 引申义

`word_id + ext_index` 主键；`text` 引申义文案。

### `word_morphemes` — 词元倒排索引

`word_id + form + part_index`；用于「点扇区看同词元关联词」。

### `morphemes` — 词元字典

`form` 主键（去连字符规范形）；`display` 带连字符写法；`gloss` / `role` / `word_count`。

### `meta` — 元信息

`key → value`，记录生成时间、来源版本等。

## 不变式（写测试/审查时核对）

1. `words` 恰好 100 行，seq 连续 1..100。
2. 每个 `word_id` 在 `word_parts` 至少 1 行；`part_index` 从 0 连续。
3. `word_morphemes.form` 必须能在 `morphemes` 中找到。
4. `verdict` 分布基线：pass 77 / fix 10 / whole 13（审核定稿后冻结）。
5. 随包库只读；`user.db` 独立，升级内容库不影响它。
