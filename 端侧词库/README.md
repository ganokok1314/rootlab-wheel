# 端侧词元关联词库 · 设计与实现

一个可以直接塞进 App 的 SQLite 词库。它不把「词典」当竞争力，而是把**词元之间的关联**和**每条关联背后的证据**做成可查询的数据。

```
端侧词库/
├── schema.sql            内容库 DDL（12 张核心表 + 支撑表 + 视图 + 全文索引）
├── schema_user.sql       用户库 DDL（学习进度，独立文件）
├── maintenance.sql       跨库巡检 / 复习队列
├── curated.py            人工精修词条（28 条分析，示范多路径与证据）
├── build_db.py           建库：上游数据 → lexicon.db + user.db + 报告
├── query.py              查询演示：词条卡 / 词元反查 / 检索 / 质量面板
├── input/                上游数据快照（保证可复现）
└── out/
    ├── lexicon.db        19.5 MB，只读内容库，随包发布
    ├── user.db           用户库，可写，不随词库更新
    ├── assets/media/     媒体文件（只存路径 + 校验和）
    └── build_report.md   规模与一致性校验
```

```bash
python build_db.py                 # 建库（约 5 秒）
python query.py impossible         # 词条卡：三条拆解路径 + 证据 + 关联
python query.py -m im              # 输入 im-，自动归到 in- 的三个义项
python query.py -m mit             # mit / miss 同一词元，反查全部关联词
python query.py --stats            # 质量面板
STRICT_10K=1 python build_db.py    # 只保留高频 10,000 条（12.9 MB）
```

---

## 一、三条硬规则

整套 schema 只服从三件事，其余字段都是为它们服务。

**规则 1：不强制「前缀 + 词根 + 后缀」。**
`analysis_parts` 允许 1 段、2 段、5 段，允许段对应不到词元（`morpheme_id IS NULL`）。`biography` 是 `bio- + -graph- + -y` 三段，`exist` 是 1 段整词，`bookshelf` 是 2 段复合——同一张表装得下，不需要为「特殊词」开例外。

**规则 2：一个词允许多条分析，且分类型。**
`word_analyses.analysis_type` 区分 `synchronic`（现代构词）/ `etymological`（历史词源）/ `allomorph`（变体归并）/ `pedagogical`（教学关联）/ `compound` / `folk` / `whole`。
每词至多一条 `is_primary`（卡片主展示），每种类型至多一条 `is_type_primary`（分栏展示）。两个 partial unique index 把这条规则写进了数据库，不靠应用层自觉：

```sql
CREATE UNIQUE INDEX ux_wa_primary      ON word_analyses(word_id) WHERE is_primary = 1;
CREATE UNIQUE INDEX ux_wa_type_primary ON word_analyses(word_id, analysis_type) WHERE is_type_primary = 1;
```

**规则 3：每条分析必须带证据，缺一不可。**
`source_id`（谁说的）+ `confidence`（多可信）+ `evidence_note`（凭什么，`CHECK(length(trim(...))>0)`）+ `review_status`（谁背书）。四样缺一样，这行数据就不该存在。

---

## 二、数据模型

```mermaid
erDiagram
    words ||--o{ word_analyses : "多条路径"
    word_analyses ||--|{ analysis_parts : "有序分段"
    morphemes ||--o{ analysis_parts : "被引用"
    morphemes ||--o{ morpheme_variants : "同化/变体"
    spelling_rules ||--o{ morpheme_variants : "解释成因"
    words ||--o{ word_relations : "派生/词族"
    morphemes ||--o{ word_relations : "关系的中介"
    words ||--o{ definitions : "多语言义项"
    words ||--o{ exam_word_tags : "考试映射"
    words ||--|| frequencies : "词频等级"
    words ||--o{ word_forms : "屈折/拼写"
    words ||--o{ media_assets : "多态挂载"
    words ||--o{ user_progress : "跨库逻辑外键"
    sources ||--o{ word_analyses : "证据来源"
```

### 12 张核心表

