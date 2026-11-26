import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';
import '../twilight_amber_theme.dart';

/// 学习进度条：8px 圆角轨道，玫瑰 → 琥珀渐变。
class AuraProgressBar extends StatelessWidget {
  const AuraProgressBar({
    super.key,
    required this.value,
    this.label,
    this.height = 8,
  });

  final double value;
  final String? label;
  final double height;

  @override
  Widget build(BuildContext context) {
    final VocabBrandExtension brand =
        Theme.of(context).extension<VocabBrandExtension>() ??
            VocabBrandExtension.standard;
    final double clamped = value.clamp(0.0, 1.0).toDouble();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        if (label != null) ...<Widget>[
          Row(
            children: <Widget>[
              Text(label!, style: TwilightAmberText.caption),
              const Spacer(),
              Text(
                '${(clamped * 100).round()}%',
                style: TwilightAmberText.caption.copyWith(
                  color: TwilightAmberColors.amberPrimary,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
        ],
        ClipRRect(
          borderRadius: BorderRadius.circular(999),
          child: Stack(
            children: <Widget>[
              Container(height: height, color: TwilightAmberColors.surfaceElevated),
              FractionallySizedBox(
                widthFactor: clamped,
                child: Container(
                  height: height,
                  decoration: BoxDecoration(gradient: brand.progressGradient),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
