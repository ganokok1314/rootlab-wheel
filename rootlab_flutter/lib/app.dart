import 'package:flutter/material.dart';

import 'data/study_controller.dart';
import 'design_system/components/aura_bottom_nav.dart';
import 'design_system/components/aura_scaffold.dart';
import 'screens/library_screen.dart';
import 'screens/stats_screen.dart';
import 'screens/study_screen.dart';
import 'screens/universe_screen.dart';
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

  void _goStudy() => setState(() => _tab = 1);

  void _goLibrary([String filter = 'all', String query = '']) {
    StudyScope.of(context).setLibraryFilter(filter);
    StudyScope.of(context).setLibraryQuery(query);
    setState(() => _tab = 2);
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
            icon: Icons.public_outlined,
            activeIcon: Icons.public_rounded,
            label: '宇宙星空',
          ),
          AuraNavItem(
            icon: Icons.blur_circular_outlined,
            activeIcon: Icons.blur_circular,
            label: '转盘背词',
          ),
          AuraNavItem(
            icon: Icons.list_alt_outlined,
            activeIcon: Icons.list_alt_rounded,
            label: '词表',
          ),
          AuraNavItem(
            icon: Icons.insights_outlined,
            activeIcon: Icons.insights_rounded,
            label: '进度',
          ),
        ],
      ),
      child: IndexedStack(
        index: _tab,
        children: <Widget>[
          UniverseScreen(onSelectRoot: (String form) => _goLibrary('all', form)),
          StudyScreen(
            onOpenLibrary: () => _goLibrary(),
            onOpenSettings: () => showAppSettingsSheet(
              context,
              StudyScope.of(context),
            ),
          ),
          LibraryScreen(onGoStudy: _goStudy),
          StatsScreen(onOpenReview: () => _goLibrary('review')),
        ],
      ),
    );
  }
}
