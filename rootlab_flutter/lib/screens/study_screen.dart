import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/speech_service.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_buttons.dart';
import '../design_system/components/aura_progress_bar.dart';
import '../design_system/twilight_amber_colors.dart';
import '../theme.dart';
import '../widgets/wheel_dial.dart';
import '../widgets/word_story.dart';

/// 主页面：转盘背词。视觉复刻 词根实验室/index.html，
/// 交互在其「下一个 →」循环切词基础上加了可拖动的转盘与掌握度记录。
class StudyScreen extends StatefulWidget {
  const StudyScreen({
    super.key,
    required this.onOpenLibrary,
    required this.onOpenSettings,
  });

  final VoidCallback onOpenLibrary;
  final VoidCallback onOpenSettings;

  @override
  State<StudyScreen> createState() => _StudyScreenState();
}

class _StudyScreenState extends State<StudyScreen> {
  final SpeechService _speech = SpeechService();
  String? _lastWordId;

  @override
  void dispose() {
    _speech.stop();
    super.dispose();
  }

  void _reactToWordChange(StudyController c) {
    final WordEntry? word = c.current;
    if (word == null || _lastWordId == word.wordId) {
      return;
    }
    _lastWordId = word.wordId;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) {
        return;
      }
      if (c.voiceEnabled) {
        _speech.speak(word.speechText);
      }
    });
  }

  Future<void> _showPartSheet(BuildContext context, WordPart part) async {
    final StudyController c = StudyScope.of(context);
    final MorphemeInfo? info = await c.morphemeInfo(part.form);
    final List<WordEntry> related = await c.relatedWords(part.form);
    if (!context.mounted) {
      return;
    }
    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: TwilightAmberColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (BuildContext sheetContext) {
        return DraggableScrollableSheet(
          expand: false,
          initialChildSize: 0.52,
          minChildSize: 0.3,
          maxChildSize: 0.86,
          builder: (BuildContext ctx, ScrollController scroll) {
            return ListView(
              controller: scroll,
              padding: const EdgeInsets.fromLTRB(20, 20, 20, 32),
              children: <Widget>[
                Center(
                  child: Container(
                    width: 38,
                    height: 4,
                    decoration: BoxDecoration(
                      color: TwilightAmberColors.textMuted.withValues(alpha: 0.5),
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                Text(
                  info?.display ?? part.surface,
                  style: LabText.wordMedium.copyWith(
                    color: LabColors.forRole(part.role),
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  '${_roleLabel(part.role)} · ${info?.gloss ?? part.gloss}',
                  style: LabText.body,
                ),
                const SizedBox(height: 6),
                Text(
                  part.role == 'whole'
                      ? '这个词按词典词源不可再拆，按整词记忆更准确。'
                      : '本词库里共有 ${related.length} 个词用到这个词元。',
                  style: LabText.caption,
                ),
                const SizedBox(height: 18),
                const Text(
                  '同词元关联词',
                  style: TextStyle(
                    fontSize: 12,
                    letterSpacing: 1.6,
                    color: LabColors.dim,
                  ),
                ),
                const SizedBox(height: 8),
                if (related.isEmpty)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Text(
                      '暂无其它收录词',
                      style: LabText.caption,
                    ),
                  )
                else
                  ...related.map(
                    (WordEntry w) => ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: Text(
                        w.lemma,
                        style: LabText.body.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      subtitle: Text(
                        '${w.splitLabel}  →  ${w.synthesis}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: LabText.caption,
                      ),
                      trailing: const Icon(
                        Icons.chevron_right,
                        size: 18,
                        color: LabColors.dim,
                      ),
                      onTap: () {
                        Navigator.of(sheetContext).pop();
                        c.jumpToWordId(w.wordId);
                      },
                    ),
                  ),
              ],
            );
          },
        );
      },
    );
  }

  String _roleLabel(String role) {
    switch (role) {
      case 'prefix':
        return '前缀';
      case 'suffix':
        return '后缀';
      case 'whole':
        return '整词';
      default:
        return '词根 / 词基';
    }
  }

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    if (c.loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (c.error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Text(
            c.error!,
            textAlign: TextAlign.center,
            style: LabText.body,
          ),
        ),
      );
    }
    final WordEntry? word = c.current;
    if (word == null) {
      return const Center(
        child: Text('词库为空', style: LabText.body),
      );
    }
    _reactToWordChange(c);

    final List<int> masteryList = c.words
        .map((WordEntry w) => c.masteryOf(w.wordId))
        .toList();
    final int mastery = c.masteryOf(word.wordId);

    return Column(
      children: <Widget>[
        _TopBar(
          controller: c,
          onOpenLibrary: widget.onOpenLibrary,
          onOpenSettings: widget.onOpenSettings,
        ),
        Expanded(
          child: SingleChildScrollView(
            physics: const BouncingScrollPhysics(),
            padding: const EdgeInsets.fromLTRB(16, 6, 16, 12),
            child: Column(
              children: <Widget>[
                const SizedBox(height: 8),
                WheelDial(
                  word: word,
                  index: c.index,
                  total: c.total,
                  masteryList: masteryList,
                  onStep: (int direction) {
                    if (direction > 0) {
                      c.next();
                    } else {
                      c.previous();
                    }
                  },
                  onPartTap: (WordPart part) =>
                      _showPartSheet(context, part),
                ),
                const SizedBox(height: 12),
                Text(
                  '← 左右拖动转盘换词 · 点击扇区看同族词 →',
                  textAlign: TextAlign.center,
                  style: LabText.caption.copyWith(fontSize: 10.5),
                ),
                const SizedBox(height: 26),
                WordStory(word: word, autoPlay: c.autoPlayAnimation),
              ],
            ),
          ),
        ),
        _BottomBar(
          controller: c,
          word: word,
          mastery: mastery,
          speech: _speech,
        ),
      ],
    );
  }
}

