# 词根实验室 · 转盘背词（Flutter）

把之前的「背词转盘 / 词根合词动画」网页（`词根实验室/index.html`）搬到 Flutter，
做成 **iOS + Android 双端、完全离线** 的背词 App。内容取自项目里已经逐词人工审核过的
**前 100 词**，全部落在本地 SQLite，学习记录另库保存，升级词库不丢进度。

---

## 1. 它是什么

| 项 | 说明 |
|---|---|
| 词量 | 100 词（`word_audit.rule_seq = 1..100`：pass 77 / fix 10 / whole 13） |
| 内容 | 词元切分、词元中文原义、组合义、引申义、大语文讲解、词典释义、词源审计依据 |
| 数据库 | 随包只读内容库 `assets/db/lexicon100.db`（约 104 KB）+ 可写用户库 `user.db` |
| 主页面 | 深蓝夜色 + 环形转盘 + 词元合词动画（复刻网页的 Runner 时间轴） |
| 交互 | 左右拖动转盘换词、点击扇区看同族词、三档掌握度、收藏、语音解说、词表搜索、复习队列、进度统计 |
| 平台 | Android / iOS，纯离线，不申请网络与隐私权限 |

### 网页版 → Flutter 对照

| 网页（`词根实验室/index.html`） | App 实现 |
|---|---|
| `ROOTS` / `WORDS` / `CONFIG` 纯数据层 | `assets/db/lexicon100.db` 的 `words / word_parts / word_extensions / morphemes` |
| `Runner` 时间轴（drop → merge → surface → derived） | `lib/widgets/word_story.dart` 单个 `AnimationController` 分阶段驱动 |
| 中央「前缀 + 词根」合词大字 | `lib/widgets/wheel_dial.dart` 中心分段着色单词 + 词元扇区 |
| 「下一个 →」循环切词 | 转盘手势 + 底部「下一个 →」，100 词循环 |
| 女声解说 / 语音开关 | `flutter_tts` 中文朗读（无中文语音包时静默降级） |
| 进度 `01 / 08` | 外圈 100 刻度 + 底部进度条 + `07 / 100` |
| `localStorage` 语音设置 | `user.db` 的 `app_settings` |

另外把 `sist构词转轮.html` 的「转轮」概念并进了主转盘：**只有词缀可换、词根是词族核心**，
所以点击扇区展示的是「同词元关联词」，不会用假词糊弄用户。

---

## 2. 目录结构

```
rootlab_flutter/
├── pubspec.yaml                 # 依赖：sqflite / path / flutter_tts
├── assets/db/
│   ├── lexicon100.db            # 100 词只读内容库（随包发布）
│   └── version.txt              # 词库版本，启动时用于判断是否覆盖旧副本
├── lib/
│   ├── main.dart
│   ├── app.dart                 # 三页外壳：转盘背词 / 词表 / 进度
│   ├── theme.dart               # 复刻网页的深蓝配色、背景光晕
│   ├── data/
│   │   ├── models.dart          # WordEntry / WordPart / StudyStats ...
│   │   ├── lexicon_db.dart      # 资产库复制 + 只读查询
│   │   ├── user_db.dart         # 学习进度、事件流水、设置（可写）
│   │   ├── study_controller.dart# 全局状态（ChangeNotifier + InheritedNotifier）
│   │   └── speech_service.dart  # 中文 TTS 降级封装
│   ├── screens/
│   │   ├── study_screen.dart    # 主页面：转盘背词
│   │   ├── library_screen.dart  # 词表 / 搜索 / 筛选
│   │   └── stats_screen.dart    # 进度 / 近 7 天 / 复习入口
│   └── widgets/
│       ├── wheel_dial.dart      # 环形转盘（CustomPainter + 拖动手势）
│       ├── word_story.dart      # 合词动画 + 词义推导 + 讲解卡
│       └── settings_sheet.dart  # 设置面板
├── tool/
│   ├── build_lexicon.py         # 从 端侧词库/out/lexicon.db 重建内容库
│   ├── gen_app_icons.py         # 从 assets/icon_source.png 生成双端全套图标
│   ├── gen_android_icons.py     # 旧版程序绘制图标（已废弃，勿运行）
│   ├── gen_ios_icons.py         # 旧版程序绘制图标（已废弃，勿运行）
│   └── build_ios.sh             # macOS 一键打 IPA（校验 Xcode / 注入 Team ID / 导出）
├── ios/
│   ├── Runner/Info.plist        # 应用名、本地化、加密合规声明
│   ├── Runner/PrivacyInfo.xcprivacy  # App 隐私清单（已挂进 Copy Bundle Resources）
│   └── ExportOptions.plist.template  # IPA 导出方式模板
├── android/                     # Android 平台工程（含发布签名配置）
├── dist/词根实验室-v1.0.0.apk  # 已构建并验签的 Android 安装包
└── test/
```

