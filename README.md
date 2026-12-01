# 词根实验室（RootLab Wheel）

> 给非英语母语学习者做的「按词元拆词 + 转盘背词」离线 App，Flutter 单工程同时出 Android / iOS，
> 数据存本地 SQLite，零联网、零账号、零权限。

## 这是什么

- **目标**：以词典认可的词元为最小单位拆解英文单词，用转盘+合词动画讲解「词元如何合成词义」。
- **当前阶段**：100 词 MVP 已完成，Android 安装包已构建；iOS 工程配置已就绪，待 macOS 构建。
- **负责人**：项目发起者（PM）。日常分工见 `.codebuddy/agents/`。
- **WorkBuddy 项目**：用 WorkBuddy 打开本仓库目录即自动加载 `.codebuddy/` 的团队记忆与规范，
  无需手动配置。项目指令原文见 `PROJECT-INSTRUCTIONS.md`。

## 新人 5 步上手

1. **拿到仓库**
   ```bash
   git clone <仓库地址>
   cd <目录>
   ```

2. **装依赖、跑起来**
   ```bash
   export PUB_HOSTED_URL=https://pub.flutter-io.cn        # 国内网络
   export FLUTTER_STORAGE_BASE_URL=https://storage.flutter-io.cn
   cd rootlab_flutter
   flutter pub get
   flutter analyze && flutter test                        # 应全绿
   flutter run
   ```
   > Flutter 3.50.1 / Dart 3.14。Windows 本机 SDK 在 `C:\Users\Administrator\flutter-sdk\flutter\bin`（不在 PATH）。

3. **让 AI 认识这个项目**
   用 WorkBuddy 打开这个目录作为工作目录，它会自动读取 `.codebuddy/` 下的全部配置
   （项目记忆、团队规范、子代理、自定义命令）。**不需要手动配任何东西。**

4. **加入 WorkBuddy 项目空间**
   找负责人要邀请链接；申请后由管理员审批。加入后自动获得项目指令、资产库、项目级技能。
   Git 仓库协作邀请见下方「协作邀请」。

5. **验证一切正常**
   在工作目录下对 WorkBuddy 说：
   > 读一下 .codebuddy/CODEBUDDY.md 和 rules/，用 5 条以内告诉我这个项目的技术栈、常用命令、以及我不能做什么。

   能看到团队规范即配置生效。

## 目录约定

```
.codebuddy/               # 团队共享 AI 配置，进 Git，人人有份
├── CODEBUDDY.md          #   项目记忆（架构、命令、约定）
├── rules/                #   团队规范，自动加载
├── agents/               #   项目子代理：architect / data-engineer / flutter-dev / reviewer
└── commands/             #   /kickoff、/review、/rebuild-lexicon
docs/
├── contracts/            #   数据契约：词库 SQLite schema
└── 资产清单.md            #   入库范围与大文件重建指南
rootlab_flutter/          # 主工程（唯一可运行 App）
端侧词库/                  # 词库数据工厂
词根实验室/                # 原型与研究
词库资源/                  # 全量词根资源；用法见 词库资源/使用说明.md
.github/workflows/ci.yml  # PR 门禁：analyze + test + 词库完整性
PROJECT-INSTRUCTIONS.md   # 项目指令原文，粘贴到 WorkBuddy 项目设置
```

全量词根表、词素关联库、音频与 GIF 对照在 `词库资源/`。后续补充沿用同一目录，说明见 `词库资源/使用说明.md`。

## 协作约定

- 分支：`main` 受保护，从 main 切 `feat/xxx`、`fix/xxx`、`docs/xxx`
- 提交：`feat|fix|refactor|docs|chore(scope): 简述`
- PR：至少 1 人 review，CI 绿了才合；模板见 `.github/PULL_REQUEST_TEMPLATE.md`
- 改 `.codebuddy/` 等于改全组 AI 行为，改前先在群里说
- **密钥与中间产物不入库**，清单见 `docs/资产清单.md`（`*.jks`、`*.db.bak*`、`stage0/pages/` 等）

## 常用提示词

```
/kickoff 给转盘增加"按词元筛选"功能
/rebuild-lexicon
/review
```

或自然语言组队：
> 创建 3 个角色：数据工程师把 100 词库加上词源字段；Flutter 工程师在转盘页展示它；
> 审查员只读检查这两部分。三人同时开工，最后汇总。

## 协作邀请

- **Git 仓库协作**：见下方「仓库地址」与邀请方式（需负责人连接代码托管后生成邀请链接）。
- **WorkBuddy 项目空间**：找负责人要项目邀请链接，审批后加入。

<!-- 仓库地址与邀请链接由负责人接入托管平台后填入此处 -->

## 发布与合规

Android 打包/验签、iOS 上架、ICP/APP 备案、软著、词库来源版权、会员收费资质的完整说明，
见 `rootlab_flutter/README.md` 第 5–6 节。规则会变，以官方当前页面为准。
