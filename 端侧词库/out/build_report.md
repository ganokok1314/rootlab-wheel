# 端侧词库构建报告

生成时间：2026-11-22 19:25

内容库 `out/lexicon.db`：**19.45 MB**（SQLite 单文件，可直接随包发布）

## 规模

| 指标 | 数量 |
|---|---|
| words_total | 14,683 |
| words_analyzed | 8,598 |
| words_unanalyzed | 6,085 |
| analyses_total | 8,613 |
| analyses_primary | 8,598 |
| morphemes_total | 6,179 |
| variants_total | 102 |
| relations_total | 6,560 |
| 人工精修分析 | 28 |
| 规则导入分析 | 8,585 |
| 词元（含义项未定） | 6,179 |
| 变体（含自动归并） | 103 |
| 词族关系（自动） | 6,526 |
| 词族候选被否（无共用词元） | 6,531 |
| 词形（屈折） | 4,077 |
| 媒体资源 | 1 |
| 因上游空段跳过 | 3 |

## 一致性校验

| 检查项 | 结果 |
|---|---|
| integrity_check | OK |
| foreign_key_violations | OK |
| analyses_broken_span | OK |
| analyses_no_primary | OK |
| analyses_empty_evidence | OK |
| parts_without_morpheme | OK |
| morphemes_without_gloss | **947** |
| multi_primary_violation | OK |

## 因上游数据空段跳过的词

college, confine, sacrifice

## 被跳过的人工关系（目标词不在库内）

- transmit → transmitter（词条不在库内）

## 质量分布

- 待复核分析：1,690 / 8,613
- 低置信（<0.6）分析：2
- 未拆解词条：6,085 / 14,683（诚实留空，不硬拆）
