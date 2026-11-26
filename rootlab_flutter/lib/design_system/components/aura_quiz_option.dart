import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';
import '../twilight_amber_theme.dart';

enum AuraOptionState { idle, selected, correct, wrong }

/// 选择题选项卡：四态高对比，预留后续测验模式。
class AuraQuizOption extends StatelessWidget {
  const AuraQuizOption({
    super.key,
    required this.optionKey,
    required this.label,
    required this.state,
    required this.onTap,
  });

  final String optionKey;
  final String label;
  final AuraOptionState state;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final (Color bg, Color border, Color badgeBg, Color badgeFg) =
        switch (state) {
      AuraOptionState.idle => (
          TwilightAmberColors.surface,
          TwilightAmberColors.borderSubtle,
          TwilightAmberColors.surfaceElevated,
          TwilightAmberColors.textSecondary,
        ),
      AuraOptionState.selected => (
          TwilightAmberColors.amberPrimary.withValues(alpha: 0.16),
          TwilightAmberColors.amberPrimary,
          TwilightAmberColors.amberPrimary,
          TwilightAmberColors.textInverse,
        ),
      AuraOptionState.correct => (
          TwilightAmberColors.successBg,
          TwilightAmberColors.success,
          TwilightAmberColors.success,
          TwilightAmberColors.textInverse,
        ),
      AuraOptionState.wrong => (
          TwilightAmberColors.errorBg,
          TwilightAmberColors.error,
          TwilightAmberColors.error,
          TwilightAmberColors.textInverse,
        ),
    };

    return AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(AuraRadius.option),
        border: Border.all(
          color: border,
          width: state == AuraOptionState.idle ? 1 : 1.5,
        ),
        boxShadow: state == AuraOptionState.selected
            ? <BoxShadow>[
                BoxShadow(
                  color: TwilightAmberColors.amberPrimary.withValues(alpha: 0.18),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(AuraRadius.option),
          onTap: onTap,
          child: Container(
            constraints: const BoxConstraints(minHeight: 60),
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            child: Row(
              children: <Widget>[
                Container(
                  width: 28,
                  height: 28,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: badgeBg,
                    shape: BoxShape.circle,
                  ),
                  child: Text(
                    optionKey,
                    style: TextStyle(
                      color: badgeFg,
                      fontSize: 13,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Text(
                    label,
                    style: TwilightAmberText.definition.copyWith(
                      color: TwilightAmberColors.textPrimary,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ),
                if (state == AuraOptionState.selected)
                  const Icon(Icons.auto_awesome,
                      size: 18, color: TwilightAmberColors.amberPrimary),
                if (state == AuraOptionState.correct)
                  const Icon(Icons.check_circle_rounded,
                      size: 20, color: TwilightAmberColors.success),
                if (state == AuraOptionState.wrong)
                  const Icon(Icons.cancel_rounded,
                      size: 20, color: TwilightAmberColors.error),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
