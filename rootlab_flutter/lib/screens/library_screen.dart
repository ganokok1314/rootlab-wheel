import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../design_system/components/aura_streak_badge.dart';
import '../design_system/components/aura_tag_pill.dart';
import '../design_system/components/aura_word_card.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';
import '../theme.dart';
import '../widgets/settings_sheet.dart';
import 'word_card_screen.dart';

class LibraryScreen extends StatelessWidget {
  const LibraryScreen({super.key, required this.onGoStudy});

  final VoidCallback onGoStudy;

  static const List<(String, String)> _filters = <(String, String)>[
    ('all', '全部'),
    ('unlearned', '未学'),
    ('unknown', '不认识'),
    ('fuzzy', '模糊'),
    ('known', '认识'),
    ('starred', '收藏'),
    ('review', '待复习'),
  ];

  @override
  Widget build(BuildContext context) {
    final StudyController c = StudyScope.of(context);
    final List<WordEntry> words = c.filteredWords();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: <Widget>[
        Padding(
          padding: const EdgeInsets.fromLTRB(18, 14, 10, 6),
          child: Row(
            children: <Widget>[
              const Expanded(
                child: Text('单词列表', style: TwilightAmberText.title),
              ),
              IconButton(
                onPressed: onGoStudy,
                icon: const Icon(Icons.blur_circular_rounded, size: 20),
                color: TwilightAmberColors.textMuted,
                tooltip: '回到转盘',
              ),
              IconButton(
                onPressed: () => showAppSettingsSheet(context, c),
                icon: const Icon(Icons.tune_rounded, size: 20),
                color: TwilightAmberColors.textMuted,
                tooltip: '设置',
              ),
            ],
          ),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: TextField(
            onChanged: c.setLibraryQuery,
            style: LabText.body,
            decoration: const InputDecoration(
              hintText: '搜索单词 / 词元 / 释义',
              prefixIcon: Icon(
                Icons.search_rounded,
                size: 19,
                color: TwilightAmberColors.textMuted,
              ),
              contentPadding: EdgeInsets.symmetric(vertical: 10),
            ),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 34,
          child: ListView.separated(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            scrollDirection: Axis.horizontal,
            itemCount: _filters.length,
            separatorBuilder: (_, __) => const SizedBox(width: 8),
            itemBuilder: (BuildContext context, int i) {
              final (String key, String label) = _filters[i];
              return Center(
                child: AuraTagPill(
                  label: label,
                  variant: AuraTagVariant.topic,
                  selected: c.libraryFilter == key,
                  onTap: () => c.setLibraryFilter(key),
                ),
              );
            },
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 4),
          child: Text(
            '共 ${words.length} 词 · 已学 ${c.stats.learned} / ${c.total}',
            style: LabText.caption,
          ),
        ),
        Expanded(
          child: words.isEmpty
              ? Center(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: <Widget>[
                      const AuraMascot(size: 56),
                      const SizedBox(height: 12),
                      Text('没有符合条件的词', style: LabText.caption),
                    ],
                  ),
                )
              : ListView.builder(
                  padding: const EdgeInsets.fromLTRB(16, 4, 16, 16),
                  itemCount: words.length,
                  itemBuilder: (BuildContext context, int i) {
                    return _WordTile(
                      word: words[i],
                      mastery: c.masteryOf(words[i].wordId),
                      starred: c.isStarred(words[i].wordId),
                      onStar: () => c.toggleStar(words[i].wordId),
                      onTap: () {
                        final int index = c.words.indexOf(words[i]);
                        Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => WordCardScreen(
                              initialIndex: index < 0 ? 0 : index,
                            ),
                          ),
                        );
                      },
                    );
                  },
                ),
        ),
      ],
    );
  }
}

class _WordTile extends StatelessWidget {
  const _WordTile({
    required this.word,
    required this.mastery,
    required this.starred,
    required this.onStar,
    required this.onTap,
  });

  final WordEntry word;
  final int mastery;
  final bool starred;
  final VoidCallback onStar;
  final VoidCallback onTap;

  Color get _statusColor {
    switch (mastery) {
      case Mastery.known:
        return LabColors.known;
      case Mastery.fuzzy:
        return LabColors.fuzzy;
      case Mastery.unknown:
        return LabColors.unknown;
      default:
        return LabColors.dim;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: AuraWordCard(
        onTap: onTap,
        padding: const EdgeInsets.fromLTRB(14, 12, 8, 12),
        child: Row(
          children: <Widget>[
            SizedBox(
              width: 28,
              child: Text(
                word.seq.toString().padLeft(2, '0'),
                style: LabText.caption.copyWith(fontSize: 11),
              ),
            ),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Row(
                    children: <Widget>[
                      Flexible(
                        child: Text(
                          word.lemma,
                          style: LabText.wordMedium.copyWith(fontSize: 18),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        width: 6,
                        height: 6,
                        decoration: BoxDecoration(
                          color: _statusColor.withValues(alpha: 0.9),
                          shape: BoxShape.circle,
                        ),
                      ),
                      const SizedBox(width: 5),
                      Text(
                        Mastery.label(mastery),
                        style: LabText.caption.copyWith(fontSize: 10),
                      ),
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    word.splitLabel,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: LabText.caption.copyWith(
                      color: TwilightAmberColors.amberPrimary,
                    ),
                  ),
                  const SizedBox(height: 3),
                  Text(
                    word.synthesis,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: LabText.caption,
                  ),
                ],
              ),
            ),
            IconButton(
              onPressed: onStar,
              icon: Icon(
                starred ? Icons.star_rounded : Icons.star_border_rounded,
                size: 19,
                color: starred
                    ? TwilightAmberColors.amberPrimary
                    : TwilightAmberColors.textMuted,
              ),
              splashRadius: 20,
            ),
          ],
        ),
      ),
    );
  }
}