| 表 | 关键设计 | 为什么不能简化 |
|---|---|---|
| `words` | `lemma` 唯一 + `lemma_norm` 检索键 + `has_analysis` 派生缓存 | 列表页要按「有没有拆解」过滤，缓存位省掉每次 EXISTS |
| `morphemes` | 唯一键 `(form_norm, morpheme_type, sense_no)` | **同形异义必须分号**：`in-`（否定）与 `in-`（进入）是两条记录，否则 impossible 和 inspect 会被算成同一个前缀 |
| `word_analyses` | 类型 + 证据四件套 + 双主展示位 | 现代构词与历史词源是两个结论，不能塞进一行 |
| `analysis_parts` | `part_index` 有序 + 词面区间 + `is_surface_aligned` | 见下节「区间与诚实」 |
| `morpheme_variants` | `condition_note` 给人看，`phon_env` 给机器用，`rule_id` 指向成因 | im- 不是独立前缀，是 in- 在 p/b/m 前的同化 |
| `spelling_rules` | 规则独立成表，可被多条变体引用 | 「为什么拼写变了」要能回答，而不是写在注释里 |
| `word_relations` | 有向边 + `shared_morpheme_id` | 关系必须可解释：不是聚类出来的，是共用 `mit` |
| `definitions` | 按 `(word_id, lang, sense_no)` 分行 | 一个词多个义项，拼成一段就没法单独引用 |
| `frequencies` | 一词一行，CEFR / 年级 / 柯林斯 / 牛津并列 | 端侧查「这个词多常用」，少一次 join |
| `exam_word_tags` | `(word_id, exam_code, list_version)` 唯一 | 词表有版本，大纲会变 |
| `media_assets` | 只存相对路径 + 校验和，不存 BLOB | 10k 词音频塞 BLOB 会让单文件膨胀到几百 MB，无法整包更新 |
| `user_progress` | **在 user.db 里** | 内容库整包替换，学习记录必须独立 |

支撑表：`sources`（证据来源）、`word_forms`（屈折形，搜索必需）、`schema_meta`（版本信息）。`user_events` 是 append-only 的学习流水——进度表是快照，改算法（SM-2 → FSRS）时可以离线重算，不必让用户重学一遍。

### 区间与诚实：`is_surface_aligned`

`analysis_parts` 的区间约束不是「有就好」，而是允许**没有**：

```sql
CHECK ((is_surface_aligned = 1 AND start_offset IS NOT NULL AND end_offset > start_offset)
    OR (is_surface_aligned = 0 AND start_offset IS NULL AND end_offset IS NULL))
```

历史词源常无法按现代拼写线性切分。`exist ← ex- + sistere` 不是 `e|xist`，`impossible ← in- + possibilis` 也不是。硬凑一个区间，UI 高亮就会错位，用户一眼看出假。所以词源分析的分段只展示重构形式、`is_surface_aligned=0`，视图 `v_analysis_span_check` 只校验对齐分析：

```sql
SELECT * FROM v_analysis_span_check WHERE span_status = 'broken';   -- 当前 0 条
```

自动导入的 8,585 条分析里，凡分段拼起来不等于词面的（`later = late + -er` 去 e、`probably = probabl + -ly` y→i），一律降级为不对齐并在证据里注明，不标区间。这是「宁可少一个高亮，不多一个假区间」。

---

## 三、多分析路径长什么样

`impossible` 在库里有三条结论，各自独立、各自带证据：

| 类型 | 分段 | 置信 | 状态 | 依据（截断） |
|---|---|---|---|---|
| 现代构词 ★ | `im- + possible` | 0.97 | 人工复核 | in- 在 p 前同化为 im-；possible 是自由词基，语义可组合 |
| 变体归并 | `im- + possible` | 0.99 | 人工复核 | im- 是 in- 在 /p b m/ 前的同化形式，词元仍是 in- |
| 历史词源 | `in- + possibilis` | 0.92 | 人工复核 | 拉丁 impossibilis < in- + possibilis < posse |

`exist` 更典型——三条结论互相「矛盾」，而这正是要保留的信息：

| 类型 | 分段 | 置信 | 状态 | 结论 |
|---|---|---|---|---|
| 不可再拆 ★ | `exist` | 0.95 | 人工复核 | 共时层面不可切分，整体作为一个词素 |
| 教学关联 | `ex- + -sist-` | 0.55 | **待复核** | 记忆钩子：站出来→存在；不是共时构词 |
| 历史词源 | `ex- + sistere` | 0.90 | 人工复核 | 拉丁 exsistere < ex- + sistere |

UI 可以三栏并列，也可以按 `is_primary` 只展示第一条，把另外两条收进「为什么不是 ex- + sist？」——**数据层已经把话说清楚了，产品层怎么讲都不会讲错**。

