---
description: 启动一个新协作任务：明确目标后自动分工、建分支、按契约并行开发
---

/kickoff 的任务： $ARGUMENTS

流程：
1. 读 `.codebuddy/CODEBUDDY.md`、`rules/` 与 `docs/contracts/`，确认技术栈与契约。
2. 把任务拆成 2–4 个独立子任务，标注负责角色（architect / data-engineer / flutter-dev / reviewer）。
3. 为每个子任务建议分支名（`feat/*` 或 `fix/*`），说明依赖关系。
4. 涉及词库改动时先确认许可证与版本号；涉及 UI 时列出需补的测试。
5. 输出一份分工表 + 验收标准，等负责人确认后开工。