---

## 3. 运行

环境：**Flutter 3.50.1 / Dart 3.14**（本工程平台目录与分析验证所用的版本）、
JDK 21 + Android SDK Platform 36 / Build-Tools 36.x（Android，已实测构建成功）、
**Xcode 26 + iOS 26 SDK**（iOS 上架必需，模板使用 SwiftPM 集成插件，无需 CocoaPods）。
`android/gradle/wrapper/gradle-wrapper.properties` 默认走腾讯云 Gradle 镜像，
`android/settings.gradle.kts` 优先使用阿里云 Maven 镜像，国内首次构建不用挂代理；
海外环境可把这两处改回官方源（文件内已注释官方地址）。
若你的 Flutter 版本更低，先执行一次
`flutter create --platforms=android,ios --org com.rootlab --project-name rootlab_wheel .`
重建平台目录（会保留 `lib/`、`pubspec.yaml`、`assets/`、`test/`）。

```bash
cd rootlab_flutter
flutter pub get
flutter analyze
flutter test

# Android
flutter run -d <android-device>
flutter build apk --release          # 通用包；也可 flutter build appbundle --release
flutter build apk --release --split-per-abi   # 按 ABI 出 3 个更小的包

# iOS（必须 macOS + Xcode；Windows / Linux 无法构建）
flutter run -d <ios-device>
bash tool/build_ios.sh <TEAM_ID> app-store   # 打 IPA，详见第 6 节
```

平台工程已随项目生成（`android/`、`ios/`），应用名「词根实验室」，
包名 `com.rootlab.rootlab_wheel`（iOS bundle id `com.rootlab.rootlabWheel`）。

本机实测的 Windows（Git Bash）构建前置命令：

```bash
export PATH="/c/Users/Administrator/flutter-sdk/flutter/bin:$PATH"
export JAVA_HOME="C:/Users/Administrator/java/jdk-21.0.13.1+2"
export PATH="$JAVA_HOME/bin:$PATH"
export ANDROID_HOME="C:/Users/Administrator/android-sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
flutter build apk --release
```

**验证结果（Windows + Flutter 3.50.1 / JDK 21 / Android SDK 36 实测）**

- `flutter analyze` → **No issues found**
- `flutter test` → **7 项全部通过**（含转盘拖动换词、合词动画终态渲染的真实 widget 测试）
- `flutter build apk --release` → **BUILD SUCCESSFUL**，产物
  `build/app/outputs/flutter-apk/app-release.apk`（约 47MB）
- `apksigner verify` 通过；`aapt2 dump badging` 确认 minSdk 24 / targetSdk 36、包名
  `com.rootlab.rootlab_wheel`、应用名「词根实验室」、无 `INTERNET` 权限、
  含 arm64-v8a / armeabi-v7a / x86_64 三套引擎、包内 100 词 SQLite 完整（1..100 连续）。
- 交付安装包：`dist/词根实验室-v1.0.0.apk`（自签名发布版，可直接安装）。
- **仍未做真机 / 模拟器运行**（本机无 Android 设备与系统镜像）；iOS 因没有 macOS + Xcode
  未构建 IPA，发布流程与工程侧准备见第 6 节。
- 签名：`android/key.properties` + `android/app/rootlab-release.jks` 是本地自签名密钥
  （已加入 `.gitignore`，密码写在 key.properties 里），仅供内部分发；正式上架请换成
  自己的 keystore 并妥善保管。删除这两个文件后会安全回落到模板 debug 签名。

#### 怎么自己看测试结果

```bash
flutter analyze                                  # 静态检查：输出 No issues found! 即通过
flutter test --reporter expanded                 # 逐个打印用例名，最易读
flutter test test/widgets_test.dart              # 只跑某一个文件
flutter test --plain-name "转盘"                  # 只跑名字含关键字的用例
flutter test --coverage                          # 额外生成 coverage/lcov.info
flutter test --machine > test_result.jsonl       # 机器可读，每行一条 JSON 事件
```