class _TopBar extends StatelessWidget {
  const _TopBar({
    required this.controller,
    required this.onOpenLibrary,
    required this.onOpenSettings,
  });

  final StudyController controller;
  final VoidCallback onOpenLibrary;
  final VoidCallback onOpenSettings;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(8, 8, 8, 0),
      child: Row(
        children: <Widget>[
          IconButton(
            onPressed: onOpenLibrary,
            icon: const Icon(Icons.list_alt_rounded, size: 20),
            color: LabColors.dim,
            tooltip: '词表',
          ),
          const Expanded(
            child: Text(
              '词根实验室 · 100 词精修',
              textAlign: TextAlign.center,
              style: LabText.label,
            ),
          ),
          IconButton(
            onPressed: onOpenSettings,
            icon: const Icon(Icons.tune_rounded, size: 20),
            color: LabColors.dim,
            tooltip: '设置',
          ),
        ],
      ),
    );
  }
}

class _BottomBar extends StatelessWidget {
  const _BottomBar({
    required this.controller,
    required this.word,
    required this.mastery,
    required this.speech,
  });

  final StudyController controller;
  final WordEntry word;
  final int mastery;
  final SpeechService speech;

  @override
  Widget build(BuildContext context) {
    final double learnedRatio = controller.total == 0
        ? 0
        : controller.stats.learned / controller.total;
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 12),
      decoration: const BoxDecoration(
        color: TwilightAmberColors.surface,
        border: Border(top: BorderSide(color: TwilightAmberColors.borderSubtle)),
      ),
      child: SafeArea(
        top: false,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: <Widget>[
            AuraProgressBar(value: learnedRatio),
            const SizedBox(height: 12),
            Row(
              children: <Widget>[
                Expanded(
                  child: _MasteryButton(
                    label: '不认识',
                    color: LabColors.unknown,
                    selected: mastery == Mastery.unknown,
                    onTap: () => controller.setMastery(Mastery.unknown),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _MasteryButton(
                    label: '模糊',
                    color: LabColors.fuzzy,
                    selected: mastery == Mastery.fuzzy,
                    onTap: () => controller.setMastery(Mastery.fuzzy),
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: _MasteryButton(
                    label: '认识',
                    color: LabColors.known,
                    selected: mastery == Mastery.known,
                    onTap: () => controller.setMastery(Mastery.known),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              children: <Widget>[
                AuraAudioButton(
                  size: 40,
                  playing: controller.voiceEnabled,
                  icon: controller.voiceEnabled
                      ? Icons.volume_up_rounded
                      : Icons.volume_off_rounded,
                  onPressed: () async {
                    final bool next = !controller.voiceEnabled;
                    await controller.setVoice(next);
                    if (next) {
                      await speech.speak(word.speechText);
                    } else {
                      await speech.stop();
                    }
                  },
                ),
                const SizedBox(width: 8),
                AuraAudioButton(
                  size: 40,
                  playing: controller.isStarred(word.wordId),
                  icon: controller.isStarred(word.wordId)
                      ? Icons.star_rounded
                      : Icons.star_border_rounded,
                  onPressed: () => controller.toggleStar(word.wordId),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: AuraPrimaryButton(
                    label: '下一个',
                    height: 44,
                    trailingIcon: Icons.arrow_forward_rounded,
                    onPressed: controller.next,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _MasteryButton extends StatelessWidget {
  const _MasteryButton({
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
        height: 40,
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
