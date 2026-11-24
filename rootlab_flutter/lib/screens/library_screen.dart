import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../theme.dart';
import '../widgets/settings_sheet.dart';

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
                child: Text(
                  '词表 · 100 词',
                  style: TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w700,
                    color: LabColors.ink,
                  ),
                ),
              ),
              IconButton(
                onPressed: () => showAppSettingsSheet(context, c),
                icon: const Icon(Icons.tune_rounded, size: 20),
                color: LabColors.dim,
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
            decoration: InputDecoration(
              hintText: '搜索单词 / 词元 / 释义',
              hintStyle: LabText.caption,
              prefixIcon: const Icon(
                Icons.search_rounded,
                size: 19,
                color: LabColors.dim,
              ),
              filled: true,
              fillColor: LabColors.panel.withOpacity(0.75),
              contentPadding: const EdgeInsets.symmetric(vertical: 10),
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: const BorderSide(color: LabColors.line),
              ),
              enabledBorder: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
                borderSide: const BorderSide(color: LabColors.line),
              ),
            ),
          ),
        ),
        const SizedBox(height: 10),
        SizedBox(
          height: 38,
          child: ListView.separated(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            scrollDirection: Axis.horizontal,
            itemCount: _filters.length,
            separatorBuilder: (_, __) => const SizedBox(width: 8),
            itemBuilder: (BuildContext context, int i) {
              final (String key, String label) = _filters[i];
              final bool selected = c.libraryFilter == key;
              return ChoiceChip(
                label: Text(label),
                selected: selected,
                showCheckmark: false,
                backgroundColor: LabColors.panel.withOpacity(0.6),
                selectedColor: LabColors.accent.withOpacity(0.22),
                side: BorderSide(
                  color: selected
                      ? LabColors.accent.withOpacity(0.6)
                      : LabColors.line,
                ),
                labelStyle: TextStyle(
                  fontSize: 12,
                  color: selected ? LabColors.accent : LabColors.dim,
                ),
                onSelected: (_) => c.setLibraryFilter(key),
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
                  child: Text(
                    '没有符合条件的词',
                    style: LabText.caption,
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
                        c.jumpTo(words[i].seq - 1);
                        onGoStudy();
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
      child: Material(
        color: LabColors.panel.withOpacity(0.62),
        borderRadius: BorderRadius.circular(14),
        child: InkWell(
          borderRadius: BorderRadius.circular(14),
          onTap: onTap,
          child: Container(
            padding: const EdgeInsets.fromLTRB(14, 12, 8, 12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: LabColors.line),
            ),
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
                              style: LabText.body.copyWith(
                                fontSize: 17,
                                fontWeight: FontWeight.w700,
                                color: LabColors.root,
                              ),
                            ),
                          ),
                          const SizedBox(width: 8),
                          Container(
                            width: 6,
                            height: 6,
                            decoration: BoxDecoration(
                              color: _statusColor.withOpacity(0.9),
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
                          color: LabColors.accent,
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
                    color: starred ? LabColors.fuzzy : LabColors.dim,
                  ),
                  splashRadius: 20,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
