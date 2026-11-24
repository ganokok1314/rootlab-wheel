---
description: 从全量词库重建随包 100 词库并自检，输出统计供 PR 使用
---

/rebuild-lexicon

流程：
1. 进入 `rootlab_flutter/`，运行 `python tool/build_lexicon.py`。
2. 校验产物：词条数 100、序号 1..100、分段/词元/引申义数量非空。
3. 若结构变化，bump `assets/db/version.txt`。
4. 输出可直接粘进 PR 的统计块（词数 / 分段 / 词元 / 引申义 / 版本）。
5. 提醒：不要手改 db；改词用 `端侧词库/apply_audit_*.py` 系列并留审核记录。