输出里 `00:02 +7: All tests passed!` 表示累计 7 个用例全部通过、耗时约 2 秒；
前面每行 `+N: 文件路径: 用例名` 是一个用例成功的记录。失败时会显示
`Expected: ... / Actual: ...` 的断言差异和堆栈，退出码非 0（可用 `echo $?` 查看）。
也可在 VS Code（装 Dart/Flutter 扩展）左侧「测试」面板或 Android Studio 的
Run 窗口里点绿色三角直接看每个用例的红绿状态与失败堆栈。

> 国内网络可设置 `PUB_HOSTED_URL=https://pub.flutter-io.cn`、
> `FLUTTER_STORAGE_BASE_URL=https://storage.flutter-io.cn`。

### 机型适配怎么解决的

核心思路：**不依赖厂商原生控件**。整个界面由 Flutter 引擎自绘（Skia / Impeller），
Dart 侧的逻辑像素按 `density` 自动换算成设备像素，因此不同分辨率、像素密度、ROM 的
显示效果一致；Android 侧只需处理「尺寸变化」「系统版本」「硬件能力」三类差异。

| 差异 | 处理方式 | 位置 |
|---|---|---|
| 屏幕尺寸 / 分辨率 | `SafeArea` + `LayoutBuilder`，正文最宽 640dp 居中；平板与折叠屏展开态不会被拉伸 | `lib/app.dart` |
| 小屏 / 横屏高度不足 | 主内容 `SingleChildScrollView`；转盘按屏幕短边收缩（短边 < 420dp 时取 0.78×短边，上限 330dp） | `study_screen.dart`、`wheel_dial.dart` |
| 旋转 / 分屏 / 折叠屏切换 | 不锁方向；`configChanges` 声明 `orientation\|screenSize\|smallestScreenSize\|screenLayout\|density\|fontScale\|uiMode`，配置变化不重建 Activity；`resizeableActivity=true` | `AndroidManifest.xml` |
| 系统超大字号 | 跟随系统字号但钳制在 0.85~1.3 倍，避免撑破按钮与转盘 | `lib/app.dart`（`MediaQuery.withClampedTextScaling`） |
| 像素密度 / 启动图标 | 5 档 mipmap（mdpi~xxxhdpi）+ Android 8+ 自适应图标，各厂商启动器的圆形 / 方形裁剪都能正常显示 | `android/app/src/main/res/` |
| 深色模式 / 冷启动白闪 | App 固定深色（复刻网页），`values` 与 `values-night` 启动主题统一深蓝底 | `res/values*/styles.xml`、`res/drawable*/launch_background.xml` |
| Android 版本 | minSdk 24（Android 7.0）/ targetSdk 36 / compileSdk 36（Flutter 3.50.1 默认值）；DDL 只用基础 SQL，兼容旧系统自带 SQLite | `android/app/build.gradle.kts` |
| CPU 架构 | 默认 fat APK 含 arm64-v8a / armeabi-v7a / x86_64；`--split-per-abi` 可出更小的分架构包 | 构建命令 |
| 存储权限 | 词库复制到应用私有目录、进度写 `user.db`，不碰外部存储，天然兼容 Android 10+ 分区存储 | `lib/data/*.dart` |
| 无触摸屏（车机 / TV） | `uses-feature touchscreen required=false`；用「下一个」按钮和词表仍可完整操作 | `AndroidManifest.xml` |
| 无中文 TTS / 无网络 | 语音静默降级；不申请 `INTERNET` 等任何权限，全离线 | `speech_service.dart`、manifest |

**双端共性**：`sqflite` 在两端都用系统 SQLite，内容库首次启动从 assets 复制到可写目录并以
`readOnly: true` 打开，`user.db` 独立建库；语音只调用 `flutter_tts` 的跨平台基础 API，
设备缺中文语音包时静默降级，动画与背词流程不受影响。

---

## 4. 数据怎么来的 / 怎么换

```bash
python tool/build_lexicon.py
# 可选：python tool/build_lexicon.py --source <lexicon.db> --out <lexicon100.db>
```

脚本读 `端侧词库/out/lexicon.db` 的 `word_audit`、`word_explanation`、`words`、
`definitions`、`frequencies`，生成：

| 表 | 内容 |
|---|---|
| `words` | 100 行词条卡（序号 / 词形 / 词性 / 频段 / 释义 / 审核结论 / 组合义 / 讲解） |
| `word_parts` | 208 行词元分段，1~N 段任意长度；整词词也保留一行 `role='whole'` |
| `word_extensions` | 157 行引申义 |
| `morphemes` / `word_morphemes` | 121 个词元索引，用于同族词反查 |
| `meta` | 词库版本与生成时间 |

