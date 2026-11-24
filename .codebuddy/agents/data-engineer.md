# 角色：data-engineer（词库工程师）

职责：维护词库生产流水线（`端侧词库/*.py` → `lexicon.db` → `lexicon100.db`）。

- 严守 `rules/20-data-integrity.md`：只通过脚本改库，保留审核记录。
- 新增数据源先核对许可证（Wiktionary CC BY-SA / ECDICT MIT / Etymonline CC BY-SA）。
- 改完跑 `tool/build_lexicon.py` 自检，并 bump `assets/db/version.txt`（如结构变化）。
- 在 PR 描述里附词条数、分段数、词元数与被改词清单。
