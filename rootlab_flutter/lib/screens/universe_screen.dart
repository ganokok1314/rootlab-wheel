import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../data/models.dart';
import '../data/study_controller.dart';
import '../design_system/twilight_amber_colors.dart';
import '../design_system/twilight_amber_theme.dart';
import '../theme.dart';

const List<Color> _planetColors = <Color>[
  Color(0xFF526FE0), Color(0xFFE94F83), Color(0xFF27A7C8),
  Color(0xFFDA6847), Color(0xFF9B50BE), Color(0xFFF19C48),
];

class UniverseScreen extends StatelessWidget {
  const UniverseScreen({super.key, required this.onSelectRoot});
  final ValueChanged<String> onSelectRoot;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: <Widget>[
        const Positioned.fill(child: CustomPaint(painter: _UniversePainter())),
        SafeArea(
          child: LayoutBuilder(
            builder: (BuildContext context, BoxConstraints constraints) {
              final double width = math.min(constraints.maxWidth, 640);
              return Center(
                child: SizedBox(
                  width: width,
                  height: constraints.maxHeight,
                  child: Column(
                    children: <Widget>[
                      Padding(
                        padding: const EdgeInsets.fromLTRB(22, 22, 22, 4),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: <Widget>[
                            Text('词根星图', style: TwilightAmberText.title.copyWith(
                              fontSize: 34, color: TwilightAmberColors.amberPrimary,
                              fontFamily: LabText.serifFamily,
                            )),
                            const SizedBox(height: 3),
                            Text('探索词汇的宇宙', style: LabText.label.copyWith(
                              letterSpacing: 3, color: TwilightAmberColors.textPrimary,
                            )),
                          ],
                        ),
                      ),
                      Expanded(
                        child: LayoutBuilder(
                          builder: (BuildContext context, BoxConstraints box) {
                            return FutureBuilder<List<MorphemeInfo>>(
                              future: StudyScope.of(context).morphemes(limit: 12),
                              builder: (BuildContext context, AsyncSnapshot<List<MorphemeInfo>> snapshot) {
                                final List<MorphemeInfo> items = snapshot.data ?? const <MorphemeInfo>[];
                                return Stack(children: <Widget>[
                                  Positioned.fill(child: CustomPaint(painter: _OrbitPainter())),
                                  Center(child: Container(
                                    width: 126, height: 126,
                                    decoration: BoxDecoration(
                                      shape: BoxShape.circle,
                                      gradient: const RadialGradient(colors: <Color>[Color(0xFF39B9FF), Color(0xFF1762C5)]),
                                      boxShadow: <BoxShadow>[BoxShadow(color: const Color(0xFF308AFF).withValues(alpha: .4), blurRadius: 32)],
                                    ),
                                    child: const Icon(Icons.auto_awesome, size: 60, color: Colors.white),
                                  )),
                                  if (items.isEmpty && snapshot.connectionState != ConnectionState.waiting)
                                    Center(child: Text('词库暂不可用', style: LabText.caption)),
                                  for (int i = 0; i < items.length; i++)
                                    _Planet(info: items[i], color: _planetColors[i % _planetColors.length],
                                      position: _planetPosition(i, items.length), onTap: () => _openMap(context)),
                                  if (snapshot.connectionState == ConnectionState.waiting)
                                    const Center(child: CircularProgressIndicator()),
                                ]);
                              },
                            );
                          },
                        ),
                      ),
                      Padding(
                        padding: const EdgeInsets.fromLTRB(20, 10, 20, 20),
                        child: OutlinedButton.icon(
                          onPressed: () => _openMap(context),
                          icon: const Icon(Icons.arrow_forward_rounded),
                          label: const Text('选择一个星球，开始词汇探索'),
                          style: OutlinedButton.styleFrom(
                            minimumSize: const Size.fromHeight(54),
                            foregroundColor: Colors.white,
                            side: const BorderSide(color: Colors.white70),
                            shape: const StadiumBorder(),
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
      ],
    );
  }

  static Alignment _planetPosition(int index, int count) {
    final double angle = -math.pi / 2 + 2 * math.pi * index / math.max(count, 1);
    return Alignment(math.cos(angle) * .73, math.sin(angle) * .72);
  }

  void _openMap(BuildContext context) {
    Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => RootMapScreen(onSelectRoot: onSelectRoot)));
  }
}

class _Planet extends StatelessWidget {
  const _Planet({required this.info, required this.color, required this.position, required this.onTap});
  final MorphemeInfo info;
  final Color color;
  final Alignment position;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Align(
    alignment: position,
    child: Semantics(
      button: true,
      label: '打开 ${info.display} 字根地图',
      child: GestureDetector(
        onTap: onTap,
        child: Container(
          width: 76, height: 76,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            gradient: LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight,
              colors: <Color>[color.withValues(alpha: .8), color.withValues(alpha: .48)]),
            border: Border.all(color: Colors.white.withValues(alpha: .24)),
            boxShadow: <BoxShadow>[BoxShadow(color: color.withValues(alpha: .28), blurRadius: 18)],
          ),
          alignment: Alignment.center,
          padding: const EdgeInsets.all(7),
          child: Text(info.display, textAlign: TextAlign.center,
            maxLines: 2, overflow: TextOverflow.ellipsis,
            style: const TextStyle(color: Colors.white, fontSize: 15, fontWeight: FontWeight.w700)),
        ),
      ),
    ),
  );
}

class RootMapScreen extends StatefulWidget {
  const RootMapScreen({super.key, required this.onSelectRoot});
  final ValueChanged<String> onSelectRoot;
  @override
  State<RootMapScreen> createState() => _RootMapScreenState();
}

class _RootMapScreenState extends State<RootMapScreen> {
  final TextEditingController _search = TextEditingController();
  String _query = '';

  @override
  void dispose() { _search.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: TwilightAmberColors.canvas,
      body: Stack(children: <Widget>[
        const Positioned.fill(child: CustomPaint(painter: _UniversePainter())),
        SafeArea(child: LayoutBuilder(builder: (BuildContext context, BoxConstraints constraints) {
          return Center(child: SizedBox(width: math.min(constraints.maxWidth, 640), child: Column(children: <Widget>[
            Padding(padding: const EdgeInsets.fromLTRB(12, 8, 20, 8), child: Row(children: <Widget>[
              IconButton(onPressed: () => Navigator.of(context).pop(), icon: const Icon(Icons.arrow_back_rounded),
                tooltip: '返回宇宙星空', style: IconButton.styleFrom(backgroundColor: TwilightAmberColors.surface)),
              const SizedBox(width: 8),
              Text('字根地图', style: TwilightAmberText.title),
              const Spacer(),
              Text('点击字根查看词表', style: LabText.caption),
            ])),
            Padding(padding: const EdgeInsets.symmetric(horizontal: 18), child: TextField(
              controller: _search,
              onChanged: (String value) => setState(() => _query = value.trim().toLowerCase()),
              decoration: const InputDecoration(hintText: '搜索字根…', prefixIcon: Icon(Icons.search_rounded)),
            )),
            const SizedBox(height: 14),
            Expanded(child: FutureBuilder<List<MorphemeInfo>>(
              future: StudyScope.of(context).morphemes(limit: 250),
              builder: (BuildContext context, AsyncSnapshot<List<MorphemeInfo>> snapshot) {
                if (snapshot.connectionState == ConnectionState.waiting) return const Center(child: CircularProgressIndicator());
                final List<MorphemeInfo> all = snapshot.data ?? const <MorphemeInfo>[];
                final List<MorphemeInfo> visible = all.where((MorphemeInfo m) =>
                  _query.isEmpty || m.display.toLowerCase().contains(_query) || m.form.toLowerCase().contains(_query) || m.gloss.toLowerCase().contains(_query)).toList();
                if (visible.isEmpty) return Center(child: Text('没有找到字根', style: LabText.caption));
                return SingleChildScrollView(padding: const EdgeInsets.fromLTRB(16, 4, 16, 22),
                  child: Wrap(spacing: 0, runSpacing: 0, children: <Widget>[
                    for (int i = 0; i < visible.length; i++)
                      SizedBox(
                        width: (constraints.maxWidth - 32) /
                            (constraints.maxWidth > 520 ? 4 : 3),
                        height: 112,
                        child: _MapCell(
                          info: visible[i],
                          index: i,
                          onTap: () => _openWords(context, visible[i]),
                        ),
                      ),
                    ]));
              },
            )),
          ])));
        }))
      ]),
    );
  }

  void _openWords(BuildContext context, MorphemeInfo info) {
    Navigator.of(context).popUntil((Route<dynamic> route) => route.isFirst);
    widget.onSelectRoot(info.form);
  }
}

class _MapCell extends StatelessWidget {
  const _MapCell({required this.info, required this.index, required this.onTap});
  final MorphemeInfo info;
  final int index;
  final VoidCallback onTap;
  @override
  Widget build(BuildContext context) {
    final Color color = _planetColors[index % _planetColors.length];
    return Padding(padding: const EdgeInsets.all(5), child: Material(
      color: color.withValues(alpha: .30),
      borderRadius: BorderRadius.circular(22),
      child: InkWell(onTap: onTap, borderRadius: BorderRadius.circular(22),
        child: Container(decoration: BoxDecoration(borderRadius: BorderRadius.circular(22),
          border: Border.all(color: color.withValues(alpha: .58))),
          padding: const EdgeInsets.all(10),
          child: Column(mainAxisAlignment: MainAxisAlignment.center, children: <Widget>[
            Text(info.display, maxLines: 1, overflow: TextOverflow.ellipsis,
              style: const TextStyle(color: Colors.white, fontSize: 18, fontWeight: FontWeight.w700)),
            const SizedBox(height: 4),
            Text(info.gloss.isEmpty ? '${info.wordCount} 词' : info.gloss,
              maxLines: 2, overflow: TextOverflow.ellipsis, textAlign: TextAlign.center,
              style: LabText.caption.copyWith(fontSize: 10)),
          ])),
      ),
    ));
  }
}

class _UniversePainter extends CustomPainter {
  const _UniversePainter();
  @override
  void paint(Canvas canvas, Size size) {
    final Paint bg = Paint()..shader = const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight,
      colors: <Color>[Color(0xFF31134C), Color(0xFF0D0B1A), Color(0xFF27123F)]).createShader(Offset.zero & size);
    canvas.drawRect(Offset.zero & size, bg);
    final math.Random random = math.Random(31);
    final Paint star = Paint()..color = Colors.white.withValues(alpha: .66);
    for (int i = 0; i < 90; i++) {
      canvas.drawCircle(Offset(random.nextDouble() * size.width, random.nextDouble() * size.height), random.nextDouble() * 1.4 + .3, star);
    }
  }
  @override
  bool shouldRepaint(covariant _UniversePainter oldDelegate) => false;
}

class _OrbitPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final Paint p = Paint()..color = const Color(0xFF9337B9).withValues(alpha: .55)..style = PaintingStyle.stroke..strokeWidth = 1.4;
    final Offset center = size.center(Offset.zero);
    for (final double r in <double>[.24, .37, .49]) {
      canvas.drawCircle(center, math.min(size.width, size.height) * r, p);
    }
  }
  @override
  bool shouldRepaint(covariant _OrbitPainter oldDelegate) => false;
}
