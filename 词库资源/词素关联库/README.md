# 英语语素关联数据库

本目录根据全量词根拆分表 `../full-word-roots.csv` 统计词根、前缀、后缀、组合形式与单词的关联，并把同一语素的字母/拼写变体合并为一条。源宽表（`full-word-roots.*`、`sample-word-roots.*`）未被修改。

## 文件

| 文件 | 说明 |
|------|------|
| `morpheme-relations.sqlite` | 主数据库（SQLite） |
| `prefixes-suffixes.csv` / `.xlsx` | 前缀、后缀、组合形式：规范形、变体、含义、衍生词数、最多 10 个例词 |
| `roots.csv` / `.xlsx` | 词根一览（xlsx 含 `root_words` 明细表） |
| `root-words.csv` | 词根全部衍生词明细（root_id, word, form, position） |
| `families.tsv` | 预定义变体家族（建库脚本读取） |
| `README.md` | 本说明 |
| `build_morpheme_db.py` | 建库脚本（可复现） |

## 规模

- 源词条：38,309（语素出现次数 75,427）
- 语素总条数：**15,260**
- 按类型：前缀 106；后缀 412；词根 14,674；组合形式 68
- 含 2 个及以上拼写变体的语素：**107** 组（其中来自预定义变体家族的 82 组）

## 合并规则

把同一语素因同化、拼写变体或词干交替形成的不同形式合并为一条，并给出规范形、全部变体和简短中文基本义。

**必须是同一语素的形式变体，不是偶尔形似的不同语素。** 主要原则：

1. **用含义区分同形异义语素**：如 `in-`/`im-`/`il-`/`ir-` 分成「向内、入」与「不、无」两条；`-er` 分成施事/工具后缀与比较级（比较级不与 `-or` 合并）；`tent` 按「持、握」并入 `ten/tain`，按「伸、张」并入 `tend/tens`。
2. **前缀同化族**（在含义一致时合并）：`in-/im-/il-/ir-`（否定与向内各一条）；`ad-/ac-/af-/ag-/al-/ap-/ar-/as-/at-`（本表中 `an-` 多为希腊语否定，不并入 `ad-`）；`con-/com-/col-/cor-/co-`；`sub-/suc-/suf-/sug-/sum-/sup-/sus-/su-`（本表 `sur-` 几乎都是「在上、超」，与 `sub-` 不是同一语素，单独成条）；`ex-/e-/ef-/ec-`（「出、向外」；电子义 `e-` 如 e-book 另条）；`ob-/oc-/of-/op-`；`syn-/sym-/syl-/sys-`；以及 `en-/em-`、`dis-/dif-/di-`（分开/否定，与「二、两」的 `di-` 分开）、`ab-/abs-`、`trans-/tra-`、`anti-/ant-`、`a-/an-`（希腊语否定）等。
3. **后缀变体**：`-ion/-tion/-sion/-ation/-ition`；`-able/-ible`；`-ant/-ent`；`-ance/-ence`；`-ize/-ise`；施事 `-er/-or`（比较级 `-er` 另条）；以及 `-ous/-ious/-eous`、`-ify/-fy`、`-s/-es` 等明显拼写变体。
4. **词根/词干交替**：`cap/capt/cip/ceive/cept`；`ten/tain/tent`；`dict/dic`；`duc/duce/duct`；`scrib/script`；`spect/spic`；`tend/tens/tent`；`fac/fact/fic/fect`；`pon/pos/posit`；`mit/miss`；`vert/vers`；`pend/pens`；`claim/clam`；`ceed/cede/cess` 等。同一语素在表中带或不带连字符（如 `-ceive` 与 `ceive`）一律合并。
5. **不合并**仅外形相似的不同语素，例如：`un-` 与否定 `in-`；比较级 `-er` 与施事 `-er`；`sur-`（在上）与 `sub-`；`an-`（希腊语「非」）与 `ad-`。
6. 同一形式仅大小写不同时，记作一个变体（保留出现最多的大小写）。

源表对个别语素的标注并不总是精确（例如部分 `a-` 被标成「非、无」，但 `ablaze`、`alive` 实为「在、处于」；`inspire` 被拆成 `spire`「尖塔」而非「呼吸」）。建库时对能用含义或词形可靠区分的情况做了分流，但**不改写源表的切分**。

## 列出单词的规则

- **前缀、后缀、组合形式**：每个列出最多 **10** 个例词（不足 10 个则全部列出）。优先单词语、常见、切分清晰、能看出该语素作用的词，并尽量覆盖不同变体；全部派生词仍写入数据库 `morpheme_words`，例词以 `is_example=1` 标记。
- **词根**：列出该词根的 **全部** 衍生词，一个不漏（见 `root-words.csv` 与 xlsx 的 `root_words` 表）。
- 全部按「衍生词数量从多到少」排序，数量相同则按规范形字母序（再按含义）。
- 一个单词可属于多个语素（如 `reconstruction` 同时属于 `re-`、`con-`、`stru/struct`、`-ion`）。

## 语素分类

- `prefix`：功能性前缀（`un-`、`re-`、`in-` 等）。
- `suffix`：派生/屈折后缀（`-ing`、`-ion`、`-able` 等）。
- `root`：自由或黏着词根/词干（含表中写成 `-ceive`、`tain` 的黏着词根）。
- `combining`：希腊/拉丁组合形式（`bio-`、`tele-`、`-logy`、`-scope` 等）。展示规则与前后缀相同（各 10 个例词）。

