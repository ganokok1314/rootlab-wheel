import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';
import '../twilight_amber_theme.dart';
import 'aura_streak_badge.dart';

/// 里程碑庆祝卡：深夜舞台 + 吉祥物 + 双列统计。
class AuraMilestoneCard extends StatelessWidget {
  const AuraMilestoneCard({
    super.key,
    required this.title,
    required this.primaryValue,
    required this.primaryLabel,
    required this.secondaryTitle,
    required this.secondaryLabel,
    this.secondaryIcon = Icons.emoji_events_rounded,
  });

  final String title;
  final String primaryValue;
  final String primaryLabel;
  final String secondaryTitle;
  final String secondaryLabel;
  final IconData secondaryIcon;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(AuraRadius.card),
        border: Border.all(color: TwilightAmberColors.borderAmber),
      ),
      child: Column(
        children: <Widget>[
          Container(
            height: 140,
            decoration: const BoxDecoration(
              color: TwilightAmberColors.nightStage,
              borderRadius: BorderRadius.vertical(
                top: Radius.circular(AuraRadius.card),
              ),
            ),
            child: Stack(
              alignment: Alignment.center,
              children: <Widget>[
                const Positioned.fill(
                  child: CustomPaint(painter: _ConfettiPainter()),
                ),
                Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: <Widget>[
                    const AuraMascot(size: 56, waving: true),
                    const SizedBox(height: 10),
                    Container(
                      padding:
                          const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
                      decoration: BoxDecoration(
                        color: TwilightAmberColors.amberPrimary
                            .withValues(alpha: 0.16),
                        borderRadius: BorderRadius.circular(999),
                        border: Border.all(color: TwilightAmberColors.borderAmber),
                      ),
                      child: Text(
                        title,
                        style: const TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                          color: TwilightAmberColors.amberPrimary,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Row(
              children: <Widget>[
                Expanded(
                  child: _StatTile(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: <Widget>[
                        Text(
                          primaryValue,
                          style: const TextStyle(
                            fontSize: 26,
                            fontWeight: FontWeight.w700,
                            color: TwilightAmberColors.textPrimary,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(primaryLabel, style: TwilightAmberText.caption),
                      ],
                    ),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _StatTile(
                    child: Row(
                      children: <Widget>[
                        Icon(secondaryIcon,
                            size: 22, color: TwilightAmberColors.amberPrimary),
                        const SizedBox(width: 10),
                        Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: <Widget>[
                              Text(
                                secondaryTitle,
                                style: const TextStyle(
                                  fontSize: 14,
                                  fontWeight: FontWeight.w600,
                                  color: TwilightAmberColors.textPrimary,
                                ),
                              ),
                              Text(secondaryLabel,
                                  style: TwilightAmberText.caption),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _StatTile extends StatelessWidget {
  const _StatTile({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surfaceElevated,
        borderRadius: BorderRadius.circular(16),
      ),
      child: child,
    );
  }
}

class _ConfettiPainter extends CustomPainter {
  const _ConfettiPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final List<(double, double, double, Color)> bits = <(double, double, double, Color)>[
      (0.12, 0.22, 0.5, TwilightAmberColors.amberPrimary),
      (0.22, 0.68, 0.9, TwilightAmberColors.mistyRose),
      (0.78, 0.18, 0.4, TwilightAmberColors.periwinkleCool),
      (0.88, 0.62, 0.8, TwilightAmberColors.amberLight),
      (0.68, 0.78, 0.6, TwilightAmberColors.mistyRoseLight),
      (0.34, 0.14, 0.7, TwilightAmberColors.terracottaWarm),
    ];
    for (final (double dx, double dy, double rot, Color color) in bits) {
      canvas.save();
      canvas.translate(size.width * dx, size.height * dy);
      canvas.rotate(rot);
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          const Rect.fromLTWH(-3, -6, 6, 12),
          const Radius.circular(2),
        ),
        Paint()..color = color.withValues(alpha: 0.7),
      );
      canvas.restore();
    }
  }

  @override
  bool shouldRepaint(covariant _ConfettiPainter oldDelegate) => false;
}
