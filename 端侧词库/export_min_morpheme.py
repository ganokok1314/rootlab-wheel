#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""导出最小词元库，供人工确认。

  out/min_morpheme.csv        全量 13,391 条
  out/min_morpheme_core.csv   词缀 + 词根 + 组合形式（559 条，需要人看的就是这部分）
  out/min_morpheme_free.csv   自由词基 12,832 条（机器可信，抽查即可）
"""
import csv
import os
import sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "out", "split.db")

COLS = ["id", "form", "canonical", "mtype", "slot", "gloss_zh", "gloss_en",
        "n_word", "variants", "free_standing", "derived", "derived_from",
        "sense_ambiguous", "sense_ids", "legacy_ids"]
ORDER = ("case mtype when 'prefix' then 0 when 'suffix' then 1 when 'root' then 2 "
         "when 'combining_form' then 3 else 4 end, n_word desc, form")


def dump(name, where=""):
    path = os.path.join(HERE, "out", name)
    sql = "select %s from min_morpheme %s order by %s" % (",".join(COLS), where, ORDER)
    rows = [dict(zip(COLS, r)) for r in sqlite3.connect(DB).execute(sql)]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print("%-28s %6d" % (name, len(rows)))
    return rows


def main():
    dump("min_morpheme.csv")
    dump("min_morpheme_core.csv",
         "where mtype in ('prefix','suffix','root','combining_form')")
    dump("min_morpheme_free.csv", "where mtype='free_base'")


if __name__ == "__main__":
    main()
