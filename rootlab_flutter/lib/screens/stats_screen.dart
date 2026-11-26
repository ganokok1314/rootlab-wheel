import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_buttons.dart';
import '../design_system/components/aura_milestone_card.dart';
import '../design_system/components/aura_streak_badge.dart';
import '../design_system/components/aura_word_card.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';
import '../theme.dart';

class StatsScreen extends StatelessWidget {
  const StatsScreen({super.key, required this.onOpenReview});

  final VoidCallback onOpenReview;

  int _streak(List<int> days) {
    int streak = 0;
    for (int i = days.length - 1; i >= 0; i--) {
      if (days[i] > 0) {
        streak++;
      } else {
        break;
      }
    }
    return streak;
  }

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    final StudyStats s = c.stats;
    final double ratio =
        s.total == 0 ? 0 : (s.learned / s.total).clamp(0.0, 1.0).toDouble();
    final int reviewCount = s.unknown + s.fuzzy;
    final int streak = _streak(s.recentDays);

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Expanded(
                child: Text('学习进度', style: TwilightAmberText.title),
              ),
              AuraStreakBadge(label: '$streak Day Streak 🔥'),
            ],
          ),
          const SizedBox(height: 24),
          Center(
            child: SizedBox(
              width: 176,
              height: 176,
              child: CustomPaint(
                painter: _RingProgressPainter(value: ratio),
                child: Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      Text(
                        '${s.learned}',
                        style: TwilightAmberText.headword.copyWith(
                          fontSize: 38,
                          fontFamily: TwilightAmberText.sansFamily,
                        ),
                      ),
                      Text('/ ${s.total} 词已学', style: LabText.caption),
                    ],
                  ),
                ),
              ),
            ),
          ),
          const SizedBox(height: 24),
          GridView.count(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisCount: 2,
            childAspectRatio: 2.1,
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            children: <Widget>[
              _StatCard('认识', s.known, TwilightAmberColors.success),
              _StatCard('模糊', s.fuzzy, TwilightAmberColors.warning),
              _StatCard('不认识', s.unknown, TwilightAmberColors.error),
              _StatCard('收藏', s.starred, TwilightAmberColors.amberPrimary),
            ],
          ),
          const SizedBox(height: 24),
          const Text('最近 7 天 · 标记次数', style: TwilightAmberText.eyebrow),
          const SizedBox(height: 12),
          _WeekChart(values: s.recentDays),
          const SizedBox(height: 24),
          AuraPrimaryButton(
            label: reviewCount == 0
                ? '暂无待复习词'
                : '开始复习 · $reviewCount 词',
            trailingIcon: reviewCount == 0 ? null : Icons.repeat_rounded,
            onPressed: reviewCount == 0 ? null : onOpenReview,
          ),
          const SizedBox(height: 22),
          AuraMilestoneCard(
            title: '累计标记 ${s.reviews} 次',
            primaryValue: '${s.learned}',
            primaryLabel: '已学单词',
            secondaryTitle: '${s.starred}',
            secondaryLabel: '收藏单词',
          ),
          const SizedBox(height: 22),
          AuraWordCard(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text(
                  '关于词库',
                  style: LabText.body.copyWith(fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 8),
                Text(
                  'v${c.lexiconVersion} · ${c.total} 词 · 逐词人工审核\n'
                  '词元切分、组合义、引申义与大语文讲解保存在随包 SQLite；'
                  '掌握度与学习流水保存在独立的用户库，升级词库不丢进度。\n'
                  '累计标记 ${s.reviews} 次。',
                  style: LabText.caption.copyWith(height: 1.7),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _RingProgressPainter extends CustomPainter {
  const _RingProgressPainter({required this.value});

  final double value;

  @override
  void paint(Canvas canvas, Size size) {
    const double stroke = 10;
    final Rect rect = Rect.fromLTWH(
      stroke / 2,
      stroke / 2,
      size.width - stroke,
      size.height - stroke,
    );
    canvas.drawArc(
      rect,
      0,
      2 * math.pi,
      false,
      Paint()
        ..color = TwilightAmberColors.surfaceElevated
        ..strokeWidth = stroke
        ..style = PaintingStyle.stroke,
    );
    if (value <= 0) {
      return;
    }
    final Paint progress = Paint()
      ..shader = const SweepGradient(
        startAngle: -math.pi / 2,
        endAngle: 3 * math.pi / 2,
        colors: <Color>[
          TwilightAmberColors.mistyRose,
          TwilightAmberColors.amberPrimary,
          TwilightAmberColors.amberLight,
        ],
      ).createShader(rect)
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.round
      ..style = PaintingStyle.stroke;
    canvas.drawArc(rect, -math.pi / 2, 2 * math.pi * value, false, progress);
  }

  @override
  bool shouldRepaint(covariant _RingProgressPainter oldDelegate) =>
      oldDelegate.value != value;
}

class _StatCard extends StatelessWidget {
  const _StatCard(this.label, this.value, this.color);

  final String label;
  final int value;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surfaceElevated,
        borderRadius: BorderRadius.circular(16),
      ),
      child: Row(
        children: <Widget>[
          Text(
            '$value',
            style: TextStyle(
              fontSize: 25,
              fontWeight: FontWeight.w700,
              color: color,
            ),
          ),
          const SizedBox(width: 10),
          Text(label, style: LabText.caption),
        ],
      ),
    );
  }
}

class _WeekChart extends StatelessWidget {
  const _WeekChart({required this.values});

  final List<int> values;

  @override
  Widget build(BuildContext context) {
    final int maxValue = values.fold<int>(
      1,
      (int previous, int v) => v > previous ? v : previous,
    );
    final DateTime now = DateTime.now();
    return SizedBox(
      height: 118,
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.end,
        children: List<Widget>.generate(7, (int i) {
          final DateTime day = DateTime(
            now.year,
            now.month,
            now.day - (6 - i),
          );
          final int v = i < values.length ? values[i] : 0;
          final double height = v == 0 ? 4 : 16 + 68 * (v / maxValue);
          return Expanded(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 7),
              child: Column(
                mainAxisAlignment: MainAxisAlignment.end,
                children: <Widget>[
                  Text(
                    v == 0 ? '' : '$v',
                    style: LabText.caption.copyWith(fontSize: 10),
                  ),
                  const SizedBox(height: 4),
                  Container(
                    height: height,
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(5),
                      gradient: LinearGradient(
                        begin: Alignment.bottomCenter,
                        end: Alignment.topCenter,
                        colors: <Color>[
                          TwilightAmberColors.mistyRose.withValues(alpha: 0.45),
                          TwilightAmberColors.amberPrimary,
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    '${day.month}/${day.day}',
                    style: LabText.caption.copyWith(fontSize: 10),
                  ),
                ],
              ),
            ),
          );
        }),
      ),
    );
  }
}
