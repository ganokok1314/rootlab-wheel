---
description: 以审查员身份只读检查当前改动，输出通过/打回与修改清单
---

/review

按 `.codebuddy/agents/reviewer.md` 的检查清单逐项核对：
1. `git status` / `git diff --stat` 看改了什么，有无密钥、备份库、缓存、绝对路径生成物。
2. 词库改动：走脚本？有审核记录？bump 版本？附统计？
3. Flutter 改动：跑 `flutter analyze` 与 `flutter test`，核对适配与主题规范。
4. 提交信息与分支命名是否合规。

只读，不改代码。输出：`结论（通过/打回）` + `必须修改项` + `建议项`。
