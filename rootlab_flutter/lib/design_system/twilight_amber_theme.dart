import 'dart:ui' show lerpDouble;

import 'package:flutter/material.dart';

import 'twilight_amber_colors.dart';

/// 字体配对：英文词头/展示标题走衬线，UI 控件与正文走无衬线。
abstract final class TwilightAmberText {
  static const String sansFamily = 'PingFang SC';
  static const String serifFamily = 'Georgia';

  static const List<String> sansFallback = <String>[
    'PingFang SC',
    'Noto Sans SC',
    'Microsoft YaHei',
    'sans-serif',
  ];
  static const List<String> serifFallback = <String>[
    'Georgia',
    'Songti SC',
    'Noto Serif',
    'serif',
  ];

  /// 32px 衬线展示标题（英雄词卡 / 大标题）。
  static const TextStyle display = TextStyle(
    fontFamily: serifFamily,
    fontFamilyFallback: serifFallback,
    fontSize: 32,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.4,
    height: 1.15,
    color: TwilightAmberColors.textPrimary,
  );

  /// 34px 卡片正面词头。
  static const TextStyle headword = TextStyle(
    fontFamily: serifFamily,
    fontFamilyFallback: serifFallback,
    fontSize: 34,
    fontWeight: FontWeight.w700,
    letterSpacing: -0.3,
    height: 1.1,
    color: TwilightAmberColors.textPrimary,
  );

  static const TextStyle title = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 17,
    fontWeight: FontWeight.w700,
    color: TwilightAmberColors.textPrimary,
  );

  static const TextStyle body = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 15,
    height: 1.6,
    color: TwilightAmberColors.textPrimary,
  );

  static const TextStyle definition = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 15,
    height: 1.45,
    color: TwilightAmberColors.textDefinition,
  );

  static const TextStyle caption = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 12,
    height: 1.5,
    color: TwilightAmberColors.textSecondary,
  );

  static const TextStyle label = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 11,
    letterSpacing: 1.6,
    fontWeight: FontWeight.w600,
    color: TwilightAmberColors.textMuted,
  );

  /// 全大写眉标，如 WORD OF THE DAY。
  static const TextStyle eyebrow = TextStyle(
    fontFamily: sansFamily,
    fontFamilyFallback: sansFallback,
    fontSize: 11,
    letterSpacing: 1.2,
    fontWeight: FontWeight.w600,
    color: TwilightAmberColors.textSecondary,
  );
}

/// 品牌扩展：渐变与圆角，避免业务页面重复硬编码。
@immutable
class VocabBrandExtension extends ThemeExtension<VocabBrandExtension> {
  const VocabBrandExtension({
    required this.amberGradient,
    required this.periwinkleGradient,
    required this.mistyRoseGradient,
    required this.progressGradient,
    required this.twilightCardGradient,
    required this.heroHeaderGradient,
    required this.cardRadius,
    required this.heroRadius,
    required this.buttonRadius,
    required this.optionRadius,
    required this.tagRadius,
  });

  static const VocabBrandExtension standard = VocabBrandExtension(
    amberGradient: TwilightAmberColors.amberButtonGradient,
    periwinkleGradient: TwilightAmberColors.periwinkleButtonGradient,
    mistyRoseGradient: TwilightAmberColors.mistyRoseBannerGradient,
    progressGradient: TwilightAmberColors.progressGradient,
    twilightCardGradient: TwilightAmberColors.twilightCardGradient,
    heroHeaderGradient: TwilightAmberColors.heroHeaderGradient,
    cardRadius: AuraRadius.card,
    heroRadius: AuraRadius.hero,
    buttonRadius: AuraRadius.button,
    optionRadius: AuraRadius.option,
    tagRadius: AuraRadius.tag,
  );

  final LinearGradient amberGradient;
  final LinearGradient periwinkleGradient;
  final LinearGradient mistyRoseGradient;
  final LinearGradient progressGradient;
  final LinearGradient twilightCardGradient;
  final LinearGradient heroHeaderGradient;
  final double cardRadius;
  final double heroRadius;
  final double buttonRadius;
  final double optionRadius;
  final double tagRadius;

  @override
  VocabBrandExtension copyWith({
    LinearGradient? amberGradient,
    LinearGradient? periwinkleGradient,
    LinearGradient? mistyRoseGradient,
    LinearGradient? progressGradient,
    LinearGradient? twilightCardGradient,
    LinearGradient? heroHeaderGradient,
    double? cardRadius,
    double? heroRadius,
    double? buttonRadius,
    double? optionRadius,
    double? tagRadius,
  }) {
    return VocabBrandExtension(
      amberGradient: amberGradient ?? this.amberGradient,
      periwinkleGradient: periwinkleGradient ?? this.periwinkleGradient,
      mistyRoseGradient: mistyRoseGradient ?? this.mistyRoseGradient,
      progressGradient: progressGradient ?? this.progressGradient,
      twilightCardGradient: twilightCardGradient ?? this.twilightCardGradient,
      heroHeaderGradient: heroHeaderGradient ?? this.heroHeaderGradient,
      cardRadius: cardRadius ?? this.cardRadius,
      heroRadius: heroRadius ?? this.heroRadius,
      buttonRadius: buttonRadius ?? this.buttonRadius,
      optionRadius: optionRadius ?? this.optionRadius,
      tagRadius: tagRadius ?? this.tagRadius,
    );
  }

