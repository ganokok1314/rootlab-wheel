import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// 用户库：学习进度、事件流水、设置。与只读内容库分开，词库整包升级不丢数据。
class UserDatabase {
  static const String fileName = 'user.db';

  Database? _db;

  Future<Database> get database async {
    final Database? ready = _db;
    if (ready != null && ready.isOpen) {
      return ready;
    }
    await open();
    return _db!;
  }

  Future<void> open() async {
    final Database? current = _db;
    if (current != null && current.isOpen) {
      return;
    }
    final String path = p.join(await getDatabasesPath(), fileName);
    _db = await openDatabase(
      path,
      version: 1,
      onCreate: (Database db, int version) async {
        await db.execute('''
          CREATE TABLE user_progress (
            word_id      TEXT PRIMARY KEY,
            mastery      INTEGER NOT NULL DEFAULT 0,
            review_count INTEGER NOT NULL DEFAULT 0,
            starred      INTEGER NOT NULL DEFAULT 0,
            first_seen   TEXT,
            last_seen    TEXT
          )''');
        await db.execute('''
          CREATE TABLE user_events (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            word_id    TEXT NOT NULL,
            action     TEXT NOT NULL,
            created_at TEXT NOT NULL
          )''');
        await db.execute('''
          CREATE TABLE app_settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
          )''');
        await db.execute(
            'CREATE INDEX idx_events_day ON user_events(created_at)');
      },
    );
  }

