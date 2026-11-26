import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';

enum AuraTagVariant {
  /// 话题 / 难度：长春花蓝底
  topic,

  /// 词性 / 中性标签：surfaceElevated
  pos,

  /// XP / 奖励：琥珀描边
  xp,
}

/// 语义标签 / 状态胶囊。
class AuraTagPill extends StatelessWidget {
  const AuraTagPill({
    super.key,
    required this.label,
    this.variant = AuraTagVariant.pos,
    this.selected = false,
    this.onTap,
    this.compact = false,
  });

  final String label;
  final AuraTagVariant variant;
  final bool selected;
  final VoidCallback? onTap;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    late final Color background;
    late final Color foreground;
    late final Color? border;

    switch (variant) {
      case AuraTagVariant.topic:
        background = selected
            ? TwilightAmberColors.amberPrimary.withValues(alpha: 0.18)
            : TwilightAmberColors.periwinkleCool.withValues(alpha: 0.18);
        foreground = selected
            ? TwilightAmberColors.amberPrimary
            : const Color(0xFFA9B4F5);
        border = selected ? TwilightAmberColors.borderAmber : null;
      case AuraTagVariant.xp:
        background = TwilightAmberColors.amberPrimary.withValues(alpha: 0.15);
        foreground = TwilightAmberColors.amberPrimary;
        border = TwilightAmberColors.borderAmber;
      case AuraTagVariant.pos:
        background = selected
            ? TwilightAmberColors.amberPrimary.withValues(alpha: 0.16)
            : TwilightAmberColors.surfaceElevated;
        foreground = selected
            ? TwilightAmberColors.amberPrimary
            : TwilightAmberColors.textSecondary;
        border = selected ? TwilightAmberColors.borderAmber : null;
    }

    final Widget pill = Container(
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 8 : 10,
        vertical: compact ? 3 : 4,
      ),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(compact ? 999 : 8),
        border: border == null ? null : Border.all(color: border),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 12,
          fontWeight:
              variant == AuraTagVariant.xp ? FontWeight.w600 : FontWeight.w500,
          color: foreground,
        ),
      ),
    );

    if (onTap == null) {
      return pill;
    }
    return GestureDetector(onTap: onTap, child: pill);
  }
}
