/// 内容库（assets/db/lexicon100.db）与用户库（user.db）的数据模型。
/// 字段与 tool/build_lexicon.py 生成的表一一对应。

/// 掌握度：0 未学 / 1 不认识 / 2 模糊 / 3 认识
class Mastery {
  static const int none = 0;
  static const int unknown = 1;
  static const int fuzzy = 2;
  static const int known = 3;

  static String label(int value) {
    switch (value) {
      case known:
        return '认识';
      case fuzzy:
        return '模糊';
      case unknown:
        return '不认识';
      default:
        return '未学';
    }
  }
}

class WordPart {
  const WordPart({
    required this.surface,
    required this.gloss,
    required this.role,
    required this.partIndex,
  });

  final String surface;
  final String gloss;
  final String role; // prefix / root / suffix / whole
  final int partIndex;

  String get form => surface.replaceAll('-', '').toLowerCase();

  factory WordPart.fromMap(Map<String, Object?> map) {
    return WordPart(
      surface: (map['surface'] as String?) ?? '',
      gloss: (map['gloss'] as String?) ?? '',
      role: (map['role'] as String?) ?? 'root',
      partIndex: (map['part_index'] as int?) ?? 0,
    );
  }
}

class WordEntry {
  const WordEntry({
    required this.seq,
    required this.wordId,
    required this.lemma,
    required this.pos,
    required this.ipa,
    required this.syllables,
    required this.gradeBand,
    required this.freqRank,
    required this.meaningZh,
    required this.auditSeg,
    required this.verdict,
    required this.reason,
    required this.principles,
    required this.kind,
    required this.synthesis,
    required this.derivation,
    required this.narrative,
    required this.example,
    required this.parts,
    required this.extensions,
  });

  final int seq;
  final String wordId;
  final String lemma;
  final String pos;
  final String ipa;
  final int syllables;
  final String gradeBand;
  final int freqRank;
  final String meaningZh;
  final String auditSeg;
  final String verdict;
  final String reason;
  final String principles;
  final String kind; // split / whole
  final String synthesis;
  final String derivation;
  final String narrative;
  final String example;
  final List<WordPart> parts;
  final List<String> extensions;

  bool get isWhole => kind == 'whole';

  String get splitLabel => parts.map((WordPart p) => p.surface).join(' + ');

  /// 用于语音解说：与网页版 NARRATION 模板同构
  String get speechText {
    final StringBuffer buffer = StringBuffer();
    for (final WordPart p in parts) {
      if (p.isWholePart) {
        break;
      }
      buffer.write('${p.surface.replaceAll('-', '')}，${p.gloss}；');
    }
    buffer.write('合在一起，$synthesis。');
    if (extensions.isNotEmpty) {
      buffer.write('由此推生，${extensions.join('；')}。');
    }
    return buffer.toString();
  }

  factory WordEntry.fromMap(
    Map<String, Object?> map,
    List<WordPart> parts,
    List<String> extensions,
  ) {
    return WordEntry(
      seq: (map['seq'] as int?) ?? 0,
      wordId: (map['word_id'] as String?) ?? '',
      lemma: (map['lemma'] as String?) ?? '',
      pos: (map['pos'] as String?) ?? '',
      ipa: (map['ipa'] as String?) ?? '',
      syllables: (map['syllables'] as int?) ?? 0,
      gradeBand: (map['grade_band'] as String?) ?? '',
      freqRank: (map['freq_rank'] as int?) ?? 0,
      meaningZh: (map['meaning_zh'] as String?) ?? '',
      auditSeg: (map['audit_seg'] as String?) ?? '',
      verdict: (map['verdict'] as String?) ?? '',
      reason: (map['reason'] as String?) ?? '',
      principles: (map['principles'] as String?) ?? '',
      kind: (map['kind'] as String?) ?? 'split',
      synthesis: (map['synthesis'] as String?) ?? '',
      derivation: (map['derivation'] as String?) ?? '',
      narrative: (map['narrative'] as String?) ?? '',
      example: (map['example'] as String?) ?? '',
      parts: parts,
      extensions: extensions,
    );
  }
}

extension WordPartX on WordPart {
  bool get isWholePart => role == 'whole';
}

/// 词元索引里的一个词元
class MorphemeInfo {
  const MorphemeInfo({
    required this.form,
    required this.display,
    required this.gloss,
    required this.role,
    required this.wordCount,
  });

  final String form;
  final String display;
  final String gloss;
  final String role;
  final int wordCount;

  factory MorphemeInfo.fromMap(Map<String, Object?> map) {
    return MorphemeInfo(
      form: (map['form'] as String?) ?? '',
      display: (map['display'] as String?) ?? '',
      gloss: (map['gloss'] as String?) ?? '',
      role: (map['role'] as String?) ?? 'root',
      wordCount: (map['word_count'] as int?) ?? 0,
    );
  }
}

/// 用户学习进度
class WordProgress {
  const WordProgress({
    required this.wordId,
    required this.mastery,
    required this.reviewCount,
    required this.starred,
    required this.lastSeen,
  });

  final String wordId;
  final int mastery;
  final int reviewCount;
  final bool starred;
  final String lastSeen;

  factory WordProgress.fromMap(Map<String, Object?> map) {
    return WordProgress(
      wordId: (map['word_id'] as String?) ?? '',
      mastery: (map['mastery'] as int?) ?? Mastery.none,
      reviewCount: (map['review_count'] as int?) ?? 0,
      starred: ((map['starred'] as int?) ?? 0) == 1,
      lastSeen: (map['last_seen'] as String?) ?? '',
    );
  }
}

class StudyStats {
  const StudyStats({
    required this.total,
    required this.learned,
    required this.known,
    required this.fuzzy,
    required this.unknown,
    required this.starred,
    required this.reviews,
    required this.recentDays,
  });

  final int total;
  final int learned;
  final int known;
  final int fuzzy;
  final int unknown;
  final int starred;
  final int reviews;
  final List<int> recentDays; // 最近 7 天每天的学习次数
}