脚本内置自检：必须 100 词、序号 1..100 连续、每词至少一段分段、无空引申义。

**扩词或改数据时**：改脚本 → 重跑 → 递增 `tool/build_lexicon.py` 里的 `DB_VERSION`
（脚本会同步写 `assets/db/version.txt`）→ 重新打包。App 启动时发现版本变化会覆盖旧的内容库副本，
`user.db` 原封不动，所以学习进度不会丢。

---

## 5. 已知边界

- 构建时 Flutter 3.50.1 会提示 `flutter_tts 4.2.5` 仍在应用 Kotlin Gradle Plugin：本次打包正常，
  但 Flutter 后续版本要求插件改用 Built-in Kotlin，届时需升级插件版本。
- 中文朗读依赖设备自带 TTS 语音包，个别 Android 机型可能无声（设置里可关）。
- 100 词是「前 100 词逐词审计」子集，不是全量 14,683 词；想扩到 1,000 / 10,000 词，
  需要相应扩展 `tool/build_lexicon.py` 的取数范围与转盘刻度密度。
- 引擎只做端侧查询，没有账号、云同步、联网发词；这符合「本地 SQLite」的原始要求。

---

## 6. 发布到 iPhone / App Store

### 6.1 与 Android 最大的区别：有硬门槛

| 门槛 | 要求 | 本工程状态 |
|---|---|---|
| 构建机 | **必须 macOS + Xcode**。`xcodebuild`、`codesign`、iOS SDK 是 Apple 专有工具，Windows / Linux 上没有；本机连 `flutter build ipa` 这个子命令都不存在 | ❌ 本机是 Windows，**打不出 IPA**，见 6.6 |
| Xcode / SDK | Apple 自 **2026-04-28** 起要求用 **Xcode 26 + iOS 26 SDK** 构建才能上传 App Store Connect | `tool/build_ios.sh` 会校验主版本 ≥ 26 |
| 部署目标 | 自 **2026-09-09** 起上传的 App 须 target **iOS 13+** | `IPHONEOS_DEPLOYMENT_TARGET = 15.0`，合规 |
| 开发者账号 | 免费 Apple ID 只能 Xcode 直装自己设备，签名 **7 天**过期；TestFlight / Ad Hoc / App Store 需 **Apple Developer Program**（官方中文页 99 美元/年，中国区按人民币结算，通常约 ¥688/年，以结算页为准） | 需自行注册 |
| 中国大陆区上架 | 需在 App Store Connect 填 **ICP / APP 备案号**（工信部 APP 备案，通常需已备案域名与云资源，办理按周计）；**只在海外区发布可在可售范围里取消中国大陆**，绕过这一项 | 需自行办理或调整发售地区 |
| 没有 Mac 怎么办 | 云 Mac（MacinCloud / MacStadium）、CI（Codemagic、GitHub Actions macOS runner、Bitrise） | 把整个 `rootlab_flutter/` 推上去即可 |

### 6.2 四条分发路径怎么选

| 路径 | 账号 | 适用 | 限制 |
|---|---|---|---|
| Xcode 直装 | 免费 Apple ID | 自己开发调试 | 仅本人设备，7 天后要重签，不能发给别人 |
| `development` / Ad Hoc IPA | 付费账号 | 小范围内测 | development 仅限已注册开发设备；Ad Hoc 需登记 UDID，设备数有上限 |
| **TestFlight** | 付费账号 | 推荐给测试用户 | 内部团队直接测；外部测试员最多 10,000 人，构建有效期 90 天，首个外部构建需 Beta 审核 |
| **App Store** | 付费账号 | 正式公开 | 完整审核 + 元数据 + 中国大陆区备案 |

### 6.3 工程里已经提前做好的 iOS 配置

