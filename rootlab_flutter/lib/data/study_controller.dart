import 'package:flutter/widgets.dart';

import 'lexicon_db.dart';
import 'models.dart';
import 'user_db.dart';

/// 全局状态：词库、进度、当前词、设置。
/// 用 ChangeNotifier + InheritedNotifier，不引入额外状态管理依赖。
class StudyController extends ChangeNotifier {
  final LexiconDatabase lexicon = LexiconDatabase();
  final UserDatabase user = UserDatabase();

  List<WordEntry> _words = const <WordEntry>[];
  Map<String, WordProgress> _progress = const <String, WordProgress>{};
  StudyStats _stats = const StudyStats(
    total: 0,
    learned: 0,
    known: 0,
    fuzzy: 0,
    unknown: 0,
    starred: 0,
    reviews: 0,
    recentDays: <int>[0, 0, 0, 0, 0, 0, 0],
  );

  Set<String> _checkInDates = <String>{};

  int _index = 0;
  bool _loading = true;
  String? _error;
  bool voiceEnabled = true;
  bool autoAdvance = true;
  bool autoPlayAnimation = true;
  String libraryFilter = 'all';
  String libraryQuery = '';

  List<WordEntry> get words => _words;
  Map<String, WordProgress> get progress => _progress;
  StudyStats get stats => _stats;
  bool get loading => _loading;
  String? get error => _error;
  int get index => _index;
  int get total => _words.length;
  bool get hasWords => _words.isNotEmpty;
  WordEntry? get current => _words.isEmpty
      ? null
      : _words[_index.clamp(0, _words.length - 1).toInt()];
  String get lexiconVersion => lexicon.version;

  Set<String> get checkInDates => _checkInDates;

  static String dateKey(DateTime date) =>
      '${date.year.toString().padLeft(4, '0')}-'
      '${date.month.toString().padLeft(2, '0')}-'
      '${date.day.toString().padLeft(2, '0')}';

  bool get checkedInToday => _checkInDates.contains(dateKey(DateTime.now()));

  /// 连续打卡天数：今天未打卡时从昨天往前数，避免凌晨断签显示 0。
  int get checkInStreak {
    int streak = 0;
    DateTime cursor = DateTime.now();
    if (!_checkInDates.contains(dateKey(cursor))) {
      cursor = cursor.subtract(const Duration(days: 1));
    }
    while (_checkInDates.contains(dateKey(cursor))) {
      streak++;
      cursor = cursor.subtract(const Duration(days: 1));
    }
    return streak;
  }

  WordProgress? progressOf(String wordId) => _progress[wordId];

  int masteryOf(String wordId) => _progress[wordId]?.mastery ?? Mastery.none;

  bool isStarred(String wordId) => _progress[wordId]?.starred ?? false;

  Future<void> init() async {
    _loading = true;
    _error = null;
    notifyListeners();
    try {
      await lexicon.open();
      await user.open();
      _words = await lexicon.loadAllWords();
      _progress = await user.allProgress();
      _checkInDates = await user.checkInDates();
      voiceEnabled = (await user.setting('voice')) != '0';
      autoAdvance = (await user.setting('auto_advance')) != '0';
      autoPlayAnimation = (await user.setting('auto_play')) != '0';
      final String? savedIndex = await user.setting('last_index');
      if (savedIndex != null) {
        _index = (int.tryParse(savedIndex) ?? 0).clamp(0, _words.length - 1);
      }
      await refreshStats();
      if (_words.isNotEmpty) {
        await user.markSeen(_words[_index].wordId);
      }
      _loading = false;
    } catch (e) {
      _error = '词库加载失败：$e';
      _loading = false;
    }
    notifyListeners();
  }

  Future<void> refreshStats() async {
    _stats = await user.stats(_words.length);
    notifyListeners();
  }

  Future<void> _saveIndex() async {
    await user.setSetting('last_index', '$_index');
  }

  void next() {
    if (_words.isEmpty) {
      return;
    }
    _index = (_index + 1) % _words.length;
    _commitWordChange();
  }

  void previous() {
    if (_words.isEmpty) {
      return;
    }
    _index = (_index - 1 + _words.length) % _words.length;
    _commitWordChange();
  }

  Future<void> jumpTo(int index) async {
    if (_words.isEmpty || index < 0 || index >= _words.length) {
      return;
    }
    _index = index;
    _commitWordChange();
  }

