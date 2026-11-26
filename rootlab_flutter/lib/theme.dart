import 'package:flutter/material.dart';

import 'design_system/twilight_amber_colors.dart';
import 'design_system/twilight_amber_theme.dart';

/// 兼容门面：把旧版 `LabColors` / `LabText` 映射到 Twilight & Amber tokens。
/// 新代码请直接用 `TwilightAmberColors` / `TwilightAmberText` / `VocabBrandExtension`。
class LabColors {
  static const Color bg = TwilightAmberColors.canvasDeep;
  static const Color bgSoft = TwilightAmberColors.canvas;
  static const Color panel = TwilightAmberColors.surface;
  static const Color ink = TwilightAmberColors.textPrimary;
  static const Color dim = TwilightAmberColors.textSecondary;
  static const Color muted = TwilightAmberColors.textMuted;
  static const Color line = TwilightAmberColors.borderSubtle;
  static const Color accent = TwilightAmberColors.amberPrimary;
  static const Color accentSoft = TwilightAmberColors.amberLight;
  static const Color rose = TwilightAmberColors.mistyRose;
  static const Color surfaceElevated = TwilightAmberColors.surfaceElevated;

  /// 词根：最亮，视觉焦点
  static const Color root = TwilightAmberColors.textPrimary;

  /// 前缀：长春花蓝
  static const Color prefix = TwilightAmberColors.periwinkleCool;

  /// 后缀：陶土橙
  static const Color suffix = TwilightAmberColors.terracottaWarm;

  static const Color glow = Color(0x33F5B747);
  static const Color known = TwilightAmberColors.success;
  static const Color fuzzy = TwilightAmberColors.warning;
  static const Color unknown = TwilightAmberColors.error;

  static Color forRole(String role) {
    switch (role) {
      case 'prefix':
        return prefix;
      case 'suffix':
        return suffix;
      case 'whole':
        return accent;
      default:
        return root;
    }
  }
}

class LabText {
  static const String fontFamily = TwilightAmberText.sansFamily;
  static const String serifFamily = TwilightAmberText.serifFamily;

  static const TextStyle wordLarge = TextStyle(
    fontFamily: serifFamily,
    fontFamilyFallback: TwilightAmberText.serifFallback,
    fontSize: 42,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.8,
    color: LabColors.root,
    height: 1.1,
  );

  static const TextStyle wordMedium = TextStyle(
    fontFamily: serifFamily,
    fontFamilyFallback: TwilightAmberText.serifFallback,
    fontSize: 30,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.5,
    color: LabColors.root,
  );

  static const TextStyle body = TwilightAmberText.body;

  static const TextStyle caption = TwilightAmberText.caption;

  static const TextStyle label = TwilightAmberText.label;
}

ThemeData buildLabTheme() => buildTwilightAmberTheme();

/// 页面背景：午夜画布 + 极淡琥珀光晕，保持旧 API 兼容。
class LabBackground extends StatelessWidget {
  const LabBackground({super.key, this.child});

  final Widget? child;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(color: TwilightAmberColors.canvas),
      child: Stack(
        children: <Widget>[
          Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                gradient: RadialGradient(
                  center: const Alignment(0, -0.42),
                  radius: 1.15,
                  colors: <Color>[
                    TwilightAmberColors.amberPrimary.withValues(alpha: 0.05),
                    TwilightAmberColors.canvas.withValues(alpha: 0.0),
                  ],
                  stops: const <double>[0.0, 0.72],
                ),
              ),
            ),
          ),
          if (child != null) Positioned.fill(child: child!),
        ],
      ),
    );
  }
}