## 数据库结构

```sql
morphemes(id, canonical, type, meaning_zh, variant_count, word_count, variants, examples, family_id, merged)
morpheme_variants(id, morpheme_id, form, occurrence_count)
morpheme_words(id, morpheme_id, word, morpheme_form_in_word, position, is_example)
```

索引：`morphemes(type)`、`morphemes(word_count)`、`morphemes(canonical)`、`morpheme_words(word)`、`morpheme_words(morpheme_id)`、`morpheme_variants(form)`。

查询示例：

```sql
SELECT canonical, variants, meaning_zh, word_count
FROM morphemes WHERE type='root' ORDER BY word_count DESC, canonical LIMIT 15;

SELECT word, morpheme_form_in_word, position FROM morpheme_words
WHERE morpheme_id = (SELECT id FROM morphemes WHERE canonical='ten/tain' AND type='root');

SELECT word, morpheme_form_in_word FROM morpheme_words
WHERE morpheme_id = (SELECT id FROM morphemes WHERE family_id='pref:in-neg') AND is_example=1;
```

## 衍生词最多的语素

### 前 20 个词根

| 规范形 | 变体 | 含义 | 衍生词数 |
|--------|------|------|----------|
| of | of | …的 | 212 |
| man | man | 男人 | 174 |
| day | day | 日、天 | 114 |
| house | house | 房屋 | 113 |
| the | the | 定冠词“这/那” | 113 |
| work | work | 工作 | 112 |
| time | time | 时间 | 105 |
| fac/fact/fic/fect | fect / fact / fic | 做、制作 | 100 |
| line | line | 线（条） | 100 |
| pon/pos/posit | pon / pose / posit / pound / pos | 放、置 | 100 |
| a | a | 一个（不定冠词） | 99 |
| to | to | 到、对、向 | 93 |
| head | head | （人的）头，头部 | 91 |
| duc/duct | duc / duct / duce | 引导 | 90 |
| hand | hand / hand- | 手 | 88 |
| high | high | 高的（不用于形容人或动植物） | 88 |
| press | press | 压 | 84 |
| and | and | （连接两个以上的单词、词组或子句）和，与，同 | 82 |
| air | air | 空气 | 81 |
| back | back | 向后、回 | 80 |

### 前 20 个前缀

| 规范形 | 变体 | 含义 | 衍生词数 |
|--------|------|------|----------|
| un- | un- | 不、无、相反 | 633 |
| re- | re- | 再、重新 | 606 |
| in- | in- / im- / il- / ir- | 向内、入 | 567 |
| con- | con- / co- / com- / col- / cor- | 共同、一起 | 453 |
| dis- | dis- / di- / dif- | 不、相反、分开 | 324 |
| ex- | ex- / e- / ef- / ec- | 出、向外 | 286 |
| in- | in- / im- / ir- / il- | 不、无 | 261 |
| de- | de- | 离开、除去 | 247 |
| ad- | ad- / ac- / ap- / at- / as- / al- / ar- / af- / ag- | 向、靠近 | 214 |
| pre- | pre- | 在…之前 | 154 |
| pro- | pro- | 向前、赞成、代理 | 154 |
| en- | en- / em- | 使进入、使成为 | 145 |
| up- | up- | 向上 | 144 |
| sub- | sub- / su- / sus- / suc- / sup- / sum- / suf- | 在下、次、亚 | 142 |
| over- | over- | 过度、在上、越过 | 140 |
| out- | out- | 向外、超过 | 120 |
| self- | self- | 自己 | 114 |
| mis- | mis- | 错误、坏 | 97 |
| inter- | inter- | 在…之间 | 87 |
| under- | under- | 在…之下、不足 | 79 |

### 前 20 个后缀

| 规范形 | 变体 | 含义 | 衍生词数 |
|--------|------|------|----------|
| -ing | -ing | 进行、行为、产物、材料 | 1895 |
| -er | -er / -or | 施事者、人或物 | 1644 |
| -ed | -ed | 过去式/过去分词；或有…的 | 1471 |
| -ion | -ion / -ation / -ition / -ction / -tion / -ission / -sion / -ption / -ution | 行为、过程、结果 | 1443 |
| -ly | -ly | 以…的方式；或…的 | 1421 |
| -y | -y | 有…的、带…的；或名词/小称 | 1142 |
| -al | -al | …的；或行为、结果 | 1044 |
| -s | -s / -es | 复数或第三人称单数 | 768 |
| -ate | -ate | 使成为；或…的、人、职位 | 544 |
| -able | -able / -ible | 可…的、能…的 | 487 |
| -ic | -ic | …的、与…有关的 | 474 |
| -ive | -ive | 有…倾向的、…的 | 413 |
| -ness | -ness | 性质、状态 | 399 |
| -ity | -ity | 性质、状态 | 385 |
| -ize | -ize / -ise | 使成为、使…化 | 365 |
| -ist | -ist | 从事者、信仰者 | 359 |
| -ment | -ment | 行为、结果、状态、机构 | 283 |
| -ant | -ant / -ent | …的人/物；或…的 | 261 |
| -en | -en | 使成为；或过去分词、材料 | 239 |
| -ance | -ance / -ence | 行为、状态、性质 | 223 |

## 复现

```bash
python3 /workspace/word-root-table/morpheme-db/build_morpheme_db.py
```

只读取 `../full-word-roots.csv`，全部产出写在本目录。
