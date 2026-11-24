# Flutter 开发规范（自动加载）

- 页面在 `lib/screens/`，可复用组件在 `lib/widgets/`，数据层在 `lib/data/`，主题集中在 `lib/theme.dart`。
- 配色只用 `LabColors`，文字样式只用 `LabText`，不要散落硬编码颜色/字号。
- 所有新页面必须套 `SafeArea` + `SingleChildScrollView`，正文用 `LayoutBuilder` 限宽 640dp 居中，适配平板/折叠屏。
- 数据访问走 `StudyController`，不要在 widget 里直接开 SQLite。
- 每个数据模型改动同步更新 `test/models_test.dart`；每个交互组件改动同步更新 `test/widgets_test.dart`。
- 提交前必须 `flutter analyze`（No issues）与 `flutter test`（全绿）双通过。
- 不锁方向、不加联网权限、不用已弃用的 `withOpacity`（用 `withValues(alpha:)`）。
