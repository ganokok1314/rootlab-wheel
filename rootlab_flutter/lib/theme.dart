import 'package:flutter/material.dart';

/// 复刻「词根实验室」网页的深蓝夜色视觉。
/// 原页面：--bg #05080f / --deep #f7faff / --light #6f95d8 / --accent #9ec4ff
class LabColors {
  static const Color bg = Color(0xFF05080F);
  static const Color bgSoft = Color(0xFF0B1220);
  static const Color panel = Color(0xFF101C31);
  static const Color ink = Color(0xFFE9EFFB);
  static const Color dim = Color(0xFF8496B4);
  static const Color line = Color(0x297AA0E0);
  static const Color accent = Color(0xFF9EC4FF);

  /// 词根：最亮，视觉焦点
  static const Color root = Color(0xFFF7FAFF);

  /// 前缀：同色系压低明度
  static const Color prefix = Color(0xFF6F95D8);

  /// 后缀：转轮页的暖橙，用来区分第三段
  static const Color suffix = Color(0xFFE3B77A);

  static const Color glow = Color(0x4D3A64B4);
  static const Color known = Color(0xFF67D6B0);
  static const Color fuzzy = Color(0xFFE3B77A);
  static const Color unknown = Color(0xFFE0828E);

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
  static const String fontFamily = 'PingFang SC';

  static const TextStyle wordLarge = TextStyle(
    fontSize: 42,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.8,
    color: LabColors.root,
    height: 1.1,
  );

  static const TextStyle wordMedium = TextStyle(
    fontSize: 30,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.5,
    color: LabColors.root,
  );

  static const TextStyle body = TextStyle(
    fontSize: 15,
    height: 1.65,
    color: LabColors.ink,
  );

  static const TextStyle caption = TextStyle(
    fontSize: 12,
    height: 1.5,
    color: LabColors.dim,
  );

  static const TextStyle label = TextStyle(
    fontSize: 11,
    letterSpacing: 2.2,
    color: Color(0x8098AFD6),
  );
}

ThemeData buildLabTheme() {
  const base = ColorScheme.dark(
    primary: LabColors.accent,
    secondary: LabColors.prefix,
    surface: LabColors.panel,
    onPrimary: LabColors.bg,
    onSurface: LabColors.ink,
    error: LabColors.unknown,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    colorScheme: base,
    scaffoldBackgroundColor: LabColors.bg,
    canvasColor: LabColors.bg,
    fontFamily: LabText.fontFamily,
    textTheme: const TextTheme(
      bodyMedium: LabText.body,
      bodySmall: LabText.caption,
      titleLarge: LabText.wordMedium,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      elevation: 0,
      centerTitle: true,
      foregroundColor: LabColors.ink,
    ),
    bottomNavigationBarTheme: const BottomNavigationBarThemeData(
      backgroundColor: LabColors.bgSoft,
      selectedItemColor: LabColors.accent,
      unselectedItemColor: LabColors.dim,
      type: BottomNavigationBarType.fixed,
      elevation: 0,
    ),
    dividerColor: LabColors.line,
    splashFactory: InkSparkle.splashFactory,
  );
}

/// 页面背景：中央蓝色径向光晕 + 四周压暗，和网页版一致。
class LabBackground extends StatelessWidget {
  const LabBackground({super.key, this.child});

  final Widget? child;

  @override
  Widget build(BuildContext context) {
    return DecoratedBox(
      decoration: const BoxDecoration(color: LabColors.bg),
      child: Stack(
        children: <Widget>[
          Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                gradient: RadialGradient(
                  center: const Alignment(0, -0.32),
                  radius: 1.05,
                  colors: <Color>[
                    LabColors.glow,
                    const Color(0x22162442),
                    Colors.transparent,
                  ],
                  stops: const <double>[0.0, 0.48, 0.82],
                ),
              ),
            ),
          ),
          Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                gradient: RadialGradient(
                  center: const Alignment(0, -0.1),
                  radius: 1.1,
                  colors: <Color>[
                    Colors.transparent,
                    Colors.transparent,
                    const Color(0x94000000),
                  ],
                  stops: const <double>[0.0, 0.5, 1.0],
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
