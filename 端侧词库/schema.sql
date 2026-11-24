-- ============================================================================
--  morphemap / 词元关联词库 · 端侧只读内容库 schema  v1
--  目标：SQLite 单文件，随 App 打包，10,000 词条量级，冷启动可 mmap 直读
--
--  设计三条硬规则（其余字段都为这三条服务）：
--   1. 不强制「前缀+词根+后缀」：analysis_parts 允许 1..n 段，允许 NULL 词元（残留/连接元）
--   2. 一个词允许多条分析：analysis_type 区分 现代构词 / 历史词源 / 变体 / 教学关联，
--      每词至多一条 is_primary（卡片主展示），每种类型至多一条 is_type_primary（分栏主展示）
--   3. 每条分析必须带证据：source_id + confidence + evidence_note + review_status，缺一不可
--
--  另：同形异义的前缀必须拆成两个词元（in- 否定 vs in- 进入），
--      否则 impossible 和 inspect 会被算成同一个前缀，关联全错。
-- ============================================================================

PRAGMA application_id = 0x4D504D50;   -- 'MPMP'
PRAGMA user_version   = 1;
PRAGMA page_size      = 4096;
PRAGMA foreign_keys   = ON;           -- 每个连接都要再设一次

-- ---------------------------------------------------------------------------
-- 支撑表 A：版本与构建信息。换版时先读 content_version，决定是否整包替换。
-- ---------------------------------------------------------------------------
CREATE TABLE schema_meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

-- ---------------------------------------------------------------------------
-- 支撑表 B：来源。analysis/definition/frequency 的 source_id 都指向这里。
-- 没有它，confidence 和 evidence_note 就是无源之水。
-- ---------------------------------------------------------------------------
CREATE TABLE sources (
  id            TEXT PRIMARY KEY,                    -- 'SRC:ETY' / 'SRC:ECDICT'
  source_type   TEXT NOT NULL CHECK (source_type IN
                  ('dictionary','etymology','corpus','textbook','exam_syllabus','manual','model','web')),
  title         TEXT NOT NULL,
  edition       TEXT,
  author        TEXT,
  year          INTEGER,
  url           TEXT,
  license       TEXT,
  -- 0..1：该来源在本项目中的可信权重，用于给 confidence 定基准
  reliability   REAL NOT NULL DEFAULT 0.5 CHECK (reliability BETWEEN 0 AND 1),
  note          TEXT
);

-- ---------------------------------------------------------------------------
-- 支撑表 C：拼写规则。变体为什么长这样，规则在这里，不在注释里。
-- 例：in- → im- / il- / ir- 是同化；happy → happi- 是 y→i。
-- ---------------------------------------------------------------------------
CREATE TABLE spelling_rules (
  id                   INTEGER PRIMARY KEY,
  code                 TEXT NOT NULL UNIQUE,         -- 'ASSIM_IN_PBM'
  rule_type            TEXT NOT NULL CHECK (rule_type IN
                         ('assimilation','elision','gemination','vowel_change',
                          'consonant_change','y_to_i','e_drop','l_drop','metathesis','other')),
  description_zh       TEXT NOT NULL,
  from_pattern         TEXT,                         -- 'in-'
  to_pattern           TEXT,                         -- 'im-'
  -- 规则可挂在某个词元上（in- 专用），也可为通用规则（y→i），故可空
  applies_to_morpheme  TEXT,
  example              TEXT,                         -- 'impossible, import, immune'
  source_id            TEXT REFERENCES sources(id)
);

