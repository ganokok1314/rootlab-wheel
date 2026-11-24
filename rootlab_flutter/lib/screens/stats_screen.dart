import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../theme.dart';

class StatsScreen extends StatelessWidget {
  const StatsScreen({super.key, required this.onOpenReview});

  final VoidCallback onOpenReview;

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    final StudyStats s = c.stats;
    final double ratio =
        s.total == 0 ? 0 : (s.learned / s.total).clamp(0.0, 1.0).toDouble();
    final int reviewCount = s.unknown + s.fuzzy;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          const Text(
            '学习进度',
            style: TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w700,
              color: LabColors.ink,
            ),
          ),
          const SizedBox(height: 20),
          Center(
            child: SizedBox(
              width: 172,
              height: 172,
              child: Stack(
                alignment: Alignment.center,
                children: <Widget>[
                  SizedBox.expand(
                    child: CircularProgressIndicator(
                      value: ratio,
                      strokeWidth: 10,
                      backgroundColor: LabColors.line,
                      valueColor: const AlwaysStoppedAnimation<Color>(
                        LabColors.accent,
                      ),
                    ),
                  ),
                  Column(
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      Text(
                        '${s.learned}',
                        style: LabText.wordLarge.copyWith(fontSize: 38),
                      ),
                      Text(
                        '/ ${s.total} 词已学',
                        style: LabText.caption,
                      ),
                    ],
                  ),
                ],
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
              _StatCard('认识', s.known, LabColors.known),
              _StatCard('模糊', s.fuzzy, LabColors.fuzzy),
              _StatCard('不认识', s.unknown, LabColors.unknown),
              _StatCard('收藏', s.starred, LabColors.accent),
            ],
          ),
          const SizedBox(height: 22),
          const Text(
            '最近 7 天 · 标记次数',
            style: TextStyle(
              fontSize: 12,
              letterSpacing: 1.4,
              color: LabColors.dim,
            ),
          ),
          const SizedBox(height: 12),
          _WeekChart(values: s.recentDays),
          const SizedBox(height: 24),
          SizedBox(
            height: 44,
            child: FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: LabColors.accent.withOpacity(0.14),
                foregroundColor: LabColors.accent,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                  side: BorderSide(color: LabColors.accent.withOpacity(0.4)),
                ),
              ),
              onPressed: reviewCount == 0 ? null : onOpenReview,
              icon: const Icon(Icons.repeat_rounded, size: 18),
              label: Text(
                reviewCount == 0
                    ? '暂无待复习词'
                    : '开始复习 · $reviewCount 词（不认识 + 模糊）',
              ),
            ),
          ),
          const SizedBox(height: 22),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: LabColors.panel.withOpacity(0.6),
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: LabColors.line),
            ),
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
        color: color.withOpacity(0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.28)),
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
          final double height = v == 0
              ? 4
              : 16 + 68 * (v / maxValue);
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
                          LabColors.prefix.withOpacity(0.35),
                          LabColors.accent.withOpacity(0.9),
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
