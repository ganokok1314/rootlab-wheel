import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';

/// 午夜画布：纯色底 + 可选低透明度植物剪影（仅首页 / 成就页），正文限宽居中。
class AuraScaffold extends StatelessWidget {
  const AuraScaffold({
    super.key,
    required this.child,
    this.showAmbient = false,
    this.maxContentWidth = 640,
    this.bottomNavigationBar,
  });

  final Widget child;
  final bool showAmbient;
  final double maxContentWidth;
  final Widget? bottomNavigationBar;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: TwilightAmberColors.canvas,
      resizeToAvoidBottomInset: true,
      body: Stack(
        children: <Widget>[
          if (showAmbient)
            const Positioned.fill(
              child: IgnorePointer(
                child: CustomPaint(painter: _AmbientFoliagePainter()),
              ),
            ),
          SafeArea(
            child: LayoutBuilder(
              builder: (BuildContext context, BoxConstraints constraints) {
                final double width =
                    math.min(constraints.maxWidth, maxContentWidth);
                return Center(
                  child: SizedBox(
                    width: width,
                    height: constraints.maxHeight,
                    child: child,
                  ),
                );
              },
            ),
          ),
        ],
      ),
      bottomNavigationBar: bottomNavigationBar,
    );
  }
}

/// 极低透明度有机叶片剪影，锚定右上 / 左下，避开阅读区。
class _AmbientFoliagePainter extends CustomPainter {
  const _AmbientFoliagePainter();

  @override
  void paint(Canvas canvas, Size size) {
    final Paint paint = Paint()
      ..color = TwilightAmberColors.periwinkleCool.withValues(alpha: 0.07)
      ..style = PaintingStyle.fill;

    void leaf(Offset center, double length, double width, double angle) {
      canvas.save();
      canvas.translate(center.dx, center.dy);
      canvas.rotate(angle);
      final Path path = Path()
        ..moveTo(0, -length / 2)
        ..quadraticBezierTo(width, 0, 0, length / 2)
        ..quadraticBezierTo(-width, 0, 0, -length / 2)
        ..close();
      canvas.drawPath(path, paint);
      canvas.restore();
    }

    leaf(Offset(size.width + 12, 96), 190, 54, -0.55);
    leaf(Offset(size.width - 6, 210), 150, 42, -0.95);
    leaf(Offset(size.width - 70, 34), 130, 36, 0.35);
    leaf(Offset(-16, size.height - 130), 210, 58, 0.62);
    leaf(Offset(38, size.height - 30), 160, 44, 0.95);
  }

  @override
  bool shouldRepaint(covariant _AmbientFoliagePainter oldDelegate) => false;
}
