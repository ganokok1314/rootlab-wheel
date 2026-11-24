# -*- coding: utf-8 -*-
"""生成随包发布的 100 词精简 SQLite 词库（内容库，只读）。

数据来源：端侧词库/out/lexicon.db
  - word_audit         前 100 词逐词审计结论（顺序 = 学习顺序）
  - word_explanation   词元分段 / 组合义 / 引申义 / 讲解
  - words / definitions / frequencies  词形、释义、频段

输出：assets/db/lexicon100.db
  - 只含内容表；学习进度单独写在 user.db（见 lib/data/user_db.dart）
  - 内容库整包替换时不影响用户数据

用法：
    python tool/build_lexicon.py
    python tool/build_lexicon.py --source <lexicon.db> --out <lexicon100.db>
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT.parent / "端侧词库" / "out" / "lexicon.db"
DEFAULT_OUT = ROOT / "assets" / "db" / "lexicon100.db"
DB_VERSION = "1"

DDL = """
PRAGMA journal_mode = DELETE;
PRAGMA page_size = 4096;

CREATE TABLE meta (
  key   TEXT PRIMARY KEY,
  value TEXT NOT NULL
);

-- 词条卡：一行 = 一个词，转盘与词表都按 seq 顺序取
CREATE TABLE words (
  seq          INTEGER PRIMARY KEY,       -- 1..100，学习顺序 / 转盘顺序
  word_id      TEXT NOT NULL UNIQUE,
  lemma        TEXT NOT NULL,
  pos          TEXT,
  ipa          TEXT,
  syllables    INTEGER,
  grade_band   TEXT,                     -- 小学 / 初中 / 高中 / 大学
  freq_rank    INTEGER,
  meaning_zh   TEXT,                     -- 词典中文释义（前 3 义项）
  audit_seg    TEXT,                     -- 人工审核后的切分，如 'be- + come'
  verdict      TEXT,                     -- pass / fix / whole
  reason       TEXT,                     -- 审计判据（为什么不这么拆）
  principles   TEXT,
  kind         TEXT,                     -- split / whole
  synthesis    TEXT,                     -- 原则2：词元合成的最基本含义
  derivation   TEXT,                     -- 原则3：基本义如何推导出其它义
  narrative    TEXT,                     -- 原则4：大语文式讲解
  example      TEXT                      -- 词典例句（如有）
);
CREATE INDEX idx_words_lemma ON words(lemma);

-- 词元分段：一段一行，支持 1~N 段；whole 词也有一行 role='whole'
CREATE TABLE word_parts (
  word_id     TEXT NOT NULL,
  part_index  INTEGER NOT NULL,
  surface     TEXT NOT NULL,             -- 词面 / 规范写法，如 'be-'、'govern'、'-ment'
  gloss       TEXT,                     -- 该词元的中文原义
  role        TEXT NOT NULL,            -- prefix / root / suffix / whole
  PRIMARY KEY (word_id, part_index)
);

-- 引申义：逐条显现，对应页面「由此逐步推生」
CREATE TABLE word_extensions (
  word_id   TEXT NOT NULL,
  ext_index INTEGER NOT NULL,
  text      TEXT NOT NULL,
  PRIMARY KEY (word_id, ext_index)
);

