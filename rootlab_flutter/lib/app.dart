import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'data/study_controller.dart';
import 'screens/library_screen.dart';
import 'screens/stats_screen.dart';
import 'screens/study_screen.dart';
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      resizeToAvoidBottomInset: true,
      body: LabBackground(
        child: SafeArea(
          child: LayoutBuilder(
            builder: (BuildContext context, BoxConstraints constraints) {
              // 平板 / 折叠屏展开态 / 横屏：正文限宽居中，背景仍铺满全屏。
              final double contentWidth = math.min(constraints.maxWidth, 640.0);
              return Center(
                child: SizedBox(
                  width: contentWidth,
                  height: constraints.maxHeight,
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
                      StatsScreen(onOpenReview: () => _goLibrary('review')),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _tab,
        onTap: (int index) => setState(() => _tab = index),
        items: const <BottomNavigationBarItem>[
          BottomNavigationBarItem(
            icon: Icon(Icons.blur_circular_outlined),
            activeIcon: Icon(Icons.blur_circular),
            label: '转盘背词',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.list_alt_outlined),
            activeIcon: Icon(Icons.list_alt_rounded),
            label: '词表',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.insights_outlined),
            activeIcon: Icon(Icons.insights_rounded),
            label: '进度',
          ),
        ],
      ),
    );
  }
}
