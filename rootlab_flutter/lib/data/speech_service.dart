import 'package:flutter_tts/flutter_tts.dart';

/// 中文解说朗读。对应网页版的女声解说：
/// 网页用预生成 MP3 + SpeechSynthesis 降级；端上用系统 TTS，
/// 若设备没有中文语音包则优雅降级（不阻塞任何动画）。
///
/// 只使用 flutter_tts 各平台都稳定的基础 API，避免 iOS 音频会话
/// 相关枚举在不同版本间改名导致双端编译不一致。
class SpeechService {
  FlutterTts? _tts;
  bool _available = false;
  bool _initializing = false;

  bool get available => _available;

  Future<void> init() async {
    if (_initializing || _tts != null) {
      return;
    }
    _initializing = true;
    try {
      final FlutterTts tts = FlutterTts();
      await tts.setLanguage('zh-CN');
      await tts.setSpeechRate(0.48);
      await tts.setVolume(1.0);
      await tts.setPitch(1.05);
      _tts = tts;
      _available = true;
    } catch (_) {
      _available = false;
    } finally {
      _initializing = false;
    }
  }

  Future<void> speak(String text) async {
    if (text.trim().isEmpty) {
      return;
    }
    await init();
    final FlutterTts? tts = _tts;
    if (tts == null || !_available) {
      return;
    }
    try {
      await tts.stop();
      await tts.speak(text);
    } catch (_) {
      _available = false;
    }
  }

  Future<void> stop() async {
    final FlutterTts? tts = _tts;
    if (tts == null) {
      return;
    }
    try {
      await tts.stop();
    } catch (_) {
      // 部分平台在没有播放时 stop 会抛错，忽略即可
    }
  }
}
