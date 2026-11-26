import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_buttons.dart';
import '../design_system/components/aura_progress_bar.dart';
import '../design_system/components/aura_quiz_option.dart';
import '../design_system/components/aura_streak_badge.dart';
import '../design_system/components/aura_word_card.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';

class _QuizQuestion {
  const _QuizQuestion({
    required this.word,
    required this.prompt,
    required this.options,
    required this.answer,
  });

  final WordEntry word;
  final String prompt;
  final List<String> options;
  final int answer;
}

/// 选词填空：给释义选单词，四选一，答错自动记为「不认识」。
class QuizScreen extends StatefulWidget {
  const QuizScreen({super.key});

  @override
  State<QuizScreen> createState() => _QuizScreenState();
}

class _QuizScreenState extends State<QuizScreen> {
  static const int _batchSize = 10;

  List<_QuizQuestion>? _questions;
  int _index = 0;
  int? _selected;
  int _correct = 0;
  bool _finished = false;

  List<_QuizQuestion> _generate(StudyController c) {
    final List<WordEntry> picks = c.randomWords(_batchSize);
    final List<String> pool =
        c.words.map((WordEntry w) => w.lemma).toSet().toList();
    final List<_QuizQuestion> out = <_QuizQuestion>[];
    for (final WordEntry word in picks) {
      final String prompt = word.meaningZh.isNotEmpty
          ? word.meaningZh
          : (word.synthesis.isNotEmpty ? word.synthesis : word.splitLabel);
      if (prompt.isEmpty) {
        continue;
      }
      final List<String> distractors = pool
          .where((String lemma) => lemma != word.lemma)
          .toList()
        ..shuffle();
      final List<String> options = <String>[
        word.lemma,
        ...distractors.take(3),
      ]..shuffle();
      out.add(_QuizQuestion(
        word: word,
        prompt: prompt,
        options: options,
        answer: options.indexOf(word.lemma),
      ));
    }
    return out;
  }

  void _restart(StudyController c) {
    setState(() {
      _questions = _generate(c);
      _index = 0;
      _selected = null;
      _correct = 0;
      _finished = false;
    });
  }

  void _choose(StudyController c, int optionIndex) {
    if (_selected != null) {
      return;
    }
    final _QuizQuestion question = _questions![_index];
    final bool right = optionIndex == question.answer;
    setState(() {
      _selected = optionIndex;
      if (right) {
        _correct++;
      }
    });
    if (!right) {
      c.setMasteryOf(question.word.wordId, Mastery.unknown);
    }
  }

  void _next() {
    final int total = _questions!.length;
    setState(() {
      if (_index + 1 >= total) {
        _finished = true;
      } else {
        _index++;
        _selected = null;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    if (c.loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (c.total < 4) {
      return const Center(
        child: Text('词库不足，无法生成练习', style: TwilightAmberText.body),
      );
    }
    _questions ??= _generate(c);
    final List<_QuizQuestion> questions = _questions!;

    if (_finished) {
      return _ResultView(
        correct: _correct,
        total: questions.length,
        onRestart: () => _restart(c),
      );
    }

    final _QuizQuestion question = questions[_index];
    final int? selected = _selected;
    final bool answered = selected != null;

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 18, 18, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          Row(
            children: <Widget>[
              const Expanded(
                child: Text('选词填空', style: TwilightAmberText.title),
              ),
              AuraStreakBadge(label: '$_correct 连对'),
            ],
          ),
          const SizedBox(height: 16),
          AuraProgressBar(
            value: (_index + (answered ? 1 : 0)) / questions.length,
            label: '第 ${_index + 1} / ${questions.length} 题',
          ),
          const SizedBox(height: 20),
          AuraWordCard(
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: <Widget>[
                Text('根据释义选单词', style: TwilightAmberText.eyebrow),
                const SizedBox(height: 10),
                Text(
                  question.prompt,
                  style: TwilightAmberText.definition.copyWith(
                    fontSize: 19,
                    fontWeight: FontWeight.w600,
                    color: TwilightAmberColors.textPrimary,
                    height: 1.5,
                  ),
                ),
                if (question.word.splitLabel.isNotEmpty) ...<Widget>[
                  const SizedBox(height: 10),
                  Text(
                    question.word.splitLabel,
                    style: TwilightAmberText.caption.copyWith(
                      color: TwilightAmberColors.amberPrimary,
                    ),
                  ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 20),
          for (int i = 0; i < question.options.length; i++) ...<Widget>[
            AuraQuizOption(
              optionKey: String.fromCharCode(65 + i),
              label: question.options[i],
              state: !answered
                  ? AuraOptionState.idle
                  : i == question.answer
                      ? AuraOptionState.correct
                      : i == selected
                          ? AuraOptionState.wrong
                          : AuraOptionState.idle,
              onTap: () => _choose(c, i),
            ),
            const SizedBox(height: 10),
          ],
          const SizedBox(height: 8),
          AuraPrimaryButton(
            label: _index + 1 >= questions.length ? '查看结果' : '下一题',
            trailingIcon: Icons.arrow_forward_rounded,
            onPressed: answered ? _next : null,
          ),
        ],
      ),
    );
  }
}

class _ResultView extends StatelessWidget {
  const _ResultView({
    required this.correct,
    required this.total,
    required this.onRestart,
  });

  final int correct;
  final int total;
  final VoidCallback onRestart;

  @override
  Widget build(BuildContext context) {
    final double ratio = total == 0 ? 0 : correct / total;
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(18, 24, 18, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: <Widget>[
          const SizedBox(height: 24),
          const Center(child: AuraMascot(size: 76)),
          const SizedBox(height: 16),
          Text(
            '本组完成',
            textAlign: TextAlign.center,
            style: TwilightAmberText.title,
          ),
          const SizedBox(height: 8),
          Text(
            '$correct / $total',
            textAlign: TextAlign.center,
            style: TwilightAmberText.headword.copyWith(fontSize: 48),
          ),
          const SizedBox(height: 6),
          Text(
            ratio >= 0.8
                ? '状态很好，继续保持'
                : (ratio >= 0.5 ? '基础不错，再练一组更稳' : '错的词已记为不认识，稍后复习'),
            textAlign: TextAlign.center,
            style: TwilightAmberText.caption,
          ),
          const SizedBox(height: 24),
          AuraProgressBar(value: ratio),
          const SizedBox(height: 28),
          AuraPrimaryButton(
            label: '再练一组',
            trailingIcon: Icons.refresh_rounded,
            onPressed: onRestart,
          ),
        ],
      ),
    );
  }
}