  Future<Map<String, WordProgress>> allProgress() async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query('user_progress');
    return <String, WordProgress>{
      for (final Map<String, Object?> row in rows)
        (row['word_id'] as String? ?? ''): WordProgress.fromMap(row),
    };
  }

  /// 标记掌握度（同时记一条事件流水，便于以后换复习算法时离线重算）
  Future<void> setMastery(String wordId, int mastery) async {
    final Database db = await database;
    final String now = DateTime.now().toIso8601String();
    await db.transaction((Transaction txn) async {
      final List<Map<String, Object?>> rows = await txn.query(
        'user_progress',
        columns: <String>['word_id'],
        where: 'word_id = ?',
        whereArgs: <Object?>[wordId],
        limit: 1,
      );
      if (rows.isEmpty) {
        await txn.insert('user_progress', <String, Object?>{
          'word_id': wordId,
          'mastery': mastery,
          'review_count': 1,
          'starred': 0,
          'first_seen': now,
          'last_seen': now,
        });
      } else {
        await txn.rawUpdate(
          'UPDATE user_progress SET mastery = ?, '
          'review_count = review_count + 1, last_seen = ? WHERE word_id = ?',
          <Object?>[mastery, now, wordId],
        );
      }
      await txn.insert('user_events', <String, Object?>{
        'word_id': wordId,
        'action': 'mastery:$mastery',
        'created_at': now,
      });
    });
  }

  Future<void> toggleStar(String wordId) async {
    final Database db = await database;
    final String now = DateTime.now().toIso8601String();
    final List<Map<String, Object?>> rows = await db.query(
      'user_progress',
      columns: <String>['starred'],
      where: 'word_id = ?',
      whereArgs: <Object?>[wordId],
      limit: 1,
    );
    final int old = rows.isEmpty ? 0 : ((rows.first['starred'] as int?) ?? 0);
    final int next = old == 1 ? 0 : 1;
    if (rows.isEmpty) {
      await db.insert('user_progress', <String, Object?>{
        'word_id': wordId,
        'mastery': Mastery.none,
        'review_count': 0,
        'starred': next,
        'first_seen': now,
        'last_seen': now,
      });
    } else {
      await db.update(
        'user_progress',
        <String, Object?>{'starred': next},
        where: 'word_id = ?',
        whereArgs: <Object?>[wordId],
      );
    }
  }

  Future<void> markSeen(String wordId) async {
    final Database db = await database;
    final String now = DateTime.now().toIso8601String();
    await db.insert('user_events', <String, Object?>{
      'word_id': wordId,
      'action': 'view',
      'created_at': now,
    });
  }

  Future<String?> setting(String key) async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query(
      'app_settings',
      columns: <String>['value'],
      where: 'key = ?',
      whereArgs: <Object?>[key],
      limit: 1,
    );
    if (rows.isEmpty) {
      return null;
    }
    return rows.first['value'] as String?;
  }

  Future<void> setSetting(String key, String value) async {
    final Database db = await database;
    await db.insert(
      'app_settings',
      <String, Object?>{'key': key, 'value': value},
      conflictAlgorithm: ConflictAlgorithm.replace,
    );
  }

  Future<StudyStats> stats(int totalWords) async {
    final Database db = await database;
    final Map<String, WordProgress> progress = await allProgress();
    int known = 0;
    int fuzzy = 0;
    int unknown = 0;
    int starred = 0;
    int reviews = 0;
    int learned = 0;
    for (final WordProgress p in progress.values) {
      reviews += p.reviewCount;
      if (p.starred) {
        starred++;
      }
      switch (p.mastery) {
        case Mastery.known:
          known++;
          learned++;
          break;
        case Mastery.fuzzy:
          fuzzy++;
          learned++;
          break;
        case Mastery.unknown:
          unknown++;
          learned++;
          break;
        default:
          break;
      }
    }

    final List<Map<String, Object?>> events = await db.query(
      'user_events',
      columns: <String>['created_at'],
      where: "action LIKE 'mastery:%'",
    );
    final DateTime today = DateTime.now();
    final List<DateTime> days = List<DateTime>.generate(
      7,
      (int i) => DateTime(
        today.year,
        today.month,
        today.day - (6 - i),
      ),
    );
    final List<int> buckets = List<int>.filled(7, 0);
    for (final Map<String, Object?> row in events) {
      final DateTime? when = DateTime.tryParse(
        (row['created_at'] as String?) ?? '',
      );
      if (when == null) {
        continue;
      }
      for (int i = 0; i < days.length; i++) {
        final DateTime day = days[i];
        if (when.year == day.year &&
            when.month == day.month &&
            when.day == day.day) {
          buckets[i]++;
        }
      }
    }

    return StudyStats(
      total: totalWords,
      learned: learned,
      known: known,
      fuzzy: fuzzy,
      unknown: unknown,
      starred: starred,
      reviews: reviews,
      recentDays: buckets,
    );
  }

  /// 指定日期（yyyy-MM-dd）是否已打卡。
  Future<bool> hasCheckedIn(String dateKey) async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query(
      'user_events',
      columns: <String>['id'],
      where: "action = 'checkin' AND created_at LIKE ?",
      whereArgs: <Object?>['$dateKey%'],
      limit: 1,
    );
    return rows.isNotEmpty;
  }

  /// 打卡：同一天重复调用不会重复写入。返回是否新写入。
  Future<bool> checkIn() async {
    final String now = DateTime.now().toIso8601String();
    if (await hasCheckedIn(now.substring(0, 10))) {
      return false;
    }
    final Database db = await database;
    await db.insert('user_events', <String, Object?>{
      'word_id': '__daily__',
      'action': 'checkin',
      'created_at': now,
    });
    return true;
  }

  /// 全部打卡日期集合（yyyy-MM-dd）。
  Future<Set<String>> checkInDates() async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query(
      'user_events',
      columns: <String>['created_at'],
      where: "action = 'checkin'",
    );
    final Set<String> out = <String>{};
    for (final Map<String, Object?> row in rows) {
      final String value = (row['created_at'] as String?) ?? '';
      if (value.length >= 10) {
        out.add(value.substring(0, 10));
      }
    }
    return out;
  }

  Future<void> resetAll() async {
    final Database db = await database;
    await db.delete('user_progress');
    await db.delete('user_events');
  }

  Future<void> close() async {
    final Database? db = _db;
    _db = null;
    if (db != null && db.isOpen) {
      await db.close();
    }
  }
}