  @override
  VocabBrandExtension lerp(
    covariant ThemeExtension<VocabBrandExtension>? other,
    double t,
  ) {
    if (other is! VocabBrandExtension) {
      return this;
    }
    return VocabBrandExtension(
      amberGradient:
          LinearGradient.lerp(amberGradient, other.amberGradient, t) ?? amberGradient,
      periwinkleGradient:
          LinearGradient.lerp(periwinkleGradient, other.periwinkleGradient, t) ??
              periwinkleGradient,
      mistyRoseGradient:
          LinearGradient.lerp(mistyRoseGradient, other.mistyRoseGradient, t) ??
              mistyRoseGradient,
      progressGradient:
          LinearGradient.lerp(progressGradient, other.progressGradient, t) ??
              progressGradient,
      twilightCardGradient:
          LinearGradient.lerp(twilightCardGradient, other.twilightCardGradient, t) ??
              twilightCardGradient,
      heroHeaderGradient:
          LinearGradient.lerp(heroHeaderGradient, other.heroHeaderGradient, t) ??
              heroHeaderGradient,
      cardRadius: lerpDouble(cardRadius, other.cardRadius, t) ?? cardRadius,
      heroRadius: lerpDouble(heroRadius, other.heroRadius, t) ?? heroRadius,
      buttonRadius: lerpDouble(buttonRadius, other.buttonRadius, t) ?? buttonRadius,
      optionRadius: lerpDouble(optionRadius, other.optionRadius, t) ?? optionRadius,
      tagRadius: lerpDouble(tagRadius, other.tagRadius, t) ?? tagRadius,
    );
  }
}

ThemeData buildTwilightAmberTheme() {
  const ColorScheme scheme = ColorScheme.dark(
    primary: TwilightAmberColors.amberPrimary,
    onPrimary: TwilightAmberColors.textInverse,
    secondary: TwilightAmberColors.periwinkleCool,
    onSecondary: TwilightAmberColors.textPrimary,
    surface: TwilightAmberColors.surface,
    onSurface: TwilightAmberColors.textPrimary,
    error: TwilightAmberColors.error,
    onError: TwilightAmberColors.textInverse,
    outline: TwilightAmberColors.borderStrong,
  );

  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    colorScheme: scheme,
    scaffoldBackgroundColor: TwilightAmberColors.canvas,
    canvasColor: TwilightAmberColors.canvas,
    fontFamily: TwilightAmberText.sansFamily,
    fontFamilyFallback: TwilightAmberText.sansFallback,
    splashFactory: InkSparkle.splashFactory,
    textTheme: const TextTheme(
      displayLarge: TwilightAmberText.display,
      headlineMedium: TwilightAmberText.headword,
      titleLarge: TwilightAmberText.title,
      bodyLarge: TwilightAmberText.body,
      bodyMedium: TwilightAmberText.definition,
      bodySmall: TwilightAmberText.caption,
      labelLarge: TwilightAmberText.caption,
      labelSmall: TwilightAmberText.label,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.transparent,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      centerTitle: true,
      foregroundColor: TwilightAmberColors.textPrimary,
    ),
    dividerTheme: const DividerThemeData(
      color: TwilightAmberColors.borderSubtle,
      thickness: 1,
      space: 1,
    ),
    bottomSheetTheme: const BottomSheetThemeData(
      backgroundColor: TwilightAmberColors.surface,
      surfaceTintColor: Colors.transparent,
      modalBackgroundColor: TwilightAmberColors.surface,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(AuraRadius.hero)),
      ),
    ),
    dialogTheme: const DialogThemeData(
      backgroundColor: TwilightAmberColors.surfaceElevated,
      surfaceTintColor: Colors.transparent,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(AuraRadius.card)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: TwilightAmberColors.surface,
      hintStyle: TwilightAmberText.caption,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(AuraRadius.button),
        borderSide: const BorderSide(color: TwilightAmberColors.borderSubtle),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(AuraRadius.button),
        borderSide: const BorderSide(color: TwilightAmberColors.borderSubtle),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(AuraRadius.button),
        borderSide: const BorderSide(color: TwilightAmberColors.amberPrimary),
      ),
    ),
    switchTheme: SwitchThemeData(
      thumbColor: WidgetStateProperty.resolveWith((Set<WidgetState> states) {
        return states.contains(WidgetState.selected)
            ? TwilightAmberColors.textInverse
            : TwilightAmberColors.textSecondary;
      }),
      trackColor: WidgetStateProperty.resolveWith((Set<WidgetState> states) {
        return states.contains(WidgetState.selected)
            ? TwilightAmberColors.amberPrimary
            : TwilightAmberColors.surfaceElevated;
      }),
    ),
    extensions: const <ThemeExtension<dynamic>>[VocabBrandExtension.standard],
  );
}