`history` 还留了一条 `folk` + `rejected` 的「his story」，置信 0.03。保留而不是删除，是为了让 App 能主动辟谣：

```sql
SELECT analysis_type, segmentation, confidence, review_status
FROM word_analyses WHERE word_id = (SELECT id FROM words WHERE lemma='history');
```

---

## 四、变体：同化不是新词元

`im- / il- / ir-` 全部指向 `M:prefix:in:1`，变体行记录条件与成因：

```sql
SELECT v.variant_form, v.condition_note, r.code
FROM morpheme_variants v LEFT JOIN spelling_rules r ON r.id = v.rule_id
WHERE v.morpheme_id = 'M:prefix:in:1';
-- im- | 用于 p / b / m 之前 | ASSIM_IN_PBM
-- il- | 用于 l 之前         | ASSIM_IN_L
-- ir- | 用于 r 之前         | ASSIM_IN_R
```

`mit / miss` 同理：动词多用 `mit`（submit / transmit / permit），名词化多用 `miss`（mission / permission）。所以 `python query.py -m mit` 能把 `mission` 一起查出来——**用户输入哪个拼写都能落到同一族**，这是词典 App 做不到的。

**变体的完整规则见 `变体规则与最小词元筛选.md`**：变体身份键是 `(form, type, slot, phon_env)`，不是单纯的 `form`；七道闸门（类型 / 槽位 / 环境 / 唯一 / 语义 / 最小 / 规范形）由 `variants_rules.json` 定义，`check_variants.py` 校验。当前 17,284 个分段里查出 98 处违规，包括 `-al` 后缀被写成 `ad`（289 次）、`-e` 被写成 `ex`（23 次）两个命名污染。

建库时的归并顺序也有讲究：先建「变体形 → 规范形」映射，再解析 8,598 条自动拆解，否则 `implant` 会新建一个 `im-` 词元，和 `in-` 永久分裂。归并只在**唯一义项**时自动生效；`in-` 有否定/进入两义，自动导入一律落到 `sense_no=0`（义项未定），不猜。

### 最小词元库（`out/split.db :: min_morpheme`）

从 `morphemes` 的 6,179 条里筛出 **13,982 条单一含义最小词元**：prefix 115 / suffix 168 / inflection 2 / root 191 / combining_form 14 / free_base 13,492。详见 `最小词元库.md`，导出 `out/min_morpheme*.csv`。

三条与旧表不同的口径：

1. **自由词也是词元**，从词表补入 9,976 条（`bargain / offer / erode` 这类从没被别人拆用过的词，旧表根本不收）。
2. **派生词不许当词基**（`derived=1`，925 条）。`income` 本身是 `in- + come`，若允许它当词基，`incoming` 会被切成 `income + -ing`。判据是 `F = P + R` 且 `rank(R) < rank(F)`——派生词总比词基少见，反过来就是假派生（`deliver ≠ de- + liver`）。
3. **词根表清污 67 条**：上游把 `-itis / -ics` 这类后缀、`north` 这类自由词、`histor←history` 这类词干都标成了 root。

另有 **人工裁决表 `affix_rulings.json`**（2026-11-22）：可疑词缀不是删掉了事，而是分四档——`auto_match=0`（库存可查不自动切）、`match_scope=listed`（只对核验词例生效）、改类型（`-es → inflection`、`-sphere → combining_form`）、直接移出。同形异义靠 `etymon` 列区分（`terr` 土地 / `terri` 惊恐），不靠拼写合并。

---

## 五、端侧怎么接

**两个文件，职责分离。**

| 文件 | 权限 | 更新 | 体积 |
|---|---|---|---|
| `lexicon.db` | 只读（`mode=ro`） | 随版本整包替换 | 19.45 MB |
| `user.db` | 读写，WAL | 永不覆盖 | KB 级 |

内容库更新时用户进度不受影响。跨库查询先 `ATTACH`：

```sql
ATTACH 'lexicon.db' AS lex;
SELECT p.state, w.lemma FROM user_progress p JOIN lex.words w ON w.id = p.word_id;
```

**打开方式。**
- Android：assets 里的 db 不能直接打开，首次启动 copy 到 `filesDir`，之后 `openDatabase(path, null, OPEN_READONLY)`。
- iOS：bundle 内直接只读打开，文件在 app 更新时自动替换。
- 连接建立后建议：

