# 数据完整性规范（自动加载）

- 唯一权威词库：`端侧词库/out/lexicon.db`（全量）与 `rootlab_flutter/assets/db/lexicon100.db`（随包 100 词）。
- 生成链：`tool/build_lexicon.py` 从 `lexicon.db` 重建 `lexicon100.db`，可重复执行且自带自检（100 词、序号 1..100）。
- 改词库只允许两种途径：① 修改上游脚本并留审核记录；② 用 `apply_audit_*.py` 系列打补丁。禁止手改 db 不走脚本。
- `*.db.bak*` 是历史快照，不入库、不删（本地回滚用）。
- 词库版本：内容结构变化必须 bump `assets/db/version.txt`，App 启动据此决定重新复制内容库。
- `user.db`（学习进度）由 App 运行时生成，永不入库、永不被词库升级覆盖。
- 每次改库后在 PR 描述附：`python tool/build_lexicon.py` 的输出（词条数 / 分段数 / 词元数）。