- **标识**：应用名「词根实验室」、`CFBundleDisplayName` / `CFBundleName` 中文、`CFBundleDevelopmentRegion=zh-Hans`；bundle id `com.rootlab.rootlabWheel`；`TARGETED_DEVICE_FAMILY = 1,2`（iPhone + iPad）。
- **图标**：品牌图「词根 + 蓝色独眼怪物」存于 `assets/icon_source.png`（圆角外透明），`tool/gen_app_icons.py` 从中生成双端全套图标：Android 五档 mipmap + 自适应前景；iOS 15 张 AppIcon（含 1024 marketing），**不透明 RGB、无 alpha 通道**，避免上传时报 ITMS-90717。旧的 `gen_android_icons.py` / `gen_ios_icons.py` 是早期程序绘制版本，已废弃勿运行。
- **启动页**：`LaunchScreen.storyboard` / `Main.storyboard` 背景改成 `#05080F`，与 App 深色主题一致，消除冷启动白闪。
- **隐私清单**：`ios/Runner/PrivacyInfo.xcprivacy` 声明不追踪、不采集任何数据，仅保留 Flutter 引擎读写本 App 偏好设置所需的 `UserDefaults`（原因码 `CA92.1`），并已加入 Xcode 的 Copy Bundle Resources（Apple 自 2024-05-01 起要求）。
- **出口合规**：`Info.plist` 里 `ITSAppUsesNonExemptEncryption=false`，纯离线不加密，免每次提交重复填问卷。
- **签名钩子**：`Debug.xcconfig` / `Release.xcconfig` 用 `#include? "LocalTeam.xcconfig"` 可选引入签名 Team；该文件由脚本生成且已加入 `.gitignore`，**不用手改 `project.pbxproj`**。
- **适配**：iPhone / iPad 都不锁方向（iPad 四方向）、`SafeArea` + 640dp 限宽 + 字号钳制 0.85~1.3、TTS 无中文语音包静默降级，这些与 Android 共用同一套 Dart 代码；模板用 SwiftPM 集成插件，**不需要 `pod install`**。

### 6.4 在 Mac 上打 IPA

```bash
# 1) 装好 Xcode 26 并执行一次
sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept

# 2) 查 Team ID：developer.apple.com/account → Membership，
#    或 Xcode → Settings → Accounts → 选中 Team
bash tool/build_ios.sh <10位TEAM_ID> app-store      # 默认：上架 / TestFlight
bash tool/build_ios.sh <10位TEAM_ID> ad-hoc         # 指定设备安装
bash tool/build_ios.sh <10位TEAM_ID> development    # 开发设备
```

脚本会依次：拒绝非 macOS 环境 → 校验 Xcode 主版本与 Team ID 格式 → 写 `LocalTeam.xcconfig`
→ 由模板生成 `build/ios_export/ExportOptions.plist` → `flutter pub get` →
`flutter build ipa --release --export-options-plist ...`（Flutter 内部已带
`-allowProvisioningUpdates`，会自动处理证书与描述文件）。产物在 `build/ios/ipa/*.ipa`。

`ios/Flutter/Generated.xcconfig` 与 `ios/Flutter/ephemeral/` 是 `flutter pub get` 生成的本机
路径文件，交付包里已清理；**先跑一次脚本（内含 pub get）再打开 Xcode**，它们会自动重建。
首次打开 `ios/Runner.xcworkspace` 若提示信任 Swift Package，选信任即可；
若自动签名报「requires a development team」，确认 Team ID 是否正确、账号是否已加入计划。

### 6.5 上传与上架清单

1. 用 **Transporter** 或 Xcode → Window → Organizer → Distribute App 上传 IPA。
2. App Store Connect 新建 App：名称「词根实验室」、主语言简体中文、bundle id、SKU、可售范围。
3. 素材：6.9″ / 6.5″（iPad 版另需 13″）截图各 3~5 张、描述与关键词、技术支持网址、
   **隐私政策 URL**（即使不收集数据也常被要求）、联系方式。
4. 合规问卷：
   - 「App 隐私」选 **不收集数据**（须与 `PrivacyInfo.xcprivacy` 一致）；
   - **年龄分级**新问卷（2026-01-31 起必答）；
   - 出口合规（已声明不使用非豁免加密）；
   - 中国大陆区填 **APP 备案号**；内容版权说明（100 词与讲解为本项目自有内容）。
5. 提交审核，多数情况 1~2 天出结果；常见被拒点是截图与功能不符、缺隐私政策链接、
   4.2 功能完整性说明不足。本 App 无登录、无付费、无联网，无需提供 Demo 账号。

### 6.6 边界（务必看）

- 本机是 Windows，**没有 macOS / Xcode，所以没有实际打出 IPA，也没有在 iPhone 或模拟器上运行过**。
  iOS 侧本轮只做了静态校验：`Info.plist` / `PrivacyInfo.xcprivacy` / `ExportOptions` 均可被
  `plistlib` 解析、`project.pbxproj` 的 ID 唯一且括号/section 平衡、15 张图标尺寸正确且无 alpha、
  storyboard XML 合法、`build_ios.sh` 通过 `bash -n` 且在 Windows 上能给出明确拒绝提示。
