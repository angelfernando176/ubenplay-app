import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import '../models/vocabulary_noun.dart';

class DatabaseService {
  static Database? _db;

  static Future<Database> get database async {
    if (_db != null) return _db!;
    final dbPath = await getDatabasesPath();
    _db = await openDatabase(
      join(dbPath, 'ubenplay_nouns.db'),
      version: 3,
      onCreate: (db, version) async {
        await db.execute('''CREATE TABLE nouns (
          id INTEGER PRIMARY KEY AUTOINCREMENT, category_id TEXT NOT NULL,
          category_index INTEGER, word_id INTEGER, spanish TEXT NOT NULL,
          german TEXT NOT NULL, article TEXT NOT NULL, plural TEXT NOT NULL,
          cefr_level TEXT NOT NULL, image TEXT NOT NULL, image_code TEXT NOT NULL,
          example_sentence TEXT, definition TEXT
        )''');
        await db.execute('''CREATE TABLE palabras (
          id_palabra INTEGER PRIMARY KEY AUTOINCREMENT, id_categoria INTEGER DEFAULT 1,
          palabra_es TEXT NOT NULL, palabra_de TEXT NOT NULL, id_tipo INTEGER,
          id_nivel INTEGER DEFAULT 1, id_tematica INTEGER, definicion TEXT,
          imagen_path TEXT, activo INTEGER DEFAULT 1, texto_emoji TEXT,
          oracion_ejemplo TEXT, example_sentence TEXT, definition TEXT
        )''');
        await db.execute('''CREATE TABLE sustantivos (
          id_palabra INTEGER PRIMARY KEY, plural TEXT
        )''');
        await _crearTablasPersistencia(db);
      },
      onUpgrade: (db, oldVersion, newVersion) async {
        // Migración de persistencia (v1 → v2): crear tablas nuevas sin borrar datos.
        await _crearTablasPersistencia(db);
      },
    );
    return _db!;
  }

  static VocabularyNoun _fromRow(Map<String, dynamic> row) {
    return VocabularyNoun(
      wordId: row['id_palabra'] as int? ?? row['id'] as int? ?? 0,
      spanish: (row['palabra_es'] ?? row['spanish'] ?? '') as String,
      german: (row['palabra_de'] ?? row['german'] ?? '') as String,
      article: row['article'] as String? ?? 'der',
      plural: row['plural'] as String? ?? row['sust_plural'] as String? ?? '',
      image: row['texto_emoji'] as String? ?? row['image'] as String? ?? '📦',
      imageCode: row['image_code'] as String? ?? '0000000001',
      exampleSentence: row['example_sentence'] as String? ?? '',
      definition: row['definition'] as String? ?? '',
      imageUrl: row['image_url'] as String? ?? '',
    );
  }

  static Future<void> clearAll() async {
    final db = await database;
    try { await db.delete('nouns'); } catch (_) {}
    try { await db.delete('palabras'); } catch (_) {}
    try { await db.delete('sustantivos'); } catch (_) {}
  }

  static Future<bool> hasData() async {
    final db = await database;
    try {
      final count = Sqflite.firstIntValue(await db.rawQuery('SELECT COUNT(*) FROM nouns'));
      if (count != null && count > 0) return true;
    } catch (_) {}
    return false;
  }

  static Future<Map<String, List<VocabularyNoun>>> getAllGrouped() async {
    final db = await database;
    try {
      final rows = await db.query('nouns', orderBy: 'category_id, category_index ASC');
      if (rows.isNotEmpty) {
        final map = <String, List<VocabularyNoun>>{};
        for (final row in rows) {
          final cat = row['category_id'] as String;
          map.putIfAbsent(cat, () => []);
          map[cat]!.add(_fromRow(row));
        }
        return map;
      }
    } catch (_) {}
    return {};
  }

