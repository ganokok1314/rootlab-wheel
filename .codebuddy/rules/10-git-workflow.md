# Git 工作流（自动加载）

- 分支：`main` 受保护，禁止直接提交。功能从 main 切 `feat/简述`，修复切 `fix/简述`，文档 `docs/简述`。
- 提交信息：`feat|fix|refactor|docs|chore(scope): 简述`，例如 `feat(wheel): 增加同词元关联词跳转`。
- PR：至少 1 人 review，CI（`flutter analyze` + `flutter test`）绿了才合并。
- 提交前自检：`git status` 确认没有密钥、`*.db.bak*`、`build/`、`.dart_tool/`、`local.properties`。
- db 二进制变更需在提交说明里写清：改了哪个词、审核依据、是否 bump `assets/db/version.txt`。
- 改 `.codebuddy/` 等于改全组 AI 行为，提交前在群里说明并让至少一人看过。