- Dart 侧 `flutter analyze` / `flutter test 7 项` 与 Android APK 的验证不受影响。
- Apple 的账号价格、SDK 要求、备案规则会变，以 `developer.apple.com` 与 App Store Connect
  当前页面为准；第 6.1 节的日期来自 Apple 官方 Upcoming Requirements（2026-11 核对）。

### 6.7 APP / ICP 备案号怎么申请（中国大陆区）

**政策依据**：工信部信管〔2023〕105 号《关于开展移动互联网应用程序备案工作的通知》
（`ythxxfb.miit.gov.cn`，2023-07-21）及官方解读。要点：境内从事互联网信息服务的 APP
主办者须备案；由**网络接入服务提供者**（阿里云 / 腾讯云 / 华为云）或应用分发平台通过
「国家互联网基础资源管理系统」（`beian.miit.gov.cn`）**在线提交**，不用跑管局窗口；
省通信管理局在材料齐全准确后 **20 个工作日内**发放备案编号，短信 / 邮件通知，也可自行查询。
已有网站备案的主体**不需重填身份信息**，只补充 APP 信息即可。

**材料清单**

| 类别 | 内容 |
|---|---|
| 主体 | 个人：身份证 + 实名手机号 + 人脸核验；企业：营业执照 + 负责人身份 |
| 网络资源 | 已实名认证的域名 + 云主机（用于取得「备案服务码」） |
| APP 信息 | 名称（**必须与 App Store 上一致**）、包名 `com.rootlab.rootlabWheel`、签名证书信息、图标 |
| 表格 | 《互联网信息服务备案登记表》+ 承诺书 |
| 前置审批 | 新闻 / 出版 / 教育 / 影视 / 宗教类需主管部门批文（本项目不涉及） |

**流程**：域名实名认证 → 买云主机取得备案服务码 → 云商备案系统填主体 + APP 信息 →
人脸 / 短信核验 → 云商初审（通常 1~2 个工作日，以云商为准）→ 管局审核（法定 20 个工作日）
→ 拿到备案编号（形如「粤 ICP 备 2026XXXXXX 号-1A」，末尾 A 表示 APP，以实际下发为准）
→ 回填 App Store Connect + 在 App 里标注。

**本项目（纯离线、无服务器）的特殊卡点**

- 工信部条文针对「从事互联网信息服务的 APP」，但苹果自 **2023-09-29** 起对中国大陆区
  上架的 App 一律要求有效 ICP 备案号，App Store Connect 该字段是必填项，没有它进不了人工审核。
- 备案系统会要求填域名 / IP 等网络资源。纯离线 App 的通行做法：注册一个域名做 **App 官网 +
  隐私政策页**（上架本来也需要隐私政策 URL），并买最低配云主机取得备案服务码，一举两得。
  大致成本为域名 ¥50~100/年 + 云主机 ¥100~300+/年，备案本身免费；整体按约 1 个月排期。
- **不想走这一步**：在 App Store Connect 的可售范围里**取消中国大陆**，即可绕开备案，
  海外区正常上架。
- 社区有「纯离线单机 App 向 Apple 申请备案豁免」的经验分享，但**不是官方公开政策**，
  不能当作稳妥方案；真要走这条路请先向 Apple Developer Support 确认。
- 拿到备案号后，按工信部要求需「在 APP 显著位置标明备案编号，并在下方链接备案系统网址」。
  本项目当前**尚未实现该展示位**，拿到号后需在设置页补一个备案信息入口。
- 备案主体与 Apple 开发者账号主体保持一致（个人对个人、公司对公司），App 名称也要与
  备案信息一致，否则可能被退回。

> 来源级别：工信部 20 个工作日 / 在线提交 / 已备案主体免重填为官方条文；云商初审时长、
> 费用与编号格式为实践经验，以备案系统和云商当前页面为准（2026-11 核对）。

**备案 ≠ ICP 经营许可证（本项目不需要后者）**。《互联网信息服务管理办法》第三条 / 第四条 /
第十一条：通过互联网**有偿**提供信息属经营性，实行许可制度（ICP 证 / 增值电信业务经营许可证）；
**无偿**提供公开共享信息属非经营性，实行备案制度，且非经营者不得从事有偿服务。
本项目免费、无内购、无广告、无账号、纯离线，连「通过互联网提供信息服务」都不构成，
苹果中国区要的也只是**备案号**，不是 ICP 证。若以后加入付费内容 / 会员订阅 / 云同步等
有偿或经营性服务，需重新评估是否要办 ICP 证（通常要求企业主体与注册资本，个人基本办不了）。