```sql
PRAGMA query_only = 1;        -- 内容库，防止误写
PRAGMA mmap_size = 268435456; -- 256 MB，冷启动直读，避免整页拷进堆
PRAGMA cache_size = -8000;    -- 8 MB 页缓存
PRAGMA foreign_keys = ON;     -- 用户库写入时需要
```

**体积与性能。** 14,683 词条 / 8,613 条分析 / 6,560 条关系 / 6,179 个词元，19.45 MB。主要开销是 `word_analyses`（2.4 MB）、`definitions`（1.7 MB）、FTS trigram 索引（约 2 MB）。若需更小，可去掉 FTS（`words_fts` 相关三行），改用 `lemma_norm` 前缀索引 + `LIKE`，体积降约 2 MB，代价是失去子串检索。

**更新策略。** `media_assets` 带 `checksum`，只下发变化文件；`schema_meta`/`user_version` 记版本；词条 id 按词频顺序分配（`W000123`），若新版插入高频词会整体顺移，所以 `user_progress` 里冗余存了 `lemma`；换版后跑 `maintenance.sql` 的 `v_progress_remap` 按词面重映射，再跑 `v_orphan_progress` 清理真正找不到的词。

---

## 六、常用查询

**词元反查（核心）**——一个词根牵出多少词，按词频排：

```sql
SELECT w.lemma, f.rank, p.surface_form
FROM analysis_parts p
JOIN word_analyses a ON a.id = p.analysis_id
JOIN words w         ON w.id = a.word_id
LEFT JOIN frequencies f ON f.word_id = w.id
WHERE p.morpheme_id = 'M:root:mit:1'
ORDER BY ifnull(f.rank, 999999);
-- mission 1095 / submit 2259 / transmit 4532 …
```

**输入变体形也能查到**：

```sql
SELECT m.canonical_form, v.condition_note
FROM morpheme_variants v JOIN morphemes m ON m.id = v.morpheme_id
WHERE v.variant_norm = 'miss';
-- -mit- | 名词化 / 形容词化时
```

**同一前缀的两个义项，分开看**：

```sql
SELECT m.sense_label, m.gloss_zh, COUNT(p.id) AS uses
FROM morphemes m LEFT JOIN analysis_parts p ON p.morpheme_id = m.id
WHERE m.form_norm = 'in' AND m.morpheme_type = 'prefix'
GROUP BY m.id;
```

**卡片查询（主分析 + 分段）**：`SELECT * FROM v_word_card WHERE lemma = 'impossible';`

**关系双向展开**：`SELECT * FROM v_word_relations WHERE word_id = 'W000917';`

---

## 七、已知取舍

1. **同形异源**：`miss`（错过，本族语）与 `miss`（送，mit 的变体）拼写相同。库里用两条词元消歧，精修词条（`missing`）已示范；自动导入仍可能把个别词并错，靠 `review_status='needs_review'` 排队人工处理。
2. **未拆解词条 6,085 条**：上游规则覆盖不到，诚实留空。质量面板单列，不拿假拆解凑数。**逐条归因见 `未拆解词条归因.md`**（`analyze_unanalyzed.py` 可复算）：约 49% 是语言本质（原子词 2,132 / 重构形 539 / 中古英语 323），51% 是工程缺陷（词面对不上 1,759 / 断链 1,077 / 规则误杀 255），其中 `-y` `-s` 误杀 145 条、屈折形可继承 169 条、`→lemma` 跳错词条 212 条属于低成本可回收。
3. **词元释义待补 947 个**：多为自动切出的碎片词根，`status='provisional'`，UI 应降级展示（只显示形态，不显示释义）。
4. **词条数 14,683**：高频 10,000 + 4,683 条有拆解的词。只保留 10,000 会让 60% 词条没有拆解、核心功能空转；`STRICT_10K=1` 可切回 10,000 条（另加 1 个人工补充词 bookshelf，共 10,001）。
5. **置信度尚未校准**：`confidence` 目前是「来源权重 × 规则等级」的启发式值，不是统计概率。接人工标注后应做一次校准，再用于排序。

下一步值得做的是把 `review_status` 变成真正的审核工作流：1,690 条待复核分析按「低置信 + 高频词」排序，人工过一遍就能同时提升数据质量和规则召回，比再加一张表有用。
