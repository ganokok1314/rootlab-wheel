import 'package:flutter/material.dart';

import 'data/study_controller.dart';
import 'design_system/components/aura_bottom_nav.dart';
import 'design_system/components/aura_scaffold.dart';
import 'screens/checkin_screen.dart';
import 'screens/library_screen.dart';
import 'screens/profile_screen.dart';
import 'screens/quiz_screen.dart';
import 'screens/study_screen.dart';
import 'screens/word_card_screen.dart';
import 'theme.dart';
import 'widgets/settings_sheet.dart';

class RootLabApp extends StatefulWidget {
  const RootLabApp({super.key});

  @override
  State<RootLabApp> createState() => _RootLabAppState();
}

class _RootLabAppState extends State<RootLabApp> {
  final StudyController _controller = StudyController();

  @override
  void initState() {
    super.initState();
    _controller.init();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return StudyScope(
      controller: _controller,
      child: MaterialApp(
        title: '词根实验室 · 转盘背词',
        debugShowCheckedModeBanner: false,
        theme: buildLabTheme(),
        themeMode: ThemeMode.dark,
        // 跟随系统字号，但钳制在 0.85~1.3 倍，避免超大字号撑破转盘与按钮。
        builder: (BuildContext context, Widget? child) =>
            MediaQuery.withClampedTextScaling(
          minScaleFactor: 0.85,
          maxScaleFactor: 1.3,
          child: child ?? const SizedBox.shrink(),
        ),
        home: const HomeShell(),
      ),
    );
  }
}

class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _tab = 0;

  void _goStudy() => setState(() => _tab = 0);

  void _goLibrary([String filter = 'all']) {
    StudyScope.of(context).setLibraryFilter(filter);
    StudyScope.of(context).setLibraryQuery('');
    setState(() => _tab = 1);
  }

  void _openCards() {
    Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => const WordCardScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AuraScaffold(
      showAmbient: true,
      bottomNavigationBar: AuraBottomNav(
        currentIndex: _tab,
        onTap: (int index) => setState(() => _tab = index),
        items: const <AuraNavItem>[
          AuraNavItem(
            icon: Icons.blur_circular_outlined,
            activeIcon: Icons.blur_circular,
            label: '转盘',
          ),
          AuraNavItem(
            icon: Icons.list_alt_outlined,
            activeIcon: Icons.list_alt_rounded,
            label: '单词',
          ),
          AuraNavItem(
            icon: Icons.quiz_outlined,
            activeIcon: Icons.quiz_rounded,
            label: '练习',
          ),
          AuraNavItem(
            icon: Icons.event_available_outlined,
            activeIcon: Icons.event_available_rounded,
            label: '打卡',
          ),
          AuraNavItem(
            icon: Icons.person_outline_rounded,
            activeIcon: Icons.person_rounded,
            label: '我的',
          ),
        ],
      ),
      child: IndexedStack(
        index: _tab,
        children: <Widget>[
          StudyScreen(
            onOpenLibrary: () => _goLibrary(),
            onOpenSettings: () => showAppSettingsSheet(
              context,
              StudyScope.of(context),
            ),
          ),
          LibraryScreen(onGoStudy: _goStudy),
          const QuizScreen(),
          const CheckInScreen(),
          ProfileScreen(
            onOpenCheckIn: () => setState(() => _tab = 3),
            onOpenSettings: () => showAppSettingsSheet(
              context,
              StudyScope.of(context),
            ),
            onOpenCards: _openCards,
          ),
        ],
      ),
    );
  }
}
