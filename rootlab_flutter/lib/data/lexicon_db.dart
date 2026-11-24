import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart' show rootBundle;
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// 随包发布的只读内容库。
///
/// assets/db/lexicon100.db 由 tool/build_lexicon.py 生成，首次启动复制到
/// sqflite 的可写目录后以 readOnly 打开。词库升级时按 version.txt 覆盖，
/// 用户学习记录放在独立的 user.db，因此升级不会丢数据。
class LexiconDatabase {
  static const String assetPath = 'assets/db/lexicon100.db';
  static const String versionAsset = 'assets/db/version.txt';
  static const String fileName = 'lexicon100.db';

  Database? _db;
  String _version = '';

  String get version => _version;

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
    _version = (await rootBundle.loadString(versionAsset)).trim();

    final String dir = await getDatabasesPath();
    final String path = p.join(dir, fileName);
    final File file = File(path);

    bool needCopy = !await file.exists();
    if (!needCopy) {
      try {
        final Database existing = await openDatabase(path, readOnly: true);
        final List<Map<String, Object?>> rows = await existing.rawQuery(
          "SELECT value FROM meta WHERE key = 'db_version'",
        );
        final String installed = rows.isEmpty
            ? ''
            : (rows.first['value'] as String? ?? '');
        await existing.close();
        needCopy = installed != _version;
      } catch (_) {
        needCopy = true;
      }
    }

    if (needCopy) {
      final ByteData data = await rootBundle.load(assetPath);
      final Uint8List bytes = data.buffer.asUint8List(
        data.offsetInBytes,
        data.lengthInBytes,
      );
      await file.create(recursive: true);
      await file.writeAsBytes(bytes, flush: true);
    }

    _db = await openDatabase(path, readOnly: true);
  }

  /// 一次性载入全部词条 + 分段 + 引申义（100 词，内存里做搜索/筛选更快）
  Future<List<WordEntry>> loadAllWords() async {
    final Database db = await database;
    final List<Map<String, Object?>> wordRows = await db.query(
      'words',
      orderBy: 'seq ASC',
    );
    final List<Map<String, Object?>> partRows = await db.query(
      'word_parts',
      orderBy: 'word_id ASC, part_index ASC',
    );
    final List<Map<String, Object?>> extRows = await db.query(
      'word_extensions',
      orderBy: 'word_id ASC, ext_index ASC',
    );

    final Map<String, List<WordPart>> parts = <String, List<WordPart>>{};
    for (final Map<String, Object?> row in partRows) {
      final String id = (row['word_id'] as String?) ?? '';
      parts.putIfAbsent(id, () => <WordPart>[]).add(WordPart.fromMap(row));
    }
    final Map<String, List<String>> exts = <String, List<String>>{};
    for (final Map<String, Object?> row in extRows) {
      final String id = (row['word_id'] as String?) ?? '';
      exts.putIfAbsent(id, () => <String>[]).add(
            (row['text'] as String?) ?? '',
          );
    }

    return wordRows
        .map(
          (Map<String, Object?> row) => WordEntry.fromMap(
            row,
            parts[(row['word_id'] as String?) ?? ''] ?? const <WordPart>[],
            exts[(row['word_id'] as String?) ?? ''] ?? const <String>[],
          ),
        )
        .toList();
  }

  /// 某个词元出现在哪些词里（点击转盘扇区 → 同族词）
  Future<List<String>> relatedWordIds(String form) async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.rawQuery(
      '''SELECT DISTINCT w.word_id, w.seq
           FROM word_morphemes wm
           JOIN words w ON w.word_id = wm.word_id
          WHERE wm.form = ?
          ORDER BY w.seq ASC''',
      <Object?>[form],
    );
    return rows
        .map((Map<String, Object?> r) => (r['word_id'] as String?) ?? '')
        .where((String id) => id.isNotEmpty)
        .toList();
  }

  Future<MorphemeInfo?> morpheme(String form) async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query(
      'morphemes',
      where: 'form = ?',
      whereArgs: <Object?>[form],
      limit: 1,
    );
    if (rows.isEmpty) {
      return null;
    }
    return MorphemeInfo.fromMap(rows.first);
  }

  Future<List<MorphemeInfo>> morphemes({int limit = 200}) async {
    final Database db = await database;
    final List<Map<String, Object?>> rows = await db.query(
      'morphemes',
      orderBy: 'word_count DESC, form ASC',
      limit: limit,
    );
    return rows.map(MorphemeInfo.fromMap).toList();
  }

  Future<void> close() async {
    final Database? db = _db;
    _db = null;
    if (db != null && db.isOpen) {
      await db.close();
    }
  }
}
