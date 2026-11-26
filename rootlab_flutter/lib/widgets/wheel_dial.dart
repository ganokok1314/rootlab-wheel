import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../data/models.dart';
import '../design_system/twilight_amber_colors.dart';
import '../theme.dart';

/// 背词转盘：外圈 100 个刻度表示词库进度，内圈扇区是当前词的词元分段。
/// - 水平拖动转盘 = 换词（和网页版「下一个 →」一致，可循环）
/// - 点击扇区 = 查看该词元的同族词
/// - 中心 = 当前单词（按词元角色分段着色）+ 词性 / 进度
class WheelDial extends StatefulWidget {
  const WheelDial({
    super.key,
    required this.word,
    required this.index,
    required this.total,
    required this.masteryList,
    required this.onStep,
    required this.onPartTap,
  });

  final WordEntry word;
  final int index;
  final int total;
  final List<int> masteryList;
  final ValueChanged<int> onStep;
  final ValueChanged<WordPart> onPartTap;

  @override
  State<WheelDial> createState() => _WheelDialState();
}

class _WheelDialState extends State<WheelDial> {
  double _angle = 0;
  double _dragAccum = 0;
  int _selected = -1;

  static const double _dragThreshold = 30;

  @override
  void didUpdateWidget(covariant WheelDial oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.word.wordId != widget.word.wordId) {
      _selected = -1;
      int delta = widget.index - oldWidget.index;
      if (delta.abs() > widget.total ~/ 2 && widget.total > 0) {
        delta = delta > 0 ? delta - widget.total : delta + widget.total;
      }
      _angle += delta * 2 * math.pi / math.max(widget.total, 1);
    }
  }

  void _step(int direction) {
    widget.onStep(direction);
  }

  void _onDragUpdate(DragUpdateDetails details) {
    _dragAccum += details.delta.dx;
    while (_dragAccum <= -_dragThreshold) {
      _dragAccum += _dragThreshold;
      _step(1);
    }
    while (_dragAccum >= _dragThreshold) {
      _dragAccum -= _dragThreshold;
      _step(-1);
    }
  }

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (BuildContext context, BoxConstraints constraints) {
        // 小屏手机与横屏时按短边收缩，避免转盘把讲解内容挤到屏幕外。
        final double shortest = MediaQuery.of(context).size.shortestSide;
        final double maxSize = shortest < 420 ? shortest * 0.78 : 330.0;
        final double size = math.min(constraints.maxWidth, maxSize);
        final double radius = size / 2;
        final double innerRadius = radius * 0.79;
        final int n = widget.word.parts.length.clamp(1, 6).toInt();
        final double sweep = 2 * math.pi / n;

        return Center(
          child: SizedBox(
            width: size,
            height: size,
            child: GestureDetector(
              behavior: HitTestBehavior.opaque,
              onHorizontalDragUpdate: _onDragUpdate,
              onHorizontalDragEnd: (_) => _dragAccum = 0,
              onHorizontalDragCancel: () => _dragAccum = 0,
              child: TweenAnimationBuilder<double>(
                tween: Tween<double>(begin: _angle, end: _angle),
                duration: const Duration(milliseconds: 620),
                curve: Curves.easeOutCubic,
                builder: (BuildContext context, double angle, Widget? child) {
                  return CustomPaint(
                    painter: _DialPainter(
                      parts: widget.word.parts,
                      total: widget.total,
                      index: widget.index,
                      masteryList: widget.masteryList,
                      rotation: angle,
                      selected: _selected,
                    ),
                    child: child,
                  );
                },
                child: Stack(
                  children: <Widget>[
                    ..._buildPartLabels(size, innerRadius, sweep),
                    _buildCenter(size),
                  ],
                ),
              ),
            ),
          ),
        );
      },
    );
  }

  List<Widget> _buildPartLabels(
      double size, double innerRadius, double sweep) {
    final List<WordPart> parts = widget.word.parts;
    final int n = parts.length.clamp(1, 6).toInt();
    final double cx = size / 2;
    final double cy = size / 2;
    final List<Widget> labels = <Widget>[];
    for (int i = 0; i < n && i < parts.length; i++) {
      final double angle = -math.pi / 2 + (i + 0.5) * sweep;
      final double x = cx + innerRadius * 0.73 * math.cos(angle);
      final double y = cy + innerRadius * 0.73 * math.sin(angle);
      final WordPart part = parts[i];
      final Color color = LabColors.forRole(part.role);
      labels.add(
        Positioned(
          left: x - 48,
          top: y - 20,
          width: 96,
          child: GestureDetector(
            onTap: () {
              setState(() => _selected = i);
              widget.onPartTap(part);
            },
            child: AnimatedOpacity(
              duration: const Duration(milliseconds: 180),
              opacity: _selected == -1 || _selected == i ? 1 : 0.45,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: <Widget>[
                  Text(
                    part.surface,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: part.surface.length > 8 ? 12 : 15,
                      fontWeight: FontWeight.w700,
                      color: color,
                      letterSpacing: 0.2,
                    ),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    _shortGloss(part.gloss),
                    textAlign: TextAlign.center,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontSize: 10,
                      color: LabColors.dim,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }
    return labels;
  }

  String _shortGloss(String gloss) {
    final String g = gloss.replaceAll(RegExp(r'\s+'), ' ');
    if (g.length <= 9) {
      return g;
    }
    return '${g.substring(0, 8)}…';
  }

  Widget _buildCenter(double size) {
    final WordEntry word = widget.word;
    return Center(
      child: SizedBox(
        width: size * 0.56,
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 320),
          transitionBuilder: (Widget child, Animation<double> animation) {
            return FadeTransition(
              opacity: animation,
              child: ScaleTransition(
                scale: Tween<double>(begin: 0.92, end: 1).animate(animation),
                child: child,
              ),
            );
          },
          child: Column(
            key: ValueKey<String>(word.wordId),
            mainAxisSize: MainAxisSize.min,
            children: <Widget>[
              Text.rich(
                TextSpan(children: _wordSpans(word)),
                textAlign: TextAlign.center,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              const SizedBox(height: 8),
              Text(
                '${word.pos.isEmpty ? '' : '${word.pos}  ·  '}'
                '${word.gradeBand.isEmpty ? '' : '${word.gradeBand}  ·  '}'
                '${_pad(widget.index + 1)} / ${_pad(widget.total)}',
                textAlign: TextAlign.center,
                style: LabText.caption.copyWith(fontSize: 10.5),
              ),
            ],
          ),
        ),
      ),
    );
  }

  List<InlineSpan> _wordSpans(WordEntry word) {
    final List<WordPart> parts = word.parts;
    final String joined = parts
        .map((WordPart p) => p.surface.replaceAll('-', ''))
        .join()
        .toLowerCase();
    final double fontSize = word.lemma.length > 11 ? 21 : 27;
    if (parts.isEmpty ||
        parts.first.isWholePart ||
        joined != word.lemma.toLowerCase()) {
      return <InlineSpan>[
        TextSpan(
          text: word.lemma,
          style: LabText.wordLarge.copyWith(fontSize: fontSize),
        ),
      ];
    }
    return <InlineSpan>[
      for (final WordPart p in parts)
        TextSpan(
          text: p.surface.replaceAll('-', ''),
          style: LabText.wordLarge.copyWith(
            fontSize: fontSize,
            color: LabColors.forRole(p.role),
          ),
        ),
    ];
  }

  String _pad(int value) => value.toString().padLeft(2, '0');
}

class _DialPainter extends CustomPainter {
  const _DialPainter({
    required this.parts,
    required this.total,
    required this.index,
    required this.masteryList,
    required this.rotation,
    required this.selected,
  });

  final List<WordPart> parts;
  final int total;
  final int index;
  final List<int> masteryList;
  final double rotation;
  final int selected;

  @override
  void paint(Canvas canvas, Size size) {
    final Offset c = Offset(size.width / 2, size.height / 2);
    final double r = math.min(size.width, size.height) / 2;
    final double outer = r - 5;
    final double inner = r * 0.79;

    // 外圈：100 个刻度，已学为青色、未学为暗蓝、当前词为亮蓝长刻度
    final Paint tickPaint = Paint()..strokeCap = StrokeCap.round;
    for (int i = 0; i < total; i++) {
      final double a = -math.pi / 2 + rotation + i * 2 * math.pi / total;
      final bool isCurrent = i == index;
      final int mastery =
          i < masteryList.length ? masteryList[i] : Mastery.none;
      final Color color = isCurrent
          ? LabColors.accent
          : mastery == Mastery.known
              ? LabColors.known.withValues(alpha: 0.72)
              : mastery > Mastery.none
                  ? LabColors.fuzzy.withValues(alpha: 0.6)
                  : LabColors.dim.withValues(alpha: 0.3);
      tickPaint
        ..color = color
        ..strokeWidth = isCurrent ? 3.2 : 1.6;
      final double from = isCurrent ? outer - 18 : outer - 9;
      canvas.drawLine(
        c + Offset(math.cos(a) * from, math.sin(a) * from),
        c + Offset(math.cos(a) * outer, math.sin(a) * outer),
        tickPaint,
      );
    }

    // 当前词位置的高亮弧
    final double currentAngle = -math.pi / 2 + rotation;
    canvas.drawArc(
      Rect.fromCircle(center: c, radius: outer),
      currentAngle - 0.12,
      0.24,
      false,
      Paint()
        ..color = LabColors.accent.withValues(alpha: 0.85)
        ..strokeWidth = 2.4
        ..strokeCap = StrokeCap.round
        ..style = PaintingStyle.stroke,
    );

    // 内圈扇区：一段词元一个扇区
    final int n = parts.length.clamp(1, 6).toInt();
    final double sweep = 2 * math.pi / n;
    for (int i = 0; i < n && i < parts.length; i++) {
      final double start = -math.pi / 2 + i * sweep;
      final Color color = LabColors.forRole(parts[i].role);
      final bool active = selected == i || selected == -1;
      canvas.drawArc(
        Rect.fromCircle(center: c, radius: inner),
        start + 0.012,
        sweep - 0.024,
        true,
        Paint()..color = color.withValues(alpha: active ? 0.14 : 0.05),
      );
      canvas.drawArc(
        Rect.fromCircle(center: c, radius: inner),
        start + 0.012,
        sweep - 0.024,
        false,
        Paint()
          ..color = color.withValues(alpha: active ? 0.5 : 0.16)
          ..strokeWidth = 1.2
          ..style = PaintingStyle.stroke,
      );
      final double lineAngle = start;
      canvas.drawLine(
        c,
        c + Offset(
              math.cos(lineAngle) * inner,
              math.sin(lineAngle) * inner,
            ),
        Paint()
          ..color = LabColors.line
          ..strokeWidth = 1,
      );
    }

    // 中心圆盘：深蓝径向渐变 + 一圈细描边
    final double coreRadius = r * 0.57;
    canvas.drawCircle(
      c,
      coreRadius,
      Paint()
        ..shader = const RadialGradient(
          colors: <Color>[
            TwilightAmberColors.surfaceElevated,
            TwilightAmberColors.canvasDeep,
          ],
        ).createShader(
          Rect.fromCircle(center: c, radius: coreRadius),
        ),
    );
    canvas.drawCircle(
      c,
      coreRadius,
      Paint()
        ..color = LabColors.line
        ..strokeWidth = 1
        ..style = PaintingStyle.stroke,
    );
    canvas.drawCircle(
      c,
      inner,
      Paint()
        ..color = LabColors.line
        ..strokeWidth = 1
        ..style = PaintingStyle.stroke,
    );
  }

  @override
  bool shouldRepaint(covariant _DialPainter oldDelegate) {
    return oldDelegate.rotation != rotation ||
        oldDelegate.index != index ||
        oldDelegate.selected != selected ||
        oldDelegate.parts.length != parts.length ||
        oldDelegate.total != total ||
        oldDelegate.masteryList != masteryList;
  }
}