-- ---------------------------------------------------------------------------
-- 1/12  words —— 正式词条
-- ---------------------------------------------------------------------------
CREATE TABLE words (
  id            TEXT PRIMARY KEY,                    -- 'W000123'
  lemma         TEXT NOT NULL,                       -- 'impossible'
  lemma_norm    TEXT NOT NULL,                       -- 检索键：小写、去变音符号
  pos           TEXT,                                -- 'adj.'（多词性空格分隔）
  ipa           TEXT,                                -- '/ɪmˈpɒsəbl/'
  syllables     INTEGER,
  hyphenation   TEXT,                                -- 'im-pos-si-ble'，断行/朗读用
  is_compound   INTEGER NOT NULL DEFAULT 0 CHECK (is_compound IN (0,1)),
  -- 派生缓存：列表页要按「有没有拆解」过滤，避免每次 EXISTS 子查询
  has_analysis  INTEGER NOT NULL DEFAULT 0 CHECK (has_analysis IN (0,1)),
  note          TEXT,
  created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX ux_words_lemma ON words(lemma);
CREATE INDEX ix_words_norm  ON words(lemma_norm);
CREATE INDEX ix_words_has_analysis ON words(has_analysis, lemma_norm);

-- ---------------------------------------------------------------------------
-- 2/12  morphemes —— 词元（前缀 / 词根 / 后缀 / 粘着词基）
-- 关键：同形不同义 = 不同行。(form_norm, morpheme_type, sense_no) 唯一。
--   M:in-:neg   in-  不、非        ← impossible / invisible
--   M:in-:into  in-  进入、在内    ← inspect / include
-- 把这两条合并，是同类产品最常见的建模错误。
-- ---------------------------------------------------------------------------
CREATE TABLE morphemes (
  id             TEXT PRIMARY KEY,                   -- 'M:in-:neg'
  canonical_form TEXT NOT NULL,                      -- 'in-'（带连字符的规范写法）
  form_norm      TEXT NOT NULL,                      -- 'in'（去连字符，供匹配）
  morpheme_type  TEXT NOT NULL CHECK (morpheme_type IN
                   ('prefix','root','suffix','combining_form','infix','bound_base','free_base','unknown')),
  sense_no       INTEGER NOT NULL DEFAULT 1,         -- 同形义项序号，从 1 起
  sense_label    TEXT,                               -- '否定' / '进入'
  gloss_zh       TEXT,                               -- '不；非'
  gloss_en       TEXT,                               -- 'not, opposite of'
  origin_lang    TEXT,                               -- 'latin' / 'greek' / 'old_english' / 'french'
  origin_etymon  TEXT,                               -- 拉丁原形：'in-' / 'sistere' / 'mittere'
  productivity   TEXT CHECK (productivity IN ('high','medium','low','fossil')),
  status         TEXT NOT NULL DEFAULT 'verified' CHECK (status IN
                   ('verified','provisional','disputed','deprecated')),
  source_id      TEXT REFERENCES sources(id),
  note           TEXT
);
CREATE UNIQUE INDEX ux_morphemes_identity ON morphemes(form_norm, morpheme_type, sense_no);
CREATE INDEX ix_morphemes_form ON morphemes(form_norm);
CREATE INDEX ix_morphemes_type ON morphemes(morpheme_type, status);

-- ---------------------------------------------------------------------------
-- 3/12  word_analyses —— 一个词的多种拆解路径
-- 一行 = 一条「结论」。同一结论的不同证据来源，用 source_id 区分多行，
-- 不要塞进同一行的 evidence_note 里。
-- ---------------------------------------------------------------------------
CREATE TABLE word_analyses (
  id              INTEGER PRIMARY KEY,
  word_id         TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  analysis_type   TEXT NOT NULL CHECK (analysis_type IN
                    ('synchronic',    -- 现代共时构词：今天还能产出的组合
                     'etymological',  -- 历史词源：拉丁/希腊/古英语来源链
                     'allomorph',     -- 变体归并：im- 就是 in-，说明同化条件
                     'pedagogical',   -- 教学关联：帮助记忆，但不是严格构词
                     'compound',      -- 复合词：book + shelf
                     'folk',          -- 民间词源：明确标注不可作为词源
                     'whole')),       -- 不可再拆：单词素词
  -- 该分析所解释的词面。通常 = lemma；屈折形式分析时可不同
  surface         TEXT NOT NULL,
  -- 人读快照：'im- + possible'。冗余但极有用——列表页不必 join 就能排序/查重
  segmentation    TEXT NOT NULL,
  source_id       TEXT REFERENCES sources(id),
  -- 0..1。语义：这条结论有多可信，不是「模型有多自信」
  confidence      REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
  -- 必填：拆解依据。一句话讲清「凭什么这么拆」，空字符串视为无效
  evidence_note   TEXT NOT NULL CHECK (length(trim(evidence_note)) > 0),
  is_primary      INTEGER NOT NULL DEFAULT 0 CHECK (is_primary IN (0,1)),
  is_type_primary INTEGER NOT NULL DEFAULT 0 CHECK (is_type_primary IN (0,1)),
  display_rank    INTEGER NOT NULL DEFAULT 100,      -- 同词多分析时的展示顺序
  review_status   TEXT NOT NULL DEFAULT 'auto_verified' CHECK (review_status IN
                    ('auto_verified','needs_review','human_verified','rejected')),
  method          TEXT CHECK (method IN ('rule','dictionary','model','manual','hybrid')),
  model_version   TEXT,                              -- 模型生成时必填，便于回溯重跑
  reviewer        TEXT,
  reviewed_at     TEXT,
  created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);
-- 每词至多一条主展示分析
CREATE UNIQUE INDEX ux_wa_primary      ON word_analyses(word_id) WHERE is_primary = 1;
-- 每种类型至多一条分栏主展示（现代构词栏 / 词源栏 各一条）
CREATE UNIQUE INDEX ux_wa_type_primary ON word_analyses(word_id, analysis_type) WHERE is_type_primary = 1;
CREATE INDEX ix_wa_word ON word_analyses(word_id, display_rank);
CREATE INDEX ix_wa_type ON word_analyses(analysis_type, review_status);
-- 同一词、同一类型、同一分段，只应有一条（防止重复导入）
CREATE UNIQUE INDEX ux_wa_dedup ON word_analyses(word_id, analysis_type, segmentation, ifnull(source_id,''));

-- 维护 words.has_analysis 派生缓存
CREATE TRIGGER trg_wa_ins AFTER INSERT ON word_analyses BEGIN
  UPDATE words SET has_analysis = 1 WHERE id = NEW.word_id;
END;
CREATE TRIGGER trg_wa_del AFTER DELETE ON word_analyses BEGIN
  UPDATE words SET has_analysis = EXISTS(
    SELECT 1 FROM word_analyses WHERE word_id = OLD.word_id
  ) WHERE id = OLD.word_id;
END;

-- ---------------------------------------------------------------------------
-- 4/12  analysis_parts —— 拆解中的词元与顺序
-- part_index 从 0 起连续；is_surface_aligned=1 时 offsets 必须精确覆盖词面。
-- 历史词源常无法按现代拼写切分（exist ← ex- + sistere 不是 e|xist 的线性切分），
-- 这类分析的 offsets 置 NULL、is_surface_aligned=0，只展示重构形式。
-- 这比硬凑一个假区间诚实，也避免 UI 高亮错位。
-- ---------------------------------------------------------------------------
CREATE TABLE analysis_parts (
  id                 INTEGER PRIMARY KEY,
  analysis_id        INTEGER NOT NULL REFERENCES word_analyses(id) ON DELETE CASCADE,
  part_index         INTEGER NOT NULL CHECK (part_index >= 0),
  -- 可为 NULL：连接元（-i-）、不可分析的残留片段
  morpheme_id        TEXT REFERENCES morphemes(id),
  surface_form       TEXT NOT NULL,                  -- 词面实际片段 'im'；不对齐时为重构形式 'in-'
  role               TEXT NOT NULL CHECK (role IN
                       ('prefix','root','suffix','combining_form','linker','residue','whole')),
  is_surface_aligned INTEGER NOT NULL DEFAULT 1 CHECK (is_surface_aligned IN (0,1)),
  start_offset       INTEGER,
  end_offset         INTEGER,
  -- 语境义：该词元在本词中的具体含义，可覆盖词元通用义
  gloss_zh           TEXT,
  is_residue         INTEGER NOT NULL DEFAULT 0 CHECK (is_residue IN (0,1)),
  note               TEXT,
  UNIQUE (analysis_id, part_index),
  -- 对齐的分段必须有合法区间；不对齐的分段必须没有区间
  CHECK (
    (is_surface_aligned = 1 AND start_offset IS NOT NULL AND end_offset IS NOT NULL
       AND end_offset > start_offset AND start_offset >= 0)
    OR
    (is_surface_aligned = 0 AND start_offset IS NULL AND end_offset IS NULL)
  )
);
CREATE INDEX ix_ap_analysis ON analysis_parts(analysis_id, part_index);
CREATE INDEX ix_ap_morpheme ON analysis_parts(morpheme_id);

-- ---------------------------------------------------------------------------
-- 5/12  morpheme_variants —— 词元变体（mit/miss、in-/im-）
-- 变体不是独立词元，它是「同一个词元在不同语音/拼写环境下的形状」。
-- condition_note 给人看，phon_env 给机器用（可做自动校验与提示）。
-- ---------------------------------------------------------------------------
CREATE TABLE morpheme_variants (
  id            INTEGER PRIMARY KEY,
  morpheme_id   TEXT NOT NULL REFERENCES morphemes(id) ON DELETE CASCADE,
  variant_form  TEXT NOT NULL,                       -- 'im-'
  variant_norm  TEXT NOT NULL,                       -- 'im'
  variant_type  TEXT NOT NULL CHECK (variant_type IN
                  ('allomorph','assimilation','orthographic',
                   'etymological_doublet','abbreviation','inflection')),
  condition_note TEXT,                               -- '用于 p / b / m 之前'
  phon_env      TEXT,                                -- 机读：'next:p|b|m'
  rule_id       INTEGER REFERENCES spelling_rules(id),
  confidence    REAL NOT NULL DEFAULT 1.0 CHECK (confidence BETWEEN 0 AND 1),
  is_canonical  INTEGER NOT NULL DEFAULT 0 CHECK (is_canonical IN (0,1)),
  source_id     TEXT REFERENCES sources(id),
  note          TEXT,
  UNIQUE (morpheme_id, variant_norm)
);
CREATE INDEX ix_mv_norm ON morpheme_variants(variant_norm);
-- 一个词元只能有一个规范形
CREATE UNIQUE INDEX ux_mv_canonical ON morpheme_variants(morpheme_id) WHERE is_canonical = 1;

-- ---------------------------------------------------------------------------
-- 6/12  word_relations —— 派生、词族、近义、易混
-- 存有向边，查询时用 v_word_relations 双向展开。
-- shared_morpheme_id 让「为什么算同族」可解释：不是聚类出来的，是共用 mit。
-- ---------------------------------------------------------------------------
CREATE TABLE word_relations (
  id                 INTEGER PRIMARY KEY,
  source_word_id     TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  target_word_id     TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  relation_type      TEXT NOT NULL CHECK (relation_type IN
                       ('derivative','word_family','synonym','antonym',
                        'hypernym','hyponym','cognate','confusable','inflection')),
  shared_morpheme_id TEXT REFERENCES morphemes(id),
  strength           REAL NOT NULL DEFAULT 0.5 CHECK (strength BETWEEN 0 AND 1),
  source_id          TEXT REFERENCES sources(id),
  note               TEXT,
  UNIQUE (source_word_id, target_word_id, relation_type),
  CHECK (source_word_id <> target_word_id)
);
CREATE INDEX ix_wr_src ON word_relations(source_word_id, relation_type);
CREATE INDEX ix_wr_dst ON word_relations(target_word_id, relation_type);
CREATE INDEX ix_wr_morph ON word_relations(shared_morpheme_id);

-- ---------------------------------------------------------------------------
-- 7/12  definitions —— 多语言释义（按义项分行，不拼成一段）
-- ---------------------------------------------------------------------------
CREATE TABLE definitions (
  id                  INTEGER PRIMARY KEY,
  word_id             TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  lang                TEXT NOT NULL,                 -- 'zh-Hans' / 'en' / 'ja'
  sense_no            INTEGER NOT NULL DEFAULT 1,
  pos                 TEXT,
  definition          TEXT NOT NULL,
  example             TEXT,
  example_translation TEXT,
  register            TEXT,                          -- 'formal' / 'informal' / 'technical'
  source_id           TEXT REFERENCES sources(id),
  UNIQUE (word_id, lang, sense_no)
);
CREATE INDEX ix_def_word ON definitions(word_id, lang);

-- ---------------------------------------------------------------------------
-- 8/12  frequencies —— 词频与学习等级（一词一行，端侧少一次 join）
-- 多语料对比是分析需求，不是端侧读取需求；需要时再拆 frequency_corpora。
-- ---------------------------------------------------------------------------
CREATE TABLE frequencies (
  word_id      TEXT PRIMARY KEY REFERENCES words(id) ON DELETE CASCADE,
  rank         INTEGER,                              -- 综合词频排名
  corpus       TEXT,                                 -- 'ecdict' / 'bnc' / 'coca'
  zipf         REAL,                                 -- 0..8，跨语料可比
  per_million  REAL,
  cefr         TEXT CHECK (cefr IN ('A1','A2','B1','B2','C1','C2')),
  grade_band   TEXT,                                 -- '小学' / '初中' / '高中' / '大学'
  collins      INTEGER,                              -- 柯林斯星级 1..5
  oxford       INTEGER,                              -- 是否牛津 3000 核心词
  source_id    TEXT REFERENCES sources(id)
);

-- ---------------------------------------------------------------------------
-- 9/12  exam_word_tags —— 考试词汇映射（一词多考试 = 多行）
-- ---------------------------------------------------------------------------
CREATE TABLE exam_word_tags (
  id           INTEGER PRIMARY KEY,
  word_id      TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  exam_code    TEXT NOT NULL,                        -- 'zk','gk','cet4','cet6','ky','toefl','ielts','gre'
  exam_name    TEXT,                                 -- '中考' / '高考' / '四级' ...
  list_version TEXT NOT NULL DEFAULT '2024',         -- 词表有版本，考试大纲会变
  level        TEXT,                                 -- '核心' / '认知'
  source_id    TEXT REFERENCES sources(id),
  UNIQUE (word_id, exam_code, list_version)
);
CREATE INDEX ix_exam_code ON exam_word_tags(exam_code, word_id);

-- ---------------------------------------------------------------------------
-- 10/12 media_assets —— 图片 / 语音（只存相对路径 + 校验和，不存 BLOB）
-- 词库 10k 词若把音频塞进 BLOB，单文件会膨胀到几百 MB，无法整包更新。
-- 多态 owner：word / morpheme / analysis / definition 都可挂资源。
-- ---------------------------------------------------------------------------
CREATE TABLE media_assets (
  id          TEXT PRIMARY KEY,                      -- 'A:W000123:audio:us'
  owner_type  TEXT NOT NULL CHECK (owner_type IN ('word','morpheme','analysis','definition')),
  owner_id    TEXT NOT NULL,
  asset_type  TEXT NOT NULL CHECK (asset_type IN
                ('image','illustration','audio','ipa_audio','video')),
  lang        TEXT,
  accent      TEXT,                                  -- 'us' / 'gb'
  rel_path    TEXT NOT NULL,                         -- 'assets/audio/us/impossible.mp3'
  mime        TEXT,
  bytes       INTEGER,
  duration_ms INTEGER,
  width       INTEGER,
  height      INTEGER,
  checksum    TEXT,                                  -- sha256 前 16 位，增量更新用
  license     TEXT,
  source_id   TEXT REFERENCES sources(id),
  downloaded  INTEGER NOT NULL DEFAULT 0 CHECK (downloaded IN (0,1))
);
CREATE INDEX ix_media_owner ON media_assets(owner_type, owner_id, asset_type);

-- ---------------------------------------------------------------------------
-- 11/12 word_forms —— 屈折/拼写变体（支撑表，但搜索必需）
-- exists → exist，went → go。没有它，端侧搜索命中率会明显掉。
-- ---------------------------------------------------------------------------
CREATE TABLE word_forms (
  id        INTEGER PRIMARY KEY,
  word_id   TEXT NOT NULL REFERENCES words(id) ON DELETE CASCADE,
  form      TEXT NOT NULL,
  form_type TEXT NOT NULL CHECK (form_type IN
              ('inflection','plural','spelling','contraction','abbreviation','comparative')),
  UNIQUE (form)
);
CREATE INDEX ix_wf_word ON word_forms(word_id);

-- ---------------------------------------------------------------------------
-- 12/12 user_progress —— 在 user.db 里，不在本库（见 schema_user.sql）
-- 内容库整包替换，学习记录必须独立，否则每次更新词库都会清空进度。
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- 全文检索：构建期写入，运行期只读。
-- trigram 分词器支持子串匹配（'possib' 能命中 impossible），代价是索引偏大；
-- 10k 词量级约 2–4 MB，可接受。中文 1–2 字查询走 LIKE + 索引，见 query.py。
-- ---------------------------------------------------------------------------
CREATE VIRTUAL TABLE words_fts USING fts5(
  lemma,
  gloss,
  tokenize = 'trigram'
);

-- ===========================================================================
--  视图：把「业务正确性」变成可查询的对象，而不是靠应用层记着
-- ===========================================================================

-- 卡片主视图：词 + 主分析 + 主分析的分段串
CREATE VIEW v_word_card AS
SELECT w.id, w.lemma, w.pos, w.ipa, w.hyphenation, w.has_analysis,
       a.id            AS analysis_id,
       a.analysis_type,
       a.segmentation,
       a.confidence,
       a.review_status,
       a.evidence_note,
       s.title         AS source_title,
       (SELECT group_concat(p.surface_form, '|')
          FROM analysis_parts p WHERE p.analysis_id = a.id) AS part_surfaces
FROM words w
LEFT JOIN word_analyses a ON a.word_id = w.id AND a.is_primary = 1
LEFT JOIN sources s       ON s.id = a.source_id;

-- 分段完整性：对齐分析必须从 0 开始、连续、无缝、覆盖到词尾
CREATE VIEW v_analysis_span_check AS
SELECT a.id AS analysis_id, a.word_id, a.segmentation, a.analysis_type,
       w.lemma,
       COUNT(p.id)                                   AS n_parts,
       SUM(p.is_surface_aligned)                     AS n_aligned,
       MIN(p.start_offset)                           AS min_start,
       MAX(p.end_offset)                             AS max_end,
       length(a.surface)                             AS surface_len,
       SUM(p.end_offset - p.start_offset)            AS covered_len,
       CASE
         WHEN SUM(p.is_surface_aligned) = 0 THEN 'unaligned'
         WHEN MIN(p.start_offset) = 0
          AND MAX(p.end_offset) = length(a.surface)
          AND SUM(p.end_offset - p.start_offset) = length(a.surface)
          AND COUNT(*) = COUNT(DISTINCT p.start_offset)
         THEN 'ok'
         ELSE 'broken'
       END AS span_status
FROM word_analyses a
JOIN words w        ON w.id = a.word_id
JOIN analysis_parts p ON p.analysis_id = a.id
GROUP BY a.id;

-- 关系双向展开：应用层只查这个视图，不必记「边是存哪头的」
CREATE VIEW v_word_relations AS
SELECT source_word_id AS word_id, target_word_id AS other_id,
       relation_type, shared_morpheme_id, strength, 'out' AS direction
FROM word_relations
UNION ALL
SELECT target_word_id, source_word_id,
       relation_type, shared_morpheme_id, strength, 'in'
FROM word_relations;

-- 词元反查：一个词元牵出多少词、按词频排序（这就是产品的核心查询）
CREATE VIEW v_morpheme_words AS
SELECT p.morpheme_id, m.canonical_form, m.morpheme_type, m.gloss_zh,
       w.id AS word_id, w.lemma, f.rank,
       a.analysis_type, a.id AS analysis_id, p.surface_form
FROM analysis_parts p
JOIN morphemes m      ON m.id = p.morpheme_id
JOIN word_analyses a  ON a.id = p.analysis_id
JOIN words w          ON w.id = a.word_id
LEFT JOIN frequencies f ON f.word_id = w.id;

-- 变体归并视图：变体形 → 规范词元，用于「输入 im- 也能找到 in- 的所有词」
CREATE VIEW v_morpheme_variant_map AS
SELECT v.variant_norm, v.variant_form, v.variant_type, v.condition_note,
       v.morpheme_id, m.canonical_form, m.form_norm, m.morpheme_type,
       m.gloss_zh, v.confidence, v.is_canonical
FROM morpheme_variants v
JOIN morphemes m ON m.id = v.morpheme_id;

-- 质量面板：待复核、证据薄弱、未拆解、断段，一次查完
CREATE VIEW v_quality_panel AS
SELECT
  (SELECT COUNT(*) FROM words)                                            AS words_total,
  (SELECT COUNT(*) FROM words WHERE has_analysis = 1)                     AS words_analyzed,
  (SELECT COUNT(*) FROM words WHERE has_analysis = 0)                     AS words_unanalyzed,
  (SELECT COUNT(*) FROM word_analyses)                                    AS analyses_total,
  (SELECT COUNT(*) FROM word_analyses WHERE is_primary = 1)               AS analyses_primary,
  (SELECT COUNT(*) FROM word_analyses WHERE review_status = 'needs_review') AS analyses_needs_review,
  (SELECT COUNT(*) FROM word_analyses WHERE confidence < 0.6)             AS analyses_low_confidence,
  (SELECT COUNT(*) FROM morphemes)                                        AS morphemes_total,
  (SELECT COUNT(*) FROM morpheme_variants)                                AS variants_total,
  (SELECT COUNT(*) FROM word_relations)                                   AS relations_total,
  (SELECT COUNT(*) FROM v_analysis_span_check WHERE span_status = 'broken') AS analyses_broken_span;
