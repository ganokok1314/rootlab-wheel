import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:rootlab_wheel/data/models.dart';
import 'package:rootlab_wheel/widgets/wheel_dial.dart';
import 'package:rootlab_wheel/widgets/word_story.dart';

WordEntry _sample() => WordEntry.fromMap(
      <String, Object?>{
        'seq': 2,
        'word_id': 'W000103',
        'lemma': 'become',
        'pos': 'vi.',
        'kind': 'split',
        'synthesis': '朝某状态走来→变成',
        'narrative': 'be-：使、加强；come：来。合起来：朝某状态走来→变成。',
        'audit_seg': 'be- + come',
        'verdict': 'pass',
        'reason': '古英语 becuman 的直接继承',
      },
      <WordPart>[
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
      ],
      <String>['变得', '适合（与身份相称）'],
    );

void main() {
  testWidgets('转盘渲染词元扇区，左右拖动可换词', (WidgetTester tester) async {
    int steps = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: WheelDial(
              word: _sample(),
              index: 6,
              total: 100,
              masteryList: List<int>.filled(100, Mastery.none),
              onStep: (int d) => steps += d,
              onPartTap: (WordPart _) {},
            ),
          ),
        ),
      ),
    );

    expect(find.byType(WheelDial), findsOneWidget);
    expect(find.text('be-'), findsOneWidget);
    expect(find.text('come'), findsOneWidget);
    expect(find.textContaining('07 / 100'), findsOneWidget);

    await tester.drag(find.byType(WheelDial), const Offset(-95, 0));
    await tester.pumpAndSettle();
    expect(steps, greaterThan(0));
  });

  testWidgets('合词动画跳到终态时展示组合义与讲解', (WidgetTester tester) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: WordStory(word: _sample(), autoPlay: false),
          ),
        ),
      ),
    );
    await tester.pump();

    expect(find.text('两个词根合在一起 ↓'), findsOneWidget);
    expect(find.text('朝某状态走来→变成'), findsOneWidget);
    expect(find.text('由此逐步推生'), findsOneWidget);
    expect(find.text('词元讲解'), findsOneWidget);
    expect(find.text('变得'), findsOneWidget);
  });
}