  static String _tematicaName(int id) {
    const names = {1:'family',2:'house',3:'food',4:'transport',5:'jobs',6:'travel',
      7:'city',8:'office',9:'tech',10:'health',11:'shopping',12:'city2',13:'timeplan',
      15:'animals',17:'school',99:'general'};
    return names[id] ?? 'general';
  }

  static Future<Map<String, int>> getCategoryCounts() async {
    final db = await database;
    try {
      final rows = await db.rawQuery('SELECT id_tematica, COUNT(*) as cnt FROM palabras WHERE activo=1 AND id_categoria=1 GROUP BY id_tematica');
      final map = <String, int>{};
      for (final row in rows) {
        map[_tematicaName(row['id_tematica'] as int? ?? 99)] = row['cnt'] as int;
      }
      if (map.isNotEmpty) return map;
    } catch (_) {}
    try {
      final rows = await db.rawQuery('SELECT category_id, COUNT(*) as cnt FROM nouns GROUP BY category_id');
      final map = <String, int>{};
      for (final row in rows) {
        map[row['category_id'] as String] = row['cnt'] as int;
      }
      return map;
    } catch (_) {
      return {};
    }
  }

  static Future<int> importFromExcel(List<Map<String, String>> rows, String category) async {
    final db = await database;
    int imported = 0;
    for (final row in rows) {
      try {
        await db.insert('nouns', {
          'category_id': category, 'spanish': row['spanish'] ?? '',
          'german': row['german'] ?? '', 'article': row['article'] ?? 'der',
          'plural': row['plural'] ?? '', 'cefr_level': row['level'] ?? 'A1',
          'image': '📦', 'image_code': (imported + 1).toString().padLeft(10, '0'),
          'example_sentence': row['example_sentence'] ?? '',
          'definition': row['definition'] ?? '',
        });
        imported++;
      } catch (_) {}
    }
    return imported;
  }

  /// Cálculo puro del diff diferencial (directriz: "resta entre las dos
  /// tablas, únicamente la diferencia debe sincronizarse"): de una lista de
  /// palabras remotas, cuáles `imageCode` todavía NO existen localmente.
  /// Sin I/O — testeable sin base de datos real.
  static List<VocabularyNoun> diffNewNouns(Set<String> existingImageCodes, List<VocabularyNoun> remote) {
    return remote.where((n) => !existingImageCodes.contains(n.imageCode)).toList();
  }

  /// Diff diferencial genérico por ID entero (reusado por lecciones/temáticas):
  /// de una lista remota, cuáles filas tienen un ID que todavía NO existe
  /// localmente. Sin I/O — testeable sin base de datos real.
  static List<Map<String, dynamic>> diffNewById(
    Set<int> existingIds,
    List<Map<String, dynamic>> remote,
    int Function(Map<String, dynamic>) idOf,
  ) {
    return remote.where((row) => !existingIds.contains(idOf(row))).toList();
  }

  /// Persiste en `nouns` Únicamente las palabras remotas que todavía no
  /// existen localmente (por `image_code`). Nunca reemplaza ni borra filas
  /// existentes — carga diferencial, no full-resync.
  static Future<int> upsertNounsDifferential(Map<String, List<VocabularyNoun>> remoteGrouped) async {
    final db = await database;
    final existingRows = await db.query('nouns', columns: ['image_code']);
    final existingCodes = existingRows.map((r) => r['image_code'] as String).toSet();
    int inserted = 0;
    for (final entry in remoteGrouped.entries) {
      final nuevas = diffNewNouns(existingCodes, entry.value);
      for (final n in nuevas) {
        try {
          await db.insert('nouns', {
            'category_id': entry.key,
            'word_id': n.wordId,
            'spanish': n.spanish,
            'german': n.german,
            'article': n.article,
            'plural': n.plural,
            'cefr_level': n.cefrLevel.name,
            'image': n.image,
            'image_code': n.imageCode,
            'example_sentence': n.exampleSentence,
            'definition': n.definition,
          });
          existingCodes.add(n.imageCode);
          inserted++;
        } catch (_) {}
      }
    }
    return inserted;
  }

