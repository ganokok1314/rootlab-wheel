# Twilight & Amber Design System

> 面向 16–25 岁词汇学习者的暗色设计系统：午夜画布 + 内渐变琥珀暖意 + 极简独眼吉祥物。

本目录是设计系统的**唯一事实来源**（tokens 与规范）。Flutter 可执行实现位于
`rootlab_flutter/lib/design_system/`（Flutter 只能 import `lib/` 下的代码，故代码放在工程内）。

## 目录

```text
design-system/
├── README.md                          # 本文件：规范与落地说明
├── tokens/
│   └── twilight_amber_tokens.json     # 跨平台设计 tokens
└── (Flutter 实现) → rootlab_flutter/lib/design_system/
    ├── twilight_amber_colors.dart     # 颜色常量
    ├── twilight_amber_theme.dart      # ThemeData + VocabBrandExtension
    └── components/                    # Aura 组件族
```

## 硬性规则

1. **业务页面零硬编码颜色**：只用 `Theme.of(context).colorScheme`、`VocabBrandExtension`
   或 `TwilightAmberColors`，禁止在 `lib/screens/`、`lib/widgets/` 写 `Color(0xFF...)`。
2. **平面优先，渐变克制**：卡片/选项用纯色层级（canvas `#121024` → surface `#1C1936` →
   surfaceElevated `#252147`）+ 1px 细边（`rgba(244,243,250,0.08)`）。渐变只用于：
   主 CTA、选中态、英雄/里程碑庆祝卡。
3. **字体配对**：英文词头/展示标题用衬线（Georgia / Newsreader），UI 控件、音标、释义用无衬线
   （PingFang SC / Inter / SF Pro）。
4. **吉祥物克制**：腮红粉独眼小团只出现在连续学习、每日任务、里程碑、空状态，绝不进入答题干扰项。

## 组件映射（当前 App）

| 规范组件 | App 中的落点 |
| --- | --- |
| `AuraScaffold` | 全局背景 + 640dp 限宽 |
| `AuraPrimaryButton` | 「下一个 →」「开始复习」 |
| `AuraGhostButton` / `AuraSecondaryButton` | 掌握度三态、设置操作 |
| `AuraAudioButton` | 语音开关、单词发音 |
| `AuraTagPill` | 词表筛选、词性/等级标签 |
| `AuraStreakBadge` | 进度页连续学习徽章 |
| `AuraProgressBar` | 学习进度条（玫瑰→琥珀） |
| `AuraQuizOption` | 预留：后续测验模式 |
| `AuraWordCard` | 词表单词卡 |
| `AuraBottomNav` | 底部三页导航 |
| `AuraMilestoneCard` | 进度页里程碑卡 |

## Token 摘要

| 类别 | 值 |
| --- | --- |
| canvas / deep | `#121024` / `#0D0B1A` |
| surface / elevated | `#1C1936` / `#252147` |
| text primary / secondary / muted | `#F4F3FA` / `#9B97B8` / `#6E6A8A` |
| amber primary / light / deep | `#F5B747` / `#FAD074` / `#D98A2B` |
| misty rose / light | `#F2A7B3` / `#FAD2D8` |
| periwinkle cool / deep | `#7E8CE0` / `#4E5BB5` |
| terracotta | `#D96B43` |
| 圆角 | tag 8 / button 14 / option 16 / card 22 / hero 28 |

完整数值见 `tokens/twilight_amber_tokens.json`。
