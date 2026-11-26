import 'package:flutter/material.dart';

import '../twilight_amber_colors.dart';
import '../twilight_amber_theme.dart';

/// 主 CTA：琥珀渐变 + 顶部高光边，52px / 14 圆角。
class AuraPrimaryButton extends StatefulWidget {
  const AuraPrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.trailingIcon,
    this.height = 52,
    this.expand = true,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? trailingIcon;
  final double height;
  final bool expand;

  @override
  State<AuraPrimaryButton> createState() => _AuraPrimaryButtonState();
}

class _AuraPrimaryButtonState extends State<AuraPrimaryButton> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final bool enabled = widget.onPressed != null;
    final VocabBrandExtension brand =
        Theme.of(context).extension<VocabBrandExtension>() ??
            VocabBrandExtension.standard;
    final Color fg =
        enabled ? TwilightAmberColors.textInverse : TwilightAmberColors.textMuted;

    final Widget content = Row(
      mainAxisSize: MainAxisSize.min,
      mainAxisAlignment: MainAxisAlignment.center,
      children: <Widget>[
        Text(
          widget.label,
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.2,
            color: fg,
          ),
        ),
        if (widget.trailingIcon != null) ...<Widget>[
          const SizedBox(width: 8),
          Icon(widget.trailingIcon, size: 18, color: fg),
        ],
      ],
    );

    return AnimatedScale(
      scale: _pressed ? 0.97 : 1,
      duration: const Duration(milliseconds: 100),
      curve: Curves.easeOut,
      child: GestureDetector(
        onTapDown: enabled ? (_) => setState(() => _pressed = true) : null,
        onTapUp: enabled ? (_) => setState(() => _pressed = false) : null,
        onTapCancel: enabled ? () => setState(() => _pressed = false) : null,
        onTap: widget.onPressed,
        child: Container(
          height: widget.height,
          width: widget.expand ? double.infinity : null,
          padding: widget.expand ? null : const EdgeInsets.symmetric(horizontal: 22),
          decoration: BoxDecoration(
            gradient: enabled ? brand.amberGradient : null,
            color: enabled ? null : TwilightAmberColors.surfaceElevated,
            borderRadius: BorderRadius.circular(brand.buttonRadius),
            border: Border.all(
              color: enabled
                  ? Colors.white.withValues(alpha: 0.28)
                  : TwilightAmberColors.borderSubtle,
            ),
            boxShadow: enabled
                ? <BoxShadow>[
                    BoxShadow(
                      color: TwilightAmberColors.amberPrimary.withValues(alpha: 0.18),
                      blurRadius: 18,
                      offset: const Offset(0, 6),
                    ),
                  ]
                : null,
          ),
          child: Center(child: content),
        ),
      ),
    );
  }
}

/// 次级实心：长春花蓝渐变，48px。
class AuraSecondaryButton extends StatefulWidget {
  const AuraSecondaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.height = 48,
    this.expand = true,
  });

  final String label;
  final VoidCallback? onPressed;
  final double height;
  final bool expand;

  @override
  State<AuraSecondaryButton> createState() => _AuraSecondaryButtonState();
}

class _AuraSecondaryButtonState extends State<AuraSecondaryButton> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final bool enabled = widget.onPressed != null;
    final VocabBrandExtension brand =
        Theme.of(context).extension<VocabBrandExtension>() ??
            VocabBrandExtension.standard;
    return AnimatedScale(
      scale: _pressed ? 0.97 : 1,
      duration: const Duration(milliseconds: 100),
      child: GestureDetector(
        onTapDown: enabled ? (_) => setState(() => _pressed = true) : null,
        onTapUp: enabled ? (_) => setState(() => _pressed = false) : null,
        onTapCancel: enabled ? () => setState(() => _pressed = false) : null,
        onTap: widget.onPressed,
        child: Container(
          height: widget.height,
          width: widget.expand ? double.infinity : null,
          padding: widget.expand ? null : const EdgeInsets.symmetric(horizontal: 18),
          decoration: BoxDecoration(
            gradient: enabled ? brand.periwinkleGradient : null,
            color: enabled ? null : TwilightAmberColors.surfaceElevated,
            borderRadius: BorderRadius.circular(brand.buttonRadius),
            border: Border.all(
              color: enabled
                  ? Colors.white.withValues(alpha: 0.18)
                  : TwilightAmberColors.borderSubtle,
            ),
          ),
          child: Center(
            child: Text(
              widget.label,
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: enabled
                    ? TwilightAmberColors.textPrimary
                    : TwilightAmberColors.textMuted,
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// 幽灵按钮：surface 底 + 细边。
class AuraGhostButton extends StatelessWidget {
  const AuraGhostButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.height = 48,
    this.expand = true,
    this.foreground,
    this.leadingIcon,
  });

  final String label;
  final VoidCallback? onPressed;
  final double height;
  final bool expand;
  final Color? foreground;
  final IconData? leadingIcon;

  @override
  Widget build(BuildContext context) {
    final VocabBrandExtension brand =
        Theme.of(context).extension<VocabBrandExtension>() ??
            VocabBrandExtension.standard;
    final bool enabled = onPressed != null;
    final Color fg = enabled
        ? (foreground ?? TwilightAmberColors.textSecondary)
        : TwilightAmberColors.textMuted;
    return Material(
      color: TwilightAmberColors.surface,
      borderRadius: BorderRadius.circular(brand.buttonRadius),
      child: InkWell(
        borderRadius: BorderRadius.circular(brand.buttonRadius),
        onTap: onPressed,
        child: Container(
          height: height,
          width: expand ? double.infinity : null,
          padding: expand ? null : const EdgeInsets.symmetric(horizontal: 16),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(brand.buttonRadius),
            border: Border.all(
              color: enabled
                  ? TwilightAmberColors.borderStrong
                  : TwilightAmberColors.borderSubtle,
            ),
          ),
          child: Center(
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: <Widget>[
                if (leadingIcon != null) ...<Widget>[
                  Icon(leadingIcon, size: 17, color: fg),
                  const SizedBox(width: 6),
                ],
                Text(
                  label,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: FontWeight.w500,
                    color: fg,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// 发音按钮：圆形，空闲 surfaceElevated，播放中琥珀。
class AuraAudioButton extends StatelessWidget {
  const AuraAudioButton({
    super.key,
    required this.onPressed,
    this.playing = false,
    this.size = 36,
    this.icon = Icons.volume_up_rounded,
  });

  final VoidCallback? onPressed;
  final bool playing;
  final double size;
  final IconData icon;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: playing
          ? TwilightAmberColors.amberPrimary
          : TwilightAmberColors.surfaceElevated,
      shape: const CircleBorder(),
      child: InkWell(
        customBorder: const CircleBorder(),
        onTap: onPressed,
        child: SizedBox(
          width: size,
          height: size,
          child: Icon(
            icon,
            size: size * 0.5,
            color: playing
                ? TwilightAmberColors.textInverse
                : TwilightAmberColors.textPrimary,
          ),
        ),
      ),
    );
  }
}