  static Future<void> insertBatch(List<Map<String, dynamic>> rows) async {
    final db = await database;
    for (final row in rows) {
      try { await db.insert('palabras', row); } catch (_) {}
    }
  }

  // ═══ catálogo de lecciones/temáticas (local, espejo de Supabase) ═══

  /// Upsert por PK (`id_tematica`). Usado para persistir `v_tematicas_disponibles`.
  static Future<void> upsertTematicasLocal(List<Map<String, dynamic>> rows) async {
    final db = await database;
    for (final row in rows) {
      try {
        await db.insert('tematicas_local', row, conflictAlgorithm: ConflictAlgorithm.replace);
      } catch (_) {}
    }
  }

  static Future<List<Map<String, dynamic>>> getTematicasLocal() async {
    final db = await database;
    return db.query('tematicas_local');
  }

  /// Upsert por PK (`id_leccion`). Usado para persistir `v_lecciones`.
  static Future<void> upsertLeccionesLocal(List<Map<String, dynamic>> rows) async {
    final db = await database;
    for (final row in rows) {
      try {
        await db.insert('lecciones_local', row, conflictAlgorithm: ConflictAlgorithm.replace);
      } catch (_) {}
    }
  }

  static Future<List<Map<String, dynamic>>> getLeccionesLocal() async {
    final db = await database;
    return db.query('lecciones_local');
  }

  /// Solo los `id_leccion` locales (para el diff diferencial de T6).
  static Future<Set<int>> getLeccionesLocalIds() async {
    final db = await database;
    final rows = await db.query('lecciones_local', columns: ['id_leccion']);
    return rows.map((r) => r['id_leccion'] as int).toSet();
  }

  static Future<void> deleteByCategory(String categoryId) async {
    final db = await database;
    await db.delete('palabras', where: 'id_tematica = ?', whereArgs: [_tematicaId(categoryId)]);
  }
  
  static int _tematicaId(String name) {
    const map = {'family':1,'house':2,'food':3,'transport':4,'jobs':5,'travel':6,'city':7,'office':8,'tech':9,'health':10,'shopping':11,'city2':12,'timeplan':13,'general':99};
    return map[name.toLowerCase()] ?? 99;
  }

  /// Crea las tablas de persistencia del estudiante (directriz: SQLite → Supabase).
  /// Idempotente (IF NOT EXISTS); tablas que NACEN en el móvil llevan sincronizado+fecha_sync.
  static Future<void> createSchemaForTest(Database db) => _crearTablasPersistencia(db);

  static Future<void> _crearTablasPersistencia(Database db) async {
    await db.execute('''CREATE TABLE IF NOT EXISTS progreso_usuario (
      id_usuario           INTEGER PRIMARY KEY,
      total_xp             INTEGER NOT NULL DEFAULT 0,
      total_correct        INTEGER NOT NULL DEFAULT 0,
      total_attempts       INTEGER NOT NULL DEFAULT 0,
      lessons_completed    INTEGER NOT NULL DEFAULT 0,
      current_streak       INTEGER NOT NULL DEFAULT 0,
      longest_streak       INTEGER NOT NULL DEFAULT 0,
      last_practice_date   TEXT,
      ultima_actualizacion TEXT NOT NULL DEFAULT (datetime('now')),
      sincronizado         INTEGER NOT NULL DEFAULT 0,
      fecha_sync           TEXT
    )''');

    await db.execute('''CREATE TABLE IF NOT EXISTS leccion_palabras (
      id_leccion_palabra INTEGER PRIMARY KEY AUTOINCREMENT,
      id_leccion         INTEGER NOT NULL,
      id_palabra         INTEGER NOT NULL,
      id_detalle         INTEGER,
      id_juego           INTEGER,
      veces_revisada     INTEGER NOT NULL DEFAULT 0,
      aprendida          INTEGER NOT NULL DEFAULT 0,
      respuesta          INTEGER,
      id_usuario         INTEGER NOT NULL,
      fecha_registro     TEXT NOT NULL DEFAULT (datetime('now')),
      estado             INTEGER NOT NULL DEFAULT 1,
      id_datos_batch     INTEGER,
      sincronizado       INTEGER NOT NULL DEFAULT 0,
      fecha_sync         TEXT
    )''');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_lp_leccion_user ON leccion_palabras(id_leccion, id_usuario)');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_lp_user_fecha ON leccion_palabras(id_usuario, fecha_registro)');

