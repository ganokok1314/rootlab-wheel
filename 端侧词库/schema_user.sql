-- ============================================================================
--  morphemap · 端侧用户库 schema  v1
--  独立文件 user.db，与只读内容库 lexicon.db 通过 ATTACH 联查。
--  理由：内容库每季度整包替换，用户进度不能被覆盖。
--    ATTACH 'lexicon.db' AS lex;
--    SELECT * FROM user_progress p JOIN lex.words w ON w.id = p.word_id;
--  跨库无法建外键，词条删除时的悬挂记录由 v_orphan_progress 巡检。
-- ============================================================================

PRAGMA application_id = 0x4D505553;   -- 'MPUS'
PRAGMA user_version   = 1;
PRAGMA page_size      = 4096;
PRAGMA journal_mode   = WAL;          -- 用户库频繁小写，WAL 更稳
PRAGMA synchronous    = NORMAL;
PRAGMA foreign_keys   = ON;

CREATE TABLE user_progress (
  id             INTEGER PRIMARY KEY,
  user_id        TEXT NOT NULL DEFAULT 'local',   -- 多端同步时替换为账号 id
  word_id        TEXT NOT NULL,                   -- 逻辑外键 → lexicon.words.id
  lemma          TEXT,                            -- 冗余词面：换版重排 id 时用它重映射，别让用户进度丢
  state          TEXT NOT NULL DEFAULT 'new' CHECK (state IN
                   ('new','learning','review','mastered','ignored')),
  -- SM-2 / FSRS 通用字段：ease 与 interval 足以支撑两种算法
  ease           REAL    NOT NULL DEFAULT 2.5 CHECK (ease BETWEEN 1.3 AND 5.0),
  interval_days  INTEGER NOT NULL DEFAULT 0,
  due_at         TEXT,                            -- ISO8601 UTC
  reps           INTEGER NOT NULL DEFAULT 0,
  lapses         INTEGER NOT NULL DEFAULT 0,
  exposure_count INTEGER NOT NULL DEFAULT 0,      -- 卡片被看到几次（含未作答）
  last_grade     INTEGER,                         -- 上次评分 0..5
  last_seen_at   TEXT,
  is_favorite    INTEGER NOT NULL DEFAULT 0 CHECK (is_favorite IN (0,1)),
  note           TEXT,
  updated_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (user_id, word_id)
);
CREATE INDEX ix_up_due  ON user_progress(user_id, state, due_at);
CREATE INDEX ix_up_word ON user_progress(word_id);

-- 学习事件流：append-only。进度表是快照，这里是流水。
-- 有了流水，改算法（SM-2 → FSRS）可以离线重算，不必让用户重学一遍。
CREATE TABLE user_events (
  id          INTEGER PRIMARY KEY,
  user_id     TEXT NOT NULL DEFAULT 'local',
  word_id     TEXT NOT NULL,
  event_type  TEXT NOT NULL CHECK (event_type IN
                ('view','flip','grade','favorite','note','morpheme_tap','search_hit')),
  grade       INTEGER,
  duration_ms INTEGER,
  payload     TEXT,                               -- JSON：点了哪个词元、停留多久
  created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ix_ue_word ON user_events(user_id, word_id, created_at);
CREATE INDEX ix_ue_type ON user_events(user_id, event_type, created_at);

-- 学习会话（可选）：用于「今日学了 12 词 / 词元 5 个」这类统计
CREATE TABLE user_sessions (
  id         INTEGER PRIMARY KEY,
  user_id    TEXT NOT NULL DEFAULT 'local',
  started_at TEXT NOT NULL,
  ended_at   TEXT,
  n_words    INTEGER NOT NULL DEFAULT 0,
  n_new      INTEGER NOT NULL DEFAULT 0,
  n_review   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE user_meta (
  key   TEXT PRIMARY KEY,
  value TEXT
);

-- 注意：跨库视图不能建在 user.db 里（SQLite 不允许视图引用未 ATTACH 的库）。
-- 悬挂记录巡检放到 maintenance.sql，运行时先 ATTACH 'lexicon.db' AS lex。
