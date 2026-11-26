import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';

/// 连续学习徽章：32px 胶囊 + 24px 腮红粉独眼吉祥物。
class AuraStreakBadge extends StatelessWidget {
  const AuraStreakBadge({super.key, required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 32,
      padding: const EdgeInsets.only(left: 4, right: 12),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: TwilightAmberColors.borderRose),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: <Widget>[
          const AuraMascot(size: 24),
          const SizedBox(width: 8),
          Text(
            label,
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: TwilightAmberColors.textPrimary,
            ),
          ),
        ],
      ),
    );
  }
}

/// 极简独眼吉祥物：腮红粉圆顶 + 两只深紫点眼。
class AuraMascot extends StatelessWidget {
  const AuraMascot({super.key, this.size = 24, this.waving = false});

  final double size;
  final bool waving;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: size,
      height: size,
      child: CustomPaint(
        painter: _MascotPainter(waving: waving),
      ),
    );
  }
}

class _MascotPainter extends CustomPainter {
  const _MascotPainter({required this.waving});

  final bool waving;

  @override
  void paint(Canvas canvas, Size size) {
    final double s = size.shortestSide;
    final Offset center = Offset(size.width / 2, size.height / 2 + s * 0.06);
    final Paint body = Paint()..color = TwilightAmberColors.mistyRose;
    canvas.drawCircle(center, s * 0.46, body);

    // 顶部小高光，让圆顶更柔和
    canvas.drawCircle(
      Offset(center.dx - s * 0.14, center.dy - s * 0.2),
      s * 0.18,
      Paint()..color = TwilightAmberColors.mistyRoseLight.withValues(alpha: 0.55),
    );

    final Paint eye = Paint()..color = const Color(0xFF2A1B3D);
    canvas.drawCircle(
      Offset(center.dx - s * 0.13, center.dy),
      s * 0.055,
      eye,
    );
    canvas.drawCircle(
      Offset(center.dx + s * 0.13, center.dy),
      s * 0.055,
      eye,
    );

    if (waving) {
      final Paint arm = Paint()
        ..color = TwilightAmberColors.mistyRose
        ..strokeWidth = s * 0.09
        ..strokeCap = StrokeCap.round;
      canvas.drawLine(
        Offset(center.dx + s * 0.34, center.dy + s * 0.05),
        Offset(center.dx + s * 0.52, center.dy - s * 0.22),
        arm,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _MascotPainter oldDelegate) =>
      oldDelegate.waving != waving;
}