-- 词元索引：点词元查同族词、转盘换词元时用
CREATE TABLE morphemes (
  form       TEXT PRIMARY KEY,          -- 去连字符后的规范形，如 'be' / 'ment'
  display    TEXT NOT NULL,             -- 带连字符写法，如 'be-' / '-ment'
  gloss      TEXT,
  role       TEXT NOT NULL,
  word_count INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE word_morphemes (
  word_id    TEXT NOT NULL,
  form       TEXT NOT NULL,
  part_index INTEGER NOT NULL,
  PRIMARY KEY (word_id, form, part_index)
);
CREATE INDEX idx_wm_form ON word_morphemes(form);
"""


def role_of(surface: str, index: int, total: int) -> str:
    s = surface.strip()
    if s.endswith("-") and not s.startswith("-"):
        return "prefix"
    if s.startswith("-"):
        return "suffix"
    if total == 1:
        return "whole"
    return "root"


def normalize_form(surface: str) -> str:
    return surface.strip().strip("-").lower()


def first_meanings(conn: sqlite3.Connection, word_id: str) -> str:
    rows = conn.execute(
        "SELECT definition FROM definitions WHERE word_id=? AND lang='zh-Hans' "
        "ORDER BY sense_no LIMIT 3",
        (word_id,),
    ).fetchall()
    parts = []
    for (definition,) in rows:
        text = " ".join((definition or "").split())
        if not text:
            continue
        # 单个义项过长时截断，避免卡片撑破
        parts.append(text[:64])
    return " | ".join(parts)


def example_of(conn: sqlite3.Connection, word_id: str) -> str | None:
    row = conn.execute(
        "SELECT example FROM definitions WHERE word_id=? AND lang='zh-Hans' "
        "AND example IS NOT NULL AND trim(example)<>'' LIMIT 1",
        (word_id,),
    ).fetchone()
    return row[0] if row else None


def build(source: Path, out: Path) -> None:
    if not source.exists():
        raise SystemExit(f"找不到源词库：{source}")
    src = sqlite3.connect(str(source))
    src.row_factory = sqlite3.Row

    audits = src.execute(
        "SELECT * FROM word_audit ORDER BY rule_seq"
    ).fetchall()
    if len(audits) != 100:
        print(f"[warn] word_audit 共 {len(audits)} 条（预期 100）")

    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    dst = sqlite3.connect(str(out))
    dst.executescript(DDL)

    part_rows: list[tuple] = []
    ext_rows: list[tuple] = []
    morph_rows: list[tuple] = []
    morph_meta: dict[str, dict] = {}
    part_count = 0
    split_count = 0
    whole_count = 0

    for a in audits:
        word_id, seq = a["word_id"], a["rule_seq"]
        exp = src.execute(
            "SELECT * FROM word_explanation WHERE word_id=?", (word_id,)
        ).fetchone()
        w = src.execute("SELECT * FROM words WHERE id=?", (word_id,)).fetchone()
        freq = src.execute(
            "SELECT rank, grade_band FROM frequencies WHERE word_id=?", (word_id,)
        ).fetchone()

        exp = exp or {}
        kind = exp["kind"] or ("whole" if a["verdict"] == "whole" else "split")
        if kind == "whole":
            whole_count += 1
        else:
            split_count += 1

        meaning = first_meanings(src, word_id)
        dst.execute(
            """INSERT INTO words
               (seq, word_id, lemma, pos, ipa, syllables, grade_band, freq_rank,
                meaning_zh, audit_seg, verdict, reason, principles, kind,
                synthesis, derivation, narrative, example)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                seq,
                word_id,
                a["lemma"],
                w["pos"] if w else None,
                w["ipa"] if w else None,
                w["syllables"] if w else None,
                (freq["grade_band"] if freq else None),
                (freq["rank"] if freq else None),
                meaning,
                a["audit_seg"],
                a["verdict"],
                a["reason"],
                a["principles"],
                kind,
                exp["synthesis"] or exp["basic_meaning"] or meaning,
                exp["derivation"] or "",
                exp["narrative"] or "",
                example_of(src, word_id),
            ),
        )

        # 词元分段
        try:
            parts = json.loads(exp["parts_json"] or "[]")
        except (TypeError, ValueError):
            parts = []
        if not parts:
            parts = [{"s": a["lemma"], "g": exp["synthesis"] or meaning or a["lemma"]}]

        for i, p in enumerate(parts):
            surface = str(p.get("s") or "").strip() or a["lemma"]
            gloss = (p.get("g") or "").strip()
            role = role_of(surface, i, len(parts))
            if kind == "whole":
                role = "whole"
            part_rows.append((word_id, i, surface, gloss, role))
            if role != "whole":
                form = normalize_form(surface)
                if form:
                    morph_rows.append((word_id, form, i))
                    m = morph_meta.setdefault(
                        form,
                        {"display": surface, "gloss": gloss, "role": role, "count": 0},
                    )
                    m["count"] += 1
                    if not m["gloss"] and gloss:
                        m["gloss"] = gloss
        part_count += len(parts)

        # 引申义
        try:
            exts = json.loads(exp["extensions"] or "[]")
        except (TypeError, ValueError):
            exts = []
        for i, text in enumerate(exts):
            t = str(text).strip()
            if t:
                ext_rows.append((word_id, i, t))

    dst.executemany(
        "INSERT INTO word_parts (word_id,part_index,surface,gloss,role) VALUES (?,?,?,?,?)",
        part_rows,
    )
    dst.executemany(
        "INSERT INTO word_extensions (word_id,ext_index,text) VALUES (?,?,?)",
        ext_rows,
    )
    dst.executemany(
        "INSERT INTO word_morphemes (word_id,form,part_index) VALUES (?,?,?)",
        morph_rows,
    )
    dst.executemany(
        "INSERT INTO morphemes (form,display,gloss,role,word_count) VALUES (?,?,?,?,?)",
        [
            (form, m["display"], m["gloss"], m["role"], m["count"])
            for form, m in morph_meta.items()
        ],
    )
    dst.executemany(
        "INSERT INTO meta (key,value) VALUES (?,?)",
        [
            ("db_version", DB_VERSION),
            ("word_count", str(len(audits))),
            ("generated_at", datetime.now(timezone.utc).isoformat(timespec="seconds")),
            ("source", "端侧词库/out/lexicon.db · word_audit + word_explanation"),
        ],
    )
    dst.commit()

    # ---- 自检 ----
    n_words = dst.execute("SELECT count(*) FROM words").fetchone()[0]
    seq_ok = dst.execute(
        "SELECT min(seq), max(seq), count(DISTINCT seq) FROM words"
    ).fetchone()
    no_parts = dst.execute(
        "SELECT count(*) FROM words w WHERE NOT EXISTS "
        "(SELECT 1 FROM word_parts p WHERE p.word_id=w.word_id)"
    ).fetchone()[0]
    bad_ext = dst.execute(
        "SELECT count(*) FROM word_extensions WHERE trim(text)=''"
    ).fetchone()[0]
    dst.execute("PRAGMA optimize")
    dst.execute("VACUUM")
    dst.close()
    src.close()

    assert n_words == 100, f"词数异常：{n_words}"
    assert seq_ok == (1, 100, 100), f"序号异常：{seq_ok}"
    assert no_parts == 0, f"{no_parts} 个词没有分段"
    assert bad_ext == 0, "存在空引申义"

    # Flutter 启动时按这个版本判断是否需要覆盖旧的资产库副本
    (out.parent / "version.txt").write_text(DB_VERSION, encoding="utf-8")

    print(f"生成完成：{out}")
    print(f"  词条 {n_words}（split {split_count} / whole {whole_count}）")
    print(f"  词元分段 {part_count} 行，词元索引 {len(morph_meta)} 个，引申义 {len(ext_rows)} 行")
    print(f"  文件大小 {out.stat().st_size / 1024:.1f} KB")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()
    build(args.source.resolve(), args.out.resolve())


if __name__ == "__main__":
    main()
