import 'package:flutter/material.dart';

import '../data/models.dart';
import '../theme.dart';

/// 复刻网页版 Runner 时间轴的合词动画：
/// 词元飞入 → 合并回弹 → 显示词根原义 → 收束为组合义 → 逐条推生引申义 → 讲解。
/// 用一个 AnimationController 按 Interval 驱动，和网页 CONFIG.TIMELINE 同构。
class WordStory extends StatefulWidget {
  const WordStory({
    super.key,
    required this.word,
    required this.autoPlay,
    this.onReplay,
  });

  final WordEntry word;
  final bool autoPlay;
  final VoidCallback? onReplay;

  @override
  State<WordStory> createState() => _WordStoryState();
}

class _WordStoryState extends State<WordStory>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 3400),
  );

  bool _showAudit = false;

  @override
  void initState() {
    super.initState();
    _controller.addListener(() => setState(() {}));
    _start();
  }

  @override
  void didUpdateWidget(covariant WordStory oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.word.wordId != widget.word.wordId ||
        oldWidget.autoPlay != widget.autoPlay) {
      _showAudit = false;
      _start();
    }
  }

  void _start() {
    if (widget.autoPlay) {
      _controller.forward(from: 0);
    } else {
      _controller.value = 1;
    }
  }

  void replay() {
    _controller.forward(from: 0);
    widget.onReplay?.call();
  }

  /// 线性进度（0..1），带一点缓出
  double _phase(double begin, double end) {
    final double v = _controller.value;
    if (v <= begin) {
      return 0;
    }
    if (v >= end) {
      return 1;
    }
    return Curves.easeOutCubic.transform((v - begin) / (end - begin));
  }

  double _mergePulse() {
    final double v = _controller.value;
    if (v < 0.28 || v > 0.5) {
      return 1;
    }
    final double t = (v - 0.28) / 0.22;
    return 1 + 0.06 * (1 - (2 * t - 1).abs());
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final WordEntry word = widget.word;
    final List<WordPart> parts = word.parts;
    final double enter = _phase(0.02, 0.30);
    final double glossFade = _phase(0.40, 0.56);
    final double surfaceFade = _phase(0.55, 0.72);
    final double deriveFade = _phase(0.70, 0.88);
    final double storyFade = _phase(0.84, 1.0);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        // ---- 词元分段：飞入 + 合并回弹 ----
        Transform.scale(
          scale: _mergePulse(),
          child: Opacity(
            opacity: enter,
            child: Wrap(
              alignment: WrapAlignment.center,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: <Widget>[
                for (int i = 0; i < parts.length; i++) ...<Widget>[
                  if (i > 0)
                    const Text(
                      '+',
                      style: TextStyle(fontSize: 17, color: LabColors.dim),
                    ),
                  Transform.translate(
                    offset: Offset((1 - enter) * (i.isEven ? -36 : 36), 0),
                    child: _PartChip(part: parts[i]),
                  ),
                ],
              ],
            ),
          ),
        ),
        const SizedBox(height: 10),

        // ---- 词元原义 ----
        Opacity(
          opacity: glossFade,
          child: Text(
            parts
                .map((WordPart p) => '${p.surface} ${p.gloss}')
                .join('   '),
            textAlign: TextAlign.center,
            style: LabText.caption.copyWith(fontSize: 11.5),
          ),
        ),
        const SizedBox(height: 24),

        // ---- 两个词根合在一起 ↓ ----
        Opacity(
          opacity: surfaceFade,
          child: Column(
            children: <Widget>[
              Text(
                word.isWhole
                    ? '整词记忆 · 不可再拆 ↓'
                    : '两个词根合在一起 ↓',
                style: LabText.caption.copyWith(letterSpacing: 1.2),
              ),
              const SizedBox(height: 12),
              Container(
                width: 76,
                height: 1.5,
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: <Color>[
                      Colors.transparent,
                      LabColors.accent.withOpacity(0.6),
                      Colors.transparent,
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 18),
                child: Text(
                  word.synthesis,
                  textAlign: TextAlign.center,
                  style: LabText.body.copyWith(
                    fontSize: 22,
                    fontWeight: FontWeight.w600,
                    color: LabColors.root,
                    height: 1.45,
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 22),

        // ---- 由此逐步推生 ----
        Opacity(
          opacity: deriveFade,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: <Widget>[
              Text(
                '由此逐步推生',
                textAlign: TextAlign.center,
                style: LabText.caption.copyWith(letterSpacing: 1.5),
              ),
              const SizedBox(height: 12),
              if (word.extensions.isEmpty)
                Text(
                  word.meaningZh,
                  textAlign: TextAlign.center,
                  style: LabText.body.copyWith(color: LabColors.accent),
                )
              else
                ...<Widget>[
                  for (int i = 0; i < word.extensions.length; i++)
                    Opacity(
                      opacity: _phase(
                        0.72 + i * 0.035,
                        0.84 + i * 0.035,
                      ),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 22,
                          vertical: 5,
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: <Widget>[
                            const Text(
                              '→',
                              style: TextStyle(
                                color: LabColors.accent,
                                fontSize: 15,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Flexible(
                              child: Text(
                                word.extensions[i],
                                style: LabText.body.copyWith(
                                  fontSize: 16,
                                  color: i == 0
                                      ? LabColors.root
                                      : LabColors.ink,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
            ],
          ),
        ),
        const SizedBox(height: 26),

        // ---- 讲解卡 ----
        Opacity(
          opacity: storyFade,
          child: _StoryCard(
            word: word,
            showAudit: _showAudit,
            onToggleAudit: () => setState(() => _showAudit = !_showAudit),
            onReplay: replay,
          ),
        ),
        const SizedBox(height: 24),
      ],
    );
  }
}

class _PartChip extends StatelessWidget {
  const _PartChip({required this.part});

  final WordPart part;

  @override
  Widget build(BuildContext context) {
    final Color color = LabColors.forRole(part.role);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
      decoration: BoxDecoration(
        color: color.withOpacity(0.12),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: color.withOpacity(0.36)),
      ),
      child: Text(
        part.surface,
        style: TextStyle(
          fontSize: 17,
          fontWeight: FontWeight.w700,
          color: color,
          letterSpacing: 0.3,
        ),
      ),
    );
  }
}

class _StoryCard extends StatelessWidget {
  const _StoryCard({
    required this.word,
    required this.showAudit,
    required this.onToggleAudit,
    required this.onReplay,
  });

  final WordEntry word;
  final bool showAudit;
  final VoidCallback onToggleAudit;
  final VoidCallback onReplay;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: LabColors.panel.withOpacity(0.72),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: LabColors.line),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Icon(
                Icons.auto_stories_outlined,
                size: 16,
                color: LabColors.accent,
              ),
              const SizedBox(width: 8),
              const Text(
                '词元讲解',
                style: TextStyle(
                  fontSize: 12,
                  letterSpacing: 1.4,
                  color: LabColors.dim,
                ),
              ),
              const Spacer(),
              GestureDetector(
                onTap: onReplay,
                child: const Text(
                  '重播动画',
                  style: TextStyle(fontSize: 11, color: LabColors.accent),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Text(word.narrative, style: LabText.body),
          if (word.meaningZh.isNotEmpty) ...<Widget>[
            const SizedBox(height: 12),
            Text(
              '词典释义：${word.meaningZh}',
              style: LabText.caption,
            ),
          ],
          const SizedBox(height: 12),
          GestureDetector(
            onTap: onToggleAudit,
            child: Row(
              children: <Widget>[
                Icon(
                  showAudit
                      ? Icons.keyboard_arrow_up
                      : Icons.keyboard_arrow_down,
                  size: 15,
                  color: LabColors.dim,
                ),
                const SizedBox(width: 4),
                Text(
                  showAudit ? '收起词源审计' : '为什么这么拆？查看词源审计',
                  style: LabText.caption.copyWith(color: LabColors.accent),
                ),
              ],
            ),
          ),
          if (showAudit) ...<Widget>[
            const SizedBox(height: 12),
            Text(
              '人工审核切分：${word.auditSeg}\n'
              '结论：${_verdictLabel(word.verdict)}\n'
              '依据：${word.reason}',
              style: LabText.caption.copyWith(height: 1.7),
            ),
          ],
        ],
      ),
    );
  }

  String _verdictLabel(String verdict) {
    switch (verdict) {
      case 'pass':
        return '切分成立（pass）';
      case 'fix':
        return '已修正（fix）';
      case 'whole':
        return '不可再拆，整词记忆（whole）';
      default:
        return verdict;
    }
  }
}
