# 词根实验室 · 项目记忆（团队共享）

> 用 WorkBuddy 打开本仓库目录即自动加载本文件与 `rules/`。改本文件=改全组 AI 行为，改前先在群里说。

## 一句话

给非英语母语学习者做的「按词元拆词 + 转盘背词」离线 App，Flutter 单工程同时出 Android / iOS，
数据全部来自本地 SQLite，零联网、零账号、零权限。

## 技术栈与关键命令

| 层 | 技术 | 命令 |
|---|---|---|
| App | Flutter 3.50.1 / Dart 3.14 | `flutter analyze`、`flutter test`、`flutter run` |
| 内容库构建 | Python 3 + sqlite3 | `python tool/build_lexicon.py`（在 `rootlab_flutter/` 下） |
| 词库上游 | Wiktionary(Wiktextract,CC BY-SA 4.0) + ECDICT(MIT) + wordfreq | 见 `端侧词库/README.md`、`词根实验室/技术方案.md` |
| Android 打包 | JDK 21 + Android SDK 36 + Gradle 9.5 | `flutter build apk --release`（产物 `dist/`） |
| iOS 打包 | macOS + Xcode 26 | `bash tool/build_ios.sh <TeamID> app-store` |

本机 Flutter SDK：`C:\Users\Administrator\flutter-sdk\flutter\bin`（不在 PATH，用前 export）。
国内网络设 `PUB_HOSTED_URL=https://pub.flutter-io.cn`、`FLUTTER_STORAGE_BASE_URL=https://storage.flutter-io.cn`。

## 目录地图

```
rootlab_flutter/      # 主工程（唯一可运行的 App）
  lib/                # data(模型/SQLite/控制器/TTS) + screens + widgets
  assets/db/          # lexicon100.db（随包只读词库，100 词）+ version.txt
  tool/               # build_lexicon.py / build_ios.sh / gen_*_icons.py
  android/ ios/       # 双端平台工程（已含签名钩子，勿提交密钥）
  dist/               # 发布产物 APK（体积大，LFS 或按需拉取）
端侧词库/              # 词库数据工厂：input(原始) + out(各阶段db/csv) + *.py 脚本
  out/lexicon.db      # 全量词库（上游产物，约 20MB）
词根实验室/            # 原型与研究：index.html(背词页)、技术方案.md、stage0(抓取缓存,不入库)
*.html / *.xmind      # 早期原型：sist构词转轮、词根构词转轮、思维导图
docs/contracts/       # 数据契约：词库 SQLite schema
```

## 数据流水线（重要）

```
Wiktionary/ECDICT/wordfreq
   → 端侧词库/*.py 切分+审计 → 端侧词库/out/lexicon.db
   → rootlab_flutter/tool/build_lexicon.py 抽取前100词 → assets/db/lexicon100.db
   → App 首次启动复制到可写目录（只读打开），学习进度写独立 user.db
```

- **词库版本升级只覆盖内容库，不动 user.db**（用户进度不丢）。改库必须 bump `assets/db/version.txt`。
- 100 词审核结论在 `端侧词库/out/audit_100.csv`（pass 77 / fix 10 / whole 13）。
- 切分与讲解为「规则引擎 + 逐词审计后人工定稿」，勿随意重跑 `split_words.py` 覆盖审计结果。

## 不可越过的红线

1. **不提交任何密钥**：`*.jks` / `key.properties` / `LocalTeam.xcconfig` / `local.properties` / `Generated.xcconfig`。
2. **不提交中间产物**：`stage0/pages/`（6.5 万抓取页）、`*.db.bak*`、`build/`、`.dart_tool/`、`.gradle/`。
3. **词库来源合规**：ECDICT=MIT 保留署名；Etymonline 5 条词元义 CC BY-SA 4.0（上架前建议改写为自写）；
   Wiktionary=CC BY-SA 4.0。任何新增数据源先查许可证再入库。
4. **main 受保护**：功能走 `feat/*`、修复走 `fix/*`，PR 至少 1 人 review + CI 绿。
5. 本 App 当前免费、纯离线、无账号——**不要擅自加联网采集或第三方 SDK**，会改变隐私/备案/资质口径。

## 常见问题

- 中文朗读依赖设备 TTS 语音包，无中文包时静默降级，不影响背词流程。
- 国内无法直连 Apple：iOS 必须 macOS + Xcode 构建，Windows 只能做前置配置。
- 发布/备案/资质/词库版权的完整说明见 `rootlab_flutter/README.md` 第 5–6 节。
