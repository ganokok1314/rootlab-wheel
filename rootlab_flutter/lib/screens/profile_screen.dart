import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_streak_badge.dart';
import '../design_system/components/aura_word_card.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';

/// 我的：个人概览、统计、打卡 / 设置 / 关于 / 重置入口。
class ProfileScreen extends StatelessWidget {
  const ProfileScreen({
    super.key,
    required this.onOpenCheckIn,
    required this.onOpenSettings,
    required this.onOpenCards,
  });

  final VoidCallback onOpenCheckIn;
  final VoidCallback onOpenSettings;
  final VoidCallback onOpenCards;

  Future<void> _confirmReset(BuildContext context, StudyController c) async {
    final bool? confirm = await showDialog<bool>(
      context: context,
      builder: (BuildContext dialogContext) => AlertDialog(
        title: const Text('重置学习记录？'),
        content: const Text('将清空掌握度、收藏、打卡与学习流水，词库内容不受影响。'),
        actions: <Widget>[
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('取消'),
          ),
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text(
              '重置',
              style: TextStyle(color: TwilightAmberColors.error),
            ),
          ),
        ],
      ),
    );
    if (confirm == true) {
      await c.resetProgress();
    }
  }

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    final StudyStats s = c.stats;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          const Text('我的', style: TwilightAmberText.title),
          const SizedBox(height: 18),
          AuraWordCard(
            padding: const EdgeInsets.all(18),
            child: Row(
              children: <Widget>[
                const AuraMascot(size: 56),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: <Widget>[
                      Text(
                        '词根学习者',
                        style: TwilightAmberText.title.copyWith(fontSize: 18),
                      ),
                      const SizedBox(height: 3),
                      Text(
                        '已学 ${s.learned} / ${s.total} 词 · 词库 v${c.lexiconVersion}',
                        style: TwilightAmberText.caption,
                      ),
                    ],
                  ),
                ),
                AuraStreakBadge(label: '${c.checkInStreak} 天'),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: <Widget>[
              Expanded(
                child: _StatTile(
                  label: '认识',
                  value: '${s.known}',
                  color: TwilightAmberColors.success,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _StatTile(
                  label: '模糊',
                  value: '${s.fuzzy}',
                  color: TwilightAmberColors.warning,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: _StatTile(
                  label: '不认识',
                  value: '${s.unknown}',
                  color: TwilightAmberColors.error,
                ),
              ),
            ],
          ),
          const SizedBox(height: 22),
          const Text('学习工具', style: TwilightAmberText.eyebrow),
          const SizedBox(height: 10),
          AuraWordCard(
            padding: EdgeInsets.zero,
            child: Column(
              children: <Widget>[
                _ActionTile(
                  icon: Icons.event_available_rounded,
                  title: '每日打卡',
                  subtitle: '连续 ${c.checkInStreak} 天 · 累计 ${c.checkInDates.length} 天',
                  onTap: onOpenCheckIn,
                ),
                const _TileDivider(),
                _ActionTile(
                  icon: Icons.style_rounded,
                  title: '单词卡片',
                  subtitle: '翻转卡片，逐词过一遍',
                  onTap: onOpenCards,
                ),
                const _TileDivider(),
                _ActionTile(
                  icon: Icons.tune_rounded,
                  title: '学习设置',
                  subtitle: '语音、自动跳词、合词动画',
                  onTap: onOpenSettings,
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          AuraWordCard(
            padding: EdgeInsets.zero,
            child: Column(
              children: <Widget>[
                _ActionTile(
                  icon: Icons.menu_book_rounded,
                  title: '关于词库',
                  subtitle: 'v${c.lexiconVersion} · ${c.total} 词 · 逐词人工审核',
                  onTap: () => _showAbout(context, c, s),
                ),
                const _TileDivider(),
                _ActionTile(
                  icon: Icons.restart_alt_rounded,
                  title: '重置学习记录',
                  subtitle: '清空掌握度、收藏与打卡',
                  danger: true,
                  onTap: () => _confirmReset(context, c),
                ),
              ],
            ),
          ),
          const SizedBox(height: 22),
          Center(
            child: Text(
              '词根实验室 · 纯离线 · 零账号',
              style: TwilightAmberText.caption.copyWith(
                color: TwilightAmberColors.textMuted,
              ),
            ),
          ),
        ],
      ),
    );
  }

  void _showAbout(BuildContext context, StudyController c, StudyStats s) {
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: TwilightAmberColors.surface,
      showDragHandle: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (BuildContext sheetContext) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 4, 20, 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            const Text('关于词库', style: TwilightAmberText.title),
            const SizedBox(height: 12),
            Text(
              'v${c.lexiconVersion} · ${c.total} 词 · 逐词人工审核\n'
              '词元切分、组合义、引申义与大语文讲解保存在随包 SQLite；'
              '掌握度与学习流水保存在独立的用户库，升级词库不丢进度。\n'
              '累计标记 ${s.reviews} 次 · 收藏 ${s.starred} 词。',
              style: TwilightAmberText.caption.copyWith(height: 1.7),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatTile extends StatelessWidget {
  const _StatTile({
    required this.label,
    required this.value,
    required this.color,
  });

  final String label;
  final String value;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surfaceElevated,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Text(
            value,
            style: TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w700,
              color: color,
            ),
          ),
          const SizedBox(height: 2),
          Text(label, style: TwilightAmberText.caption),
        ],
      ),
    );
  }
}

class _ActionTile extends StatelessWidget {
  const _ActionTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.onTap,
    this.danger = false,
  });

  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;
  final bool danger;

  @override
  Widget build(BuildContext context) {
    final Color accent = danger
        ? TwilightAmberColors.error
        : TwilightAmberColors.amberPrimary;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
          child: Row(
            children: <Widget>[
              Container(
                width: 36,
                height: 36,
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.12),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(icon, size: 19, color: accent),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: <Widget>[
                    Text(
                      title,
                      style: TwilightAmberText.body.copyWith(
                        fontWeight: FontWeight.w600,
                        color: danger
                            ? TwilightAmberColors.error
                            : TwilightAmberColors.textPrimary,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(subtitle, style: TwilightAmberText.caption),
                  ],
                ),
              ),
              const Icon(
                Icons.chevron_right_rounded,
                size: 20,
                color: TwilightAmberColors.textMuted,
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _TileDivider extends StatelessWidget {
  const _TileDivider();

  @override
  Widget build(BuildContext context) {
    return const Divider(
      height: 1,
      indent: 64,
      color: TwilightAmberColors.borderSubtle,
    );
  }
}
