import 'package:flutter/material.dart';

import '../data/study_controller.dart';
import '../theme.dart';

Future<void> showAppSettingsSheet(
  BuildContext context,
  StudyController controller,
) async {
  await showModalBottomSheet<void>(
    context: context,
    backgroundColor: LabColors.bgSoft,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
    ),
    builder: (BuildContext sheetContext) {
      // 开关改动会 notifyListeners，这里显式订阅以便弹层内即时刷新
      return AnimatedBuilder(
        animation: controller,
        builder: (BuildContext _, Widget? __) => Padding(
        padding: const EdgeInsets.fromLTRB(20, 18, 20, 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: <Widget>[
            Center(
              child: Container(
                width: 38,
                height: 4,
                decoration: BoxDecoration(
                  color: LabColors.dim.withOpacity(0.5),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
            ),
            const SizedBox(height: 18),
            const Text(
              '学习设置',
              style: TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w700,
                color: LabColors.ink,
              ),
            ),
            const SizedBox(height: 10),
            _SettingSwitch(
              title: '中文语音解说',
              subtitle: '切词时朗读词元原义与组合义（依赖系统中文语音包）',
              value: controller.voiceEnabled,
              onChanged: (bool value) => controller.setVoice(value),
            ),
            _SettingSwitch(
              title: '标记后自动跳下一词',
              subtitle: '点「认识 / 模糊 / 不认识」后自动换词',
              value: controller.autoAdvance,
              onChanged: (bool value) => controller.setAutoAdvance(value),
            ),
            _SettingSwitch(
              title: '自动播放合词动画',
              subtitle: '关闭后直接展示完整讲解，省电且更快',
              value: controller.autoPlayAnimation,
              onChanged: (bool value) => controller.setAutoPlay(value),
            ),
            const Divider(height: 24, color: LabColors.line),
            Text(
              '词库 v${controller.lexiconVersion} · ${controller.total} 词 · '
              '来源：端侧词库 word_audit / word_explanation（逐词人工审核）',
              style: LabText.caption,
            ),
            const SizedBox(height: 14),
            TextButton.icon(
              onPressed: () async {
                final bool? confirm = await showDialog<bool>(
                  context: sheetContext,
                  builder: (BuildContext dialogContext) => AlertDialog(
                    backgroundColor: LabColors.panel,
                    title: const Text('重置学习记录？'),
                    content: const Text(
                      '将清空掌握度、收藏与学习流水，词库内容不受影响。',
                    ),
                    actions: <Widget>[
                      TextButton(
                        onPressed: () =>
                            Navigator.of(dialogContext).pop(false),
                        child: const Text('取消'),
                      ),
                      TextButton(
                        onPressed: () =>
                            Navigator.of(dialogContext).pop(true),
                        child: const Text(
                          '重置',
                          style: TextStyle(color: LabColors.unknown),
                        ),
                      ),
                    ],
                  ),
                );
                if (confirm == true) {
                  await controller.resetProgress();
                }
              },
              icon: const Icon(
                Icons.restart_alt_rounded,
                size: 17,
                color: LabColors.unknown,
              ),
              label: const Text(
                '重置学习记录',
                style: TextStyle(color: LabColors.unknown),
              ),
            ),
          ],
        ),
        ),
      );
    },
  );
}

class _SettingSwitch extends StatelessWidget {
  const _SettingSwitch({
    required this.title,
    required this.subtitle,
    required this.value,
    required this.onChanged,
  });

  final String title;
  final String subtitle;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return SwitchListTile(
      contentPadding: EdgeInsets.zero,
      title: Text(title, style: LabText.body),
      subtitle: Text(subtitle, style: LabText.caption),
      value: value,
      activeColor: LabColors.accent,
      onChanged: onChanged,
    );
  }
}