### 6.8 安卓商店上架要求（国内 vs Google Play）

**国内主流商店（华为 / 小米 / OPPO / vivo / 应用宝 / 荣耀）通用门槛**

| 项 | 要求 | 本项目状态 |
|---|---|---|
| 开发者账号 | 实名认证：个人身份证 + 手持照；企业营业执照 | 需自行注册 |
| APP 备案号 | 包名 / 名称必须与备案信息一致（见 6.7） | ❌ 待办 |
| 软件著作权 | 需软著登记证书 / 电子版权证书；名称须与应用一致。中国版权保护中心在线办理，社区经验约 250 元、30 个工作日 | ❌ 待办 |
| 隐私政策 | 独立成文、链接始终可访问、入口不超过 2 次点击；首次启动弹窗需有明确「同意 / 拒绝」 | ❌ 待办（App 侧可加设置入口；因零数据采集可不弹窗，但商店可能要求） |
| 权限合规 | 按需动态申请、拒绝后不退出、不循环弹窗、同意前不采集设备标识符 | ✅ 零权限，天然满足 |
| 技术 | 较新的 targetSdk、自签名 APK 即可（商店不要求特定 CA）、图标与真实界面截图 | ✅ targetSdk 36、品牌图标齐全 |
| 审核 | 通常 1~3 个工作日；高频驳回点：名称泛化、隐私链接打不开、截图含水印、深色模式对比度不足 | 应用名「词根实验室」有辨识度；App 本身即深色 |

个人开发者在部分商店（如华为）无法开通应用内支付与推送，仅支持免费下载——本项目无此需求。
若目标是 **HarmonyOS NEXT 原生应用**，需另出 HAP 包（与 APK 不同），本次未涉及。

**Google Play（面向海外，与国内不互通）**

- 开发者账号：一次性注册费 **25 美元**；不要求 ICP 备案、不要求软著。
- 目标 API：自 **2026-08-31** 起，新应用和更新须 target **Android 16（API 36）+**；
  Wear OS / Automotive 需 API 35+，Android TV / XR 需 API 34+。✅ 本项目 targetSdk 36 已满足。
- 还需：隐私政策 URL、数据安全表单（声明收集/共享的数据，本项目选「不收集」）、
  内容分级问卷、目标受众声明、签名（建议用 AAB + Play 应用签名）。
- 现有应用须 target API 35+ 才能继续对新用户展示；低于则在更高版本系统上对新用户不可见。

> 来源级别：Google Play 的 API 36 日期来自 Android 官方开发者文档（2026-11 核对）；
> 国内商店资质与审核周期为各商店文档与开发者社区经验，以提交时商店页面为准。

### 6.9 词库在审核时算什么材料

**结论：不需要单独提交「词库版权证书」，但要能说明数据来源、并在被问到时提供许可证明。**
商店要的软著是「App 软件本身」的著作权（材料为源码 + 操作说明书），不是词库证书；
小米商店文档未列词典类专属资质，华为亦按普通应用处理；Apple《审核指南》5.2 要求
「只包含自己创建或已获许可的内容」，5.2.2 明确 **Authorization must be provided upon request**。

本 App 随包词库（`assets/db/lexicon100.db`）的实际来源：

| 内容 | 来源 / 许可 | 数量 |
|---|---|---|
| 中文释义、词性、频段标签 | ECDICT 英汉词典（GitHub: skywind3000/ECDICT，仓库 LICENSE 为 **MIT**） | 100 词的释义主要来自这里（源库中对应 216 条 zh-Hans 释义） |
| 部分词元中文义 | 同上（MIT） | 46 条 |
| 少量词元义 | Online Etymology Dictionary（本地来源表记为 **CC BY-SA 4.0**，作者 Douglas Harper） | 5 条（`ex / sub / port / ing / ion`），且导出时已压缩改写 |
| 构词切分 / 组合义 / 讲解 | 自建规则引擎 + 大模型逐词审计后人工定稿 | 83 条分析、100 条讲解 |

**建议准备的说明材料（放在审核「备注」或「版权/资质」栏，或做成 App 内「关于-数据来源」页）**

