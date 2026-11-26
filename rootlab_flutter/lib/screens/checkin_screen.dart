import 'package:flutter/material.dart';

import '../data/study_controller.dart';
import '../design_system/components/aura_buttons.dart';
import '../design_system/components/aura_milestone_card.dart';
import '../design_system/components/aura_streak_badge.dart';
import '../design_system/components/aura_word_card.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';

/// 每日打卡：连续天数、今日打卡、当月日历、累计里程碑。
class CheckInScreen extends StatelessWidget {
  const CheckInScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    final int streak = c.checkInStreak;
    final int totalDays = c.checkInDates.length;
    final bool done = c.checkedInToday;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 28),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Expanded(
                child: Text('每日打卡', style: TwilightAmberText.title),
              ),
              AuraStreakBadge(label: '$streak 天连续'),
            ],
          ),
          const SizedBox(height: 18),
          AuraWordCard(
            padding: const EdgeInsets.fromLTRB(20, 22, 20, 20),
            highlighted: true,
            child: Column(
              children: <Widget>[
                const AuraMascot(size: 64, waving: true),
                const SizedBox(height: 10),
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.baseline,
                  textBaseline: TextBaseline.alphabetic,
                  children: <Widget>[
                    Text(
                      '$streak',
                      style: TwilightAmberText.headword.copyWith(
                        fontSize: 52,
                        fontFamily: TwilightAmberText.sansFamily,
                        color: TwilightAmberColors.amberPrimary,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Text('天连续学习', style: TwilightAmberText.caption),
                  ],
                ),
                const SizedBox(height: 4),
                Text(
                  done
                      ? '今天已打卡，明天继续保持'
                      : '今天还没打卡，学完一组就来签到',
                  style: TwilightAmberText.caption.copyWith(
                    color: TwilightAmberColors.textSecondary,
                  ),
                ),
                const SizedBox(height: 16),
                AuraPrimaryButton(
                  label: done ? '今日已打卡' : '立即打卡',
                  trailingIcon:
                      done ? Icons.check_circle_rounded : Icons.bolt_rounded,
                  onPressed: done
                      ? null
                      : () async {
                          await c.checkInToday();
                        },
                ),
              ],
            ),
          ),
          const SizedBox(height: 22),
          const Text('本月打卡', style: TwilightAmberText.eyebrow),
          const SizedBox(height: 12),
          _MonthCalendar(
            checked: c.checkInDates,
            today: DateTime.now(),
          ),
          const SizedBox(height: 22),
          AuraMilestoneCard(
            title: '累计打卡 $totalDays 天',
            primaryValue: '$totalDays',
            primaryLabel: '累计打卡天数',
            secondaryTitle: '$streak',
            secondaryLabel: '当前连续天数',
          ),
        ],
      ),
    );
  }
}

class _MonthCalendar extends StatelessWidget {
  const _MonthCalendar({required this.checked, required this.today});

  final Set<String> checked;
  final DateTime today;

  @override
  Widget build(BuildContext context) {
    final int daysInMonth = DateTime(today.year, today.month + 1, 0).day;
    final int leading = DateTime(today.year, today.month, 1).weekday - 1;
    const List<String> weekdays = <String>['一', '二', '三', '四', '五', '六', '日'];

    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: TwilightAmberColors.borderSubtle),
      ),
      child: Column(
        children: <Widget>[
          Text(
            '${today.year} 年 ${today.month} 月',
            style: TwilightAmberText.caption.copyWith(
              color: TwilightAmberColors.textSecondary,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: <Widget>[
              for (final String label in weekdays)
                Expanded(
                  child: Center(
                    child: Text(
                      label,
                      style: TwilightAmberText.caption.copyWith(
                        fontSize: 11,
                        color: TwilightAmberColors.textMuted,
                      ),
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 6),
          GridView.count(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisCount: 7,
            mainAxisSpacing: 6,
            crossAxisSpacing: 6,
            children: <Widget>[
              for (int i = 0; i < leading; i++) const SizedBox.shrink(),
              for (int day = 1; day <= daysInMonth; day++)
                _DayCell(
                  day: day,
                  done: checked.contains(
                    StudyController.dateKey(
                      DateTime(today.year, today.month, day),
                    ),
                  ),
                  isToday: day == today.day,
                ),
            ],
          ),
        ],
      ),
    );
  }
}

class _DayCell extends StatelessWidget {
  const _DayCell({
    required this.day,
    required this.done,
    required this.isToday,
  });

  final int day;
  final bool done;
  final bool isToday;

  @override
  Widget build(BuildContext context) {
    final Color background = done
        ? TwilightAmberColors.amberPrimary
        : TwilightAmberColors.surfaceElevated;
    return Container(
      decoration: BoxDecoration(
        color: background,
        shape: BoxShape.circle,
        border: isToday && !done
            ? Border.all(color: TwilightAmberColors.amberPrimary, width: 1.4)
            : null,
      ),
      child: Center(
        child: Text(
          '$day',
          style: TextStyle(
            fontSize: 12,
            fontWeight: done || isToday ? FontWeight.w700 : FontWeight.w500,
            color: done
                ? TwilightAmberColors.textInverse
                : (isToday
                    ? TwilightAmberColors.amberPrimary
                    : TwilightAmberColors.textSecondary),
          ),
        ),
      ),
    );
  }
}
