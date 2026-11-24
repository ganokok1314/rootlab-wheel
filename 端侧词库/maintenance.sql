-- ============================================================================
--  维护脚本：必须先把内容库挂上来；跨库视图只能是 TEMP VIEW（SQLite 限制）
--    ATTACH 'out/lexicon.db' AS lex;
--    .read maintenance.sql
-- ============================================================================

-- 1. 悬挂学习记录：内容库换版后词条 id 变了，这些记录需要重映射或清理
CREATE TEMP VIEW IF NOT EXISTS v_orphan_progress AS
SELECT p.* FROM user_progress p
WHERE NOT EXISTS (SELECT 1 FROM lex.words w WHERE w.id = p.word_id);

-- 2. 进度表里引用的词条是否还带分析（换版后分析可能被撤下）
CREATE TEMP VIEW IF NOT EXISTS v_progress_on_unanalyzed AS
SELECT p.user_id, p.word_id, w.lemma, p.state
FROM user_progress p JOIN lex.words w ON w.id = p.word_id
WHERE w.has_analysis = 0;

-- 2b. 换版重映射：内容库 id 重排后，按 lemma 找回新 id
CREATE TEMP VIEW IF NOT EXISTS v_progress_remap AS
SELECT p.user_id, p.word_id AS old_word_id, w.id AS new_word_id, p.lemma, p.state
FROM user_progress p
LEFT JOIN lex.words w ON w.lemma_norm = lower(replace(p.lemma, '-', ''))
WHERE w.id IS NULL OR w.id <> p.word_id;

-- 3. 每日复习队列（端侧最常见的一次查询，走 ix_up_due）
SELECT p.word_id, w.lemma, p.state, p.due_at, p.ease
FROM user_progress p JOIN lex.words w ON w.id = p.word_id
WHERE p.user_id = 'local' AND p.state IN ('learning','review')
ORDER BY p.due_at
LIMIT 50;

-- 4. 该用户点开最多的词元（产品侧观察「哪个词元最值得做内容」）
SELECT e.payload ->> '$.morpheme' AS morpheme_id, COUNT(*) AS taps
FROM user_events e
WHERE e.event_type = 'morpheme_tap'
GROUP BY 1 ORDER BY taps DESC LIMIT 20;

-- 5. 词元有效性巡检
--    「是不是词元」唯一能从语料内部自证的是「被几个词共用」：
--    只在一个词里出现的成分，无法区分是词元还是切分残余。
--    core   ≥3 词共用，有构词证据
--    usable =2 词共用，证据弱但成立
--    single =1 词，需要外部词元表或人工背书
--    unused =0 词，应当废弃
CREATE TEMP VIEW IF NOT EXISTS v_morpheme_validity AS
WITH u AS (
  SELECT p.morpheme_id AS mid,
         COUNT(*)                      AS n_use,
         COUNT(DISTINCT a.word_id)     AS n_word
  FROM lex.analysis_parts p
  JOIN lex.word_analyses a ON a.id = p.analysis_id
  WHERE p.morpheme_id IS NOT NULL
  GROUP BY 1
)
SELECT m.id, m.form_norm, m.morpheme_type, m.status, m.gloss_zh,
       IFNULL(u.n_word, 0) AS n_word,
       IFNULL(u.n_use, 0)  AS n_use,
       CASE WHEN IFNULL(u.n_word,0) >= 3 THEN 'core'
            WHEN IFNULL(u.n_word,0)  = 2 THEN 'usable'
            WHEN IFNULL(u.n_word,0)  = 1 THEN 'single'
            ELSE 'unused' END AS tier
FROM lex.morphemes m LEFT JOIN u ON u.mid = m.id;

-- 用法：SELECT tier, COUNT(*) FROM v_morpheme_validity GROUP BY 1;
-- 只看站得住的：SELECT * FROM v_morpheme_validity WHERE tier IN ('core','usable');

