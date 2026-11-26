import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';
import '../twilight_amber_theme.dart';

/// 标准内容卡：surface 底 + 1px 细边 + 22 圆角，可点击。
class AuraWordCard extends StatelessWidget {
  const AuraWordCard({
    super.key,
    required this.child,
    this.onTap,
    this.padding = const EdgeInsets.all(16),
    this.radius,
    this.highlighted = false,
  });

  final Widget child;
  final VoidCallback? onTap;
  final EdgeInsetsGeometry padding;
  final double? radius;
  final bool highlighted;

  @override
  Widget build(BuildContext context) {
    final VocabBrandExtension brand =
        Theme.of(context).extension<VocabBrandExtension>() ??
            VocabBrandExtension.standard;
    final double r = radius ?? brand.cardRadius;
    return Container(
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(r),
        border: Border.all(
          color: highlighted
              ? TwilightAmberColors.borderAmber
              : TwilightAmberColors.borderSubtle,
        ),
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(r),
          onTap: onTap,
          child: Padding(padding: padding, child: child),
        ),
      ),
    );
  }
}
