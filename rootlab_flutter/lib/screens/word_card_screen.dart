import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/speech_service.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_buttons.dart';
import '../design_system/components/aura_tag_pill.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';

/// 单词卡片：正面看词，点击翻面看释义，可左右切换并标记掌握度。
class WordCardScreen extends StatefulWidget {
  const WordCardScreen({super.key, this.initialIndex = 0});

  final int initialIndex;

  @override
  State<WordCardScreen> createState() => _WordCardScreenState();
}

class _WordCardScreenState extends State<WordCardScreen> {
  final SpeechService _speech = SpeechService();
  late int _index = widget.initialIndex;
  bool _flipped = false;

  @override
  void dispose() {
    _speech.stop();
    super.dispose();
  }

  void _move(int delta, int total) {
    if (total == 0) {
      return;
    }
    setState(() {
      _index = (_index + delta + total) % total;
      _flipped = false;
    });
  }

  Future<void> _mark(StudyController c, WordEntry word, int mastery) async {
    await c.setMasteryOf(word.wordId, mastery);
    if (!mounted) {
      return;
    }
    _move(1, c.total);
  }

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    if (c.loading) {
      return const Scaffold(
        backgroundColor: TwilightAmberColors.canvas,
        body: Center(child: CircularProgressIndicator()),
      );
    }
    if (c.total == 0) {
      return const Scaffold(
        backgroundColor: TwilightAmberColors.canvas,
        body: Center(
          child: Text('词库为空', style: TwilightAmberText.body),
        ),
      );
    }
    final int safeIndex = _index.clamp(0, c.total - 1).toInt();
    final WordEntry word = c.words[safeIndex];
    final int mastery = c.masteryOf(word.wordId);