  Future<void> jumpToWordId(String wordId) async {
    final int i = _words.indexWhere((WordEntry w) => w.wordId == wordId);
    if (i >= 0) {
      await jumpTo(i);
    }
  }

  void _commitWordChange() {
    notifyListeners();
    _saveIndex();
    final WordEntry? word = current;
    if (word != null) {
      user.markSeen(word.wordId);
    }
  }

  Future<void> setMastery(int mastery) async {
    final WordEntry? word = current;
    if (word == null) {
      return;
    }
    await user.setMastery(word.wordId, mastery);
    _progress = await user.allProgress();
    await refreshStats();
    if (autoAdvance) {
      next();
    }
  }

  /// 按 wordId 标记掌握度，不影响当前转盘词（供卡片页 / 练习页使用）。
  Future<void> setMasteryOf(String wordId, int mastery) async {
    await user.setMastery(wordId, mastery);
    _progress = await user.allProgress();
    await refreshStats();
  }

  Future<void> checkInToday() async {
    await user.checkIn();
    _checkInDates = await user.checkInDates();
    notifyListeners();
  }

  /// 随机取词（练习 / 卡片抽词用）。
  List<WordEntry> randomWords(int count) {
    final List<WordEntry> pool = List<WordEntry>.from(_words)..shuffle();
    return pool.take(count).toList();
  }

  Future<void> toggleStar(String wordId) async {
    await user.toggleStar(wordId);
    _progress = await user.allProgress();
    await refreshStats();
  }

  Future<void> setVoice(bool value) async {
    voiceEnabled = value;
    await user.setSetting('voice', value ? '1' : '0');
    notifyListeners();
  }

  Future<void> setAutoAdvance(bool value) async {
    autoAdvance = value;
    await user.setSetting('auto_advance', value ? '1' : '0');
    notifyListeners();
  }

  Future<void> setAutoPlay(bool value) async {
    autoPlayAnimation = value;
    await user.setSetting('auto_play', value ? '1' : '0');
    notifyListeners();
  }

  void setLibraryFilter(String filter) {
    libraryFilter = filter;
    notifyListeners();
  }

  void setLibraryQuery(String query) {
    libraryQuery = query;
    notifyListeners();
  }

  List<WordEntry> filteredWords() {
    final String q = libraryQuery.trim().toLowerCase();
    return _words.where((WordEntry w) {
      final int mastery = masteryOf(w.wordId);
      final bool matchesFilter = switch (libraryFilter) {
        'unlearned' => mastery == Mastery.none,
        'unknown' => mastery == Mastery.unknown,
        'fuzzy' => mastery == Mastery.fuzzy,
        'known' => mastery == Mastery.known,
        'starred' => isStarred(w.wordId),
        'review' =>
          mastery == Mastery.unknown || mastery == Mastery.fuzzy,
        _ => true,
      };
      if (!matchesFilter) {
        return false;
      }
      if (q.isEmpty) {
        return true;
      }
      return w.lemma.toLowerCase().contains(q) ||
          w.meaningZh.toLowerCase().contains(q) ||
          w.splitLabel.toLowerCase().contains(q) ||
          w.synthesis.toLowerCase().contains(q);
    }).toList();
  }

  /// 点转盘扇区 → 同词元的其它词
  Future<List<WordEntry>> relatedWords(String form) async {
    final List<String> ids = await lexicon.relatedWordIds(form);
    final Map<String, WordEntry> byId = <String, WordEntry>{
      for (final WordEntry w in _words) w.wordId: w,
    };
    return ids
        .map((String id) => byId[id])
        .whereType<WordEntry>()
        .toList();
  }

  Future<MorphemeInfo?> morphemeInfo(String form) => lexicon.morpheme(form);

  Future<void> resetProgress() async {
    await user.resetAll();
    _progress = await user.allProgress();
    await refreshStats();
  }

  @override
  void dispose() {
    lexicon.close();
    user.close();
    super.dispose();
  }
}

/// 让子页面通过 StudyScope.of(context) 拿到同一个 controller。
class StudyScope extends InheritedNotifier<StudyController> {
  const StudyScope({
    super.key,
    required StudyController controller,
    required super.child,
  }) : super(notifier: controller);

  static StudyController of(BuildContext context) {
    final StudyScope? scope =
        context.dependOnInheritedWidgetOfExactType<StudyScope>();
    assert(scope != null, 'StudyScope is missing above this widget');
    return scope!.notifier!;
  }
}