1. 一段中文来源声明：注明以上四类来源、原作者 / 项目名 / 链接、许可证名称、
   「本项目对部分词条做了筛选、压缩与中文改写」。
2. ECDICT 的 MIT 版权声明与许可证全文（仓库 LICENSE），随包保留署名：
   `Copyright (c) 2025 Linwei`。
3. Etymonline 部分：署名 Douglas Harper / etymonline.com、注明 CC BY-SA 4.0
   与「已改写」。**注意**：其官网当前页面无法直接抓取核验许可原文，提交前请复核；
   若想彻底消除相同方式共享义务，把这 5 条词元义改成自写即可（我可以帮你改并重生成库）。
4. 如审核员追问授权：提供上述来源页面的 URL / LICENSE 截图即可；本 App 无联网抓取、
   无第三方 SDK 采集内容，这一点可在备注里说明（Google Play 数据安全表单选「不收集」）。

> 来源级别：Apple guideline 5.2 / 5.2.2 与小米商店文档为官方条文（2026-11 核对）；
> 数量统计来自 `端侧词库/out/lexicon.db` 的 `sources` 表与随包库的实查结果。

### 6.10 将来做会员收费，还要哪些资质

**分水岭：从「非经营性」变成「经营性」。** 以下几条按「仅自营卖自己的会员、无第三方入驻」
的常见场景列出；若做成平台/社区/第三方内容入驻，要求会再加一档。

**① 主体与证照**

- 建议改为**企业主体**：营业执照 + 对公账户；个人开发者在国内多数商店无法开通应用内支付
  （如华为开发者社区指南明确个人仅支持免费下载）。相应地把软著、APP 备案主体变更为公司，
  三处名称必须一致。
- **ICP 经营许可证（增值电信业务 B25）不一定需要**：广东省通信管理局 2025 年问答明确，
  「企业利用自身网站、APP 以自营方式直接销售自身或其它企业的商品或服务，无其它单位或个人
  入驻销售的，不属于增值电信业务，无需取得《增值电信业务经营许可证》」；若做平台交易 / 第三方
  入驻 / 在线有偿信息服务，则通常需办（省内经营注册资本最低 100 万、全国 1000 万）。
- 若会员包含**在线出版内容**（网络连载、在线课程式出版物），另需评估《网络出版服务许可证》；
  本 App 词库随包离线，单纯会员解锁本地功能不涉及。
- **词库商用授权**：ECDICT 为 MIT，可商用但须保留版权与许可声明；Etymonline 的 CC BY-SA 4.0
  可商用但需署名 + 标注修改 + 相同方式共享。收费前建议按 6.9 所述先改写那 5 条，避免 SA 争议。

**② 平台支付规则**

- Apple：数字内容解锁 / 订阅**必须走 App 内购买（IAP）**，审核指南 3.1.1；自动续期订阅须
  持续至少 7 天、跨设备可用、订阅前明示权益与价格，并提供恢复购买机制（3.1.2）。
  除美国店面等例外，不得在 App 内引导外部支付。
- Google Play：数字商品一般走 Play 结算系统（Play Billing）；美国站点 2025 起允许外部支付，
  费率政策也在调整，以提审时 Play 管理中心当期政策为准。
- 国内安卓商店：用各商店内购或支付宝 / 微信支付商户号；商户号需企业营业执照 + 对公账户。

**③ 协议与用户权益**

- 会员服务协议、自动续费协议、更新后的隐私政策（账号、支付信息、第三方支付 SDK 要明示）、
  退款规则、未成年人条款、明码标价。
- 《消费者权益保护法实施条例》（2024-07-01 施行）：自动展期 / 自动续费须在用户接受服务前
  和续费日期前，**以显著方式提请消费者注意**——订阅页与扣费前提醒都要做。
- 发票与税务：企业主体开具发票、确认数字服务增值税处理；平台代扣部分以后台结算为准。

**④ 工程侧连锁改动**

需要新增账号体系、支付 / 订阅 SDK、订单与权益校验、恢复购买、服务端票据验证；那时就从
「纯离线 App」变成需要后端与用户数据的产品，隐私政策、SDK 清单、数据安全表单都要同步更新。

> 来源级别：广东通管局 2025 问答、Apple 审核指南 3.1.1/3.1.2、国务院《消费者权益保护法实施条例》
> 为官方条文（2026-11 核对）；商店内购主体限制来自开发者社区指南，以提审时页面为准。