    return Scaffold(
      backgroundColor: TwilightAmberColors.canvas,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (BuildContext context, BoxConstraints constraints) {
            final double width = math.min(constraints.maxWidth, 640);
            return Center(
              child: SizedBox(
                width: width,
                height: constraints.maxHeight,
                child: Column(
                  children: <Widget>[
                    _Header(
                      index: safeIndex,
                      total: c.total,
                      onBack: () => Navigator.of(context).maybePop(),
                    ),
                    Expanded(
                      child: SingleChildScrollView(
                        padding: const EdgeInsets.fromLTRB(18, 6, 18, 18),
                        child: Column(
                          children: <Widget>[
                            GestureDetector(
                              onTap: () => setState(() => _flipped = !_flipped),
                              child: AnimatedSwitcher(
                                duration: const Duration(milliseconds: 240),
                                transitionBuilder: (
                                  Widget child,
                                  Animation<double> animation,
                                ) {
                                  return FadeTransition(
                                    opacity: animation,
                                    child: ScaleTransition(
                                      scale: Tween<double>(begin: 0.96, end: 1)
                                          .animate(animation),
                                      child: child,
                                    ),
                                  );
                                },
                                child: _flipped
                                    ? _BackCard(
                                        key: ValueKey<String>('back-${word.wordId}'),
                                        word: word,
                                        onSpeak: () =>
                                            _speech.speak(word.speechText),
                                      )
                                    : _FrontCard(
                                        key: ValueKey<String>('front-${word.wordId}'),
                                        word: word,
                                        onSpeak: () => _speech.speak(word.lemma),
                                      ),
                              ),
                            ),
                            const SizedBox(height: 16),
                            Row(
                              children: <Widget>[
                                Expanded(
                                  child: AuraGhostButton(
                                    label: '上一张',
                                    leadingIcon: Icons.chevron_left_rounded,
                                    onPressed: () => _move(-1, c.total),
                                  ),
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: AuraGhostButton(
                                    label: '下一张',
                                    leadingIcon: Icons.chevron_right_rounded,
                                    onPressed: () => _move(1, c.total),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            Row(
                              children: <Widget>[
                                Expanded(
                                  child: _MasteryChip(
                                    label: '不认识',
                                    color: TwilightAmberColors.error,
                                    selected: mastery == Mastery.unknown,
                                    onTap: () => _mark(c, word, Mastery.unknown),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: _MasteryChip(
                                    label: '模糊',
                                    color: TwilightAmberColors.warning,
                                    selected: mastery == Mastery.fuzzy,
                                    onTap: () => _mark(c, word, Mastery.fuzzy),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: _MasteryChip(
                                    label: '认识',
                                    color: TwilightAmberColors.success,
                                    selected: mastery == Mastery.known,
                                    onTap: () => _mark(c, word, Mastery.known),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({
    required this.index,
    required this.total,
    required this.onBack,
  });

  final int index;
  final int total;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(6, 8, 16, 8),
      child: Row(
        children: <Widget>[
          IconButton(
            onPressed: onBack,
            icon: const Icon(Icons.arrow_back_rounded, size: 20),
            color: TwilightAmberColors.textSecondary,
            tooltip: '返回',
          ),
          const Expanded(
            child: Text('单词卡片', style: TwilightAmberText.title),
          ),
          Text(
            '${index + 1}'.padLeft(2, '0') + ' / $total',
            style: TwilightAmberText.caption.copyWith(
              color: TwilightAmberColors.amberPrimary,
              fontWeight: FontWeight.w600,
            ),
          ),
        ],
      ),
    );
  }
}

class _FrontCard extends StatelessWidget {
  const _FrontCard({
    super.key,
    required this.word,
    required this.onSpeak,
  });

  final WordEntry word;
  final VoidCallback onSpeak;

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(minHeight: 380),
      padding: const EdgeInsets.all(24),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: TwilightAmberColors.borderSubtle),
      ),
      child: Column(
        children: <Widget>[
          Align(
            alignment: Alignment.centerRight,
            child: AuraAudioButton(onPressed: onSpeak),
          ),
          const Spacer(),
          Text(
            word.lemma,
            textAlign: TextAlign.center,
            style: TwilightAmberText.headword,
          ),
          const SizedBox(height: 10),
          Text(
            '${word.ipa.isEmpty ? '' : word.ipa}'
            '${word.pos.isEmpty ? '' : '  ·  ${word.pos}'}',
            textAlign: TextAlign.center,
            style: TwilightAmberText.caption.copyWith(fontSize: 15),
          ),
          const SizedBox(height: 22),
          Container(
            height: 96,
            decoration: BoxDecoration(
              color: TwilightAmberColors.surfaceSunken,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(color: TwilightAmberColors.borderSubtle),
            ),
            child: Center(
              child: Text(
                word.splitLabel,
                textAlign: TextAlign.center,
                style: TwilightAmberText.caption.copyWith(
                  fontSize: 14,
                  color: TwilightAmberColors.textSecondary,
                  letterSpacing: 0.4,
                ),
              ),
            ),
          ),
          const Spacer(),
          Text(
            '点击卡片查看释义',
            style: TwilightAmberText.caption.copyWith(
              color: TwilightAmberColors.textMuted,
            ),
          ),
        ],
      ),
    );
  }
}

class _BackCard extends StatelessWidget {
  const _BackCard({
    super.key,
    required this.word,
    required this.onSpeak,
  });

  final WordEntry word;
  final VoidCallback onSpeak;

  List<TextSpan> _exampleSpans() {
    final String sentence = word.example.trim();
    if (sentence.isEmpty) {
      return const <TextSpan>[];
    }
    final String lower = sentence.toLowerCase();
    final String target = word.lemma.toLowerCase();
    final List<TextSpan> spans = <TextSpan>[];
    int start = 0;
    while (true) {
      final int hit = lower.indexOf(target, start);
      if (hit < 0) {
        spans.add(TextSpan(text: sentence.substring(start)));
        break;
      }
      if (hit > start) {
        spans.add(TextSpan(text: sentence.substring(start, hit)));
      }
      spans.add(TextSpan(
        text: sentence.substring(hit, hit + target.length),
        style: const TextStyle(
          color: TwilightAmberColors.amberPrimary,
          fontWeight: FontWeight.w600,
        ),
      ));
      start = hit + target.length;
    }
    return spans;
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(minHeight: 380),
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: TwilightAmberColors.surface,
        borderRadius: BorderRadius.circular(24),
        border: Border.all(color: TwilightAmberColors.borderAmber),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: <Widget>[
          Row(
            children: <Widget>[
              Expanded(
                child: Text(
                  word.lemma,
                  style: TwilightAmberText.headword.copyWith(fontSize: 24),
                ),
              ),
              AuraAudioButton(onPressed: onSpeak, size: 32),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            '${word.ipa.isEmpty ? '' : word.ipa}'
            '${word.pos.isEmpty ? '' : '  ·  ${word.pos}'}',
            style: TwilightAmberText.caption,
          ),
          const SizedBox(height: 16),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: <Widget>[
              AuraTagPill(
                label: word.pos.isEmpty ? 'word' : word.pos,
                variant: AuraTagVariant.pos,
              ),
              if (word.gradeBand.isNotEmpty)
                AuraTagPill(
                  label: word.gradeBand,
                  variant: AuraTagVariant.topic,
                ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            word.meaningZh.isEmpty ? word.synthesis : word.meaningZh,
            style: TwilightAmberText.definition.copyWith(
              fontSize: 17,
              fontWeight: FontWeight.w600,
              color: TwilightAmberColors.textPrimary,
            ),
          ),
          const SizedBox(height: 14),
          if (word.example.isNotEmpty)
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: TwilightAmberColors.surfaceSunken,
                borderRadius: BorderRadius.circular(14),
              ),
              child: Text.rich(
                TextSpan(
                  style: TwilightAmberText.definition.copyWith(fontSize: 14),
                  children: _exampleSpans(),
                ),
              ),
            ),
          if (word.narrative.isNotEmpty) ...<Widget>[
            const SizedBox(height: 14),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                const Icon(
                  Icons.lightbulb_outline_rounded,
                  size: 16,
                  color: TwilightAmberColors.amberPrimary,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    word.narrative,
                    style: TwilightAmberText.caption.copyWith(height: 1.6),
                  ),
                ),
              ],
            ),
          ],
          const SizedBox(height: 10),
          Align(
            alignment: Alignment.centerRight,
            child: Text(
              '再次点击返回正面',
              style: TwilightAmberText.caption.copyWith(
                color: TwilightAmberColors.textMuted,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _MasteryChip extends StatelessWidget {
  const _MasteryChip({
    required this.label,
    required this.color,
    required this.selected,
    required this.onTap,
  });

  final String label;
  final Color color;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: onTap,
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 160),
        height: 44,
        decoration: BoxDecoration(
          color: selected
              ? color.withValues(alpha: 0.16)
              : TwilightAmberColors.surfaceElevated,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: selected ? color : TwilightAmberColors.borderSubtle,
            width: selected ? 1.5 : 1,
          ),
        ),
        child: Center(
          child: Text(
            label,
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: selected ? color : TwilightAmberColors.textSecondary,
            ),
          ),
        ),
      ),
    );
  }
}