    await db.execute('''CREATE TABLE IF NOT EXISTS estado_leccion (
      id_estado_leccion    INTEGER PRIMARY KEY AUTOINCREMENT,
      id_leccion           INTEGER NOT NULL,
      id_usuario           INTEGER NOT NULL,
      id_leccion_palabra   INTEGER,
      id_juego             INTEGER,
      sequence_hash        TEXT,
      fecha_actualizacion  TEXT NOT NULL DEFAULT (datetime('now')),
      sincronizado         INTEGER NOT NULL DEFAULT 0,
      fecha_sync           TEXT
    )''');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_estado_leccion_user ON estado_leccion(id_usuario)');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_estado_leccion_leccion ON estado_leccion(id_leccion)');

    await db.execute('''CREATE TABLE IF NOT EXISTS eventos_usuario (
      id           INTEGER PRIMARY KEY AUTOINCREMENT,
      id_usuario   INTEGER NOT NULL,
      tipo_evento  TEXT NOT NULL,
      fecha_hora   TEXT NOT NULL DEFAULT (datetime('now')),
      dispositivo  TEXT,
      sincronizado INTEGER NOT NULL DEFAULT 0,
      fecha_sync   TEXT
    )''');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_eventos_user ON eventos_usuario(id_usuario)');

    await db.execute('''CREATE TABLE IF NOT EXISTS registro_usuarios (
      id             INTEGER PRIMARY KEY AUTOINCREMENT,
      fecha_hora     TEXT NOT NULL DEFAULT (datetime('now')),
      id_usuario     INTEGER NOT NULL,
      codigo_enviado TEXT,
      tipo_cambio    TEXT,
      sincronizado   INTEGER NOT NULL DEFAULT 0,
      fecha_sync     TEXT
    )''');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_registro_user ON registro_usuarios(id_usuario)');

    await db.execute('''CREATE TABLE IF NOT EXISTS ajuste_ui (
      id         INTEGER PRIMARY KEY AUTOINCREMENT,
      clave      TEXT UNIQUE NOT NULL,
      valor      TEXT,
      updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )''');

    // Directriz (2026-12-19): espejo local del catálogo de lecciones/temáticas
    // (hoy solo vivía en memoria vía LeccionesService). Aprobado explícitamente
    // por el usuario antes de crear estas tablas (odd/tasks/detectar-contenido-nuevo.md).
    await db.execute('''CREATE TABLE IF NOT EXISTS tematicas_local (
      id_tematica          INTEGER PRIMARY KEY,
      nombre_tematica      TEXT,
      lecciones_disponibles INTEGER
    )''');

    await db.execute('''CREATE TABLE IF NOT EXISTS lecciones_local (
      id_leccion          INTEGER PRIMARY KEY,
      id_tematica         INTEGER,
      nombre_tematica     TEXT,
      id_categoria        INTEGER,
      fecha_inicio        TEXT,
      cantidad_palabras   INTEGER,
      porcentaje_aciertos INTEGER,
      tipo_leccion        INTEGER,
      id_suscripcion      TEXT,
      id_nivel            INTEGER
    )''');
    await db.execute('CREATE INDEX IF NOT EXISTS idx_lecciones_local_tematica ON lecciones_local(id_tematica)');
  }
}
