import 'package:flutter/material.dart';

/// Twilight & Amber 原始色板。业务代码请优先走 Theme / VocabBrandExtension，
/// 仅组件库与主题构建允许直接引用本类。
abstract final class TwilightAmberColors {
  // Backgrounds & Surfaces
  static const Color canvas = Color(0xFF121024);
  static const Color canvasDeep = Color(0xFF0D0B1A);
  static const Color surface = Color(0xFF1C1936);
  static const Color surfaceElevated = Color(0xFF252147);
  static const Color surfaceSunken = Color(0xFF16132B);

  // Typography
  static const Color textPrimary = Color(0xFFF4F3FA);
  static const Color textSecondary = Color(0xFF9B97B8);
  static const Color textMuted = Color(0xFF6E6A8A);
  static const Color textInverse = Color(0xFF121024);
  static const Color textDefinition = Color(0xFFD8D6E8);

  // Brand & Accents
  static const Color amberPrimary = Color(0xFFF5B747);
  static const Color amberLight = Color(0xFFFAD074);
  static const Color amberDeep = Color(0xFFD98A2B);
  static const Color mistyRose = Color(0xFFF2A7B3);
  static const Color mistyRoseLight = Color(0xFFFAD2D8);
  static const Color periwinkleCool = Color(0xFF7E8CE0);
  static const Color periwinkleDeep = Color(0xFF4E5BB5);
  static const Color terracottaWarm = Color(0xFFD96B43);

  // Borders
  static const Color borderSubtle = Color(0x14F4F3FA); // 8%
  static const Color borderStrong = Color(0x29F4F3FA); // 16%
  static const Color borderAmber = Color(0x73F5B747); // 45%
  static const Color borderPeriwinkle = Color(0x737E8CE0); // 45%
  static const Color borderRose = Color(0x4DF2A7B3); // 30%

  // Semantic
  static const Color success = Color(0xFF34D399);
  static const Color successBg = Color(0x2434D399);
  static const Color warning = Color(0xFFFBBF24);
  static const Color warningBg = Color(0x24FBBF24);
  static const Color error = Color(0xFFFB7185);
  static const Color errorBg = Color(0x24FB7185);

  // Ambient
  static const Color twilightViolet = Color(0xFF361D59);
  static const Color twilightIndigo = Color(0xFF1B1738);
  static const Color nightStage = Color(0xFF281845);
  static const Color navSurface = Color(0xFF15122B);

  // Gradients
  static const LinearGradient amberButtonGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: <Color>[amberLight, amberPrimary, Color(0xFFE09632)],
  );

  static const LinearGradient periwinkleButtonGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: <Color>[Color(0xFF94A1F2), periwinkleCool, Color(0xFF5E6CC4)],
  );

  static const LinearGradient mistyRoseBannerGradient = LinearGradient(
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
    colors: <Color>[mistyRoseLight, mistyRose, Color(0xFFE38B9B)],
  );

  static const LinearGradient progressGradient = LinearGradient(
    begin: Alignment.centerLeft,
    end: Alignment.centerRight,
    colors: <Color>[mistyRose, amberPrimary],
  );

  static const LinearGradient twilightCardGradient = LinearGradient(
    begin: Alignment.topCenter,
    end: Alignment.bottomCenter,
    colors: <Color>[Color(0xFF2A1F4D), surface, Color(0xFF141129)],
  );

  static const LinearGradient heroHeaderGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: <Color>[twilightViolet, twilightIndigo],
  );
}

/// 间距与圆角，与 tokens 一一对应。
abstract final class AuraSpacing {
  static const double xs = 4;
  static const double sm = 8;
  static const double md = 12;
  static const double lg = 16;
  static const double xl = 20;
  static const double xxl = 24;
  static const double section = 32;
}

abstract final class AuraRadius {
  static const double tag = 8;
  static const double button = 14;
  static const double option = 16;
  static const double card = 22;
  static const double hero = 28;
  static const double pill = 999;
}
