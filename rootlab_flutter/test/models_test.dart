import 'package:flutter_test/flutter_test.dart';
import 'package:rootlab_wheel/data/models.dart';

void main() {
  group('WordEntry', () {
    final Map<String, Object?> row = <String, Object?>{
      'seq': 2,
      'word_id': 'W000103',
      'lemma': 'become',
      'pos': 'vi.',
      'kind': 'split',
      'synthesis': '朝某状态走来→变成',
      'narrative': 'be-：使、加强；come：来。',
      'audit_seg': 'be- + come',
      'verdict': 'pass',
      'reason': '古英语 becuman 的直接继承',
      'meaning_zh': '变成, 变得 | 适合',
    };

    final List<WordPart> parts = <WordPart>[
      const WordPart(
        surface: 'be-',
        gloss: '使、加强',
        role: 'prefix',
        partIndex: 0,
      ),
      const WordPart(
        surface: 'come',
        gloss: '来',
        role: 'root',
        partIndex: 1,
      ),
    ];

    WordEntry build() => WordEntry.fromMap(
          row,
          parts,
          <String>['变得', '适合（与身份相称）'],
        );

    test('解析核心字段', () {
      final WordEntry w = build();
      expect(w.seq, 2);
      expect(w.lemma, 'become');
      expect(w.wordId, 'W000103');
      expect(w.parts.length, 2);
      expect(w.extensions.length, 2);
      expect(w.isWhole, isFalse);
    });

    test('切分标签与语音解说', () {
      final WordEntry w = build();
      expect(w.splitLabel, 'be- + come');
      expect(w.speechText, contains('be，使、加强'));
      expect(w.speechText, contains('come，来'));
      expect(w.speechText, contains('合在一起'));
      expect(w.speechText, contains('由此推生'));
    });

    test('词元归一化', () {
      expect(parts.first.form, 'be');
      expect(
        const WordPart(
          surface: '-ment',
          gloss: '',
          role: 'suffix',
          partIndex: 0,
        ).form,
        'ment',
      );
    });
  });

  test('整词词不生成词元解说', () {
    final WordEntry w = WordEntry.fromMap(
      <String, Object?>{
        'seq': 1,
        'word_id': 'W000088',
        'lemma': 'even',
        'kind': 'whole',
        'synthesis': '平的；相等的',
      },
      <WordPart>[
        const WordPart(
          surface: 'even',
          gloss: '平的',
          role: 'whole',
          partIndex: 0,
        ),
      ],
      <String>[],
    );
    expect(w.isWhole, isTrue);
    expect(w.speechText, '合在一起，平的；相等的。');
  });

  test('掌握度文案', () {
    expect(Mastery.label(Mastery.none), '未学');
    expect(Mastery.label(Mastery.unknown), '不认识');
    expect(Mastery.label(Mastery.fuzzy), '模糊');
    expect(Mastery.label(Mastery.known), '认识');
  });
}
