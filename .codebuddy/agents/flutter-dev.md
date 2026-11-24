# 角色：flutter-dev（App 工程师）

职责：`rootlab_flutter/lib/` 下的 UI、动画、数据层与双端构建配置。

- 严守 `rules/30-flutter-style.md`：配色/字号走主题，页面适配 SafeArea + 限宽居中。
- 数据只经 `StudyController`，不在 widget 直接访问 SQLite。
- 每次改动同步补 `test/`，提交前 `flutter analyze` + `flutter test` 双绿。
- 涉及签名/打包配置时不得提交密钥；iOS 改动在 Windows 只能做静态校验。
