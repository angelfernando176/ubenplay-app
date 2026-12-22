import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:ubenplay_app/services/database_service.dart';

/// Hueco 2 (recuperar avances en dispositivo nuevo): prueba la semántica de
/// dedup/upsert sobre las tablas reales, usando SQLite en memoria (ffi), tal
/// como hacen los demás tests de persistencia de este proyecto.
void main() {
  setUpAll(() {
    sqfliteFfiInit();
  });

  test('progreso_usuario: upsert por PK no duplica (re-descarga idempotente)', () async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        version: 3,
        onCreate: (db, v) async => DatabaseService.createSchemaForTest(db),
      ),
    );

    final row = {
      'id_usuario': 7, 'total_xp': 100, 'total_correct': 10, 'total_attempts': 12,
      'lessons_completed': 2, 'current_streak': 1, 'longest_streak': 3,
      'sincronizado': 1, 'fecha_sync': '2026-01-01T00:00:00Z',
    };
    await db.insert('progreso_usuario', row, conflictAlgorithm: ConflictAlgorithm.replace);
    // "Re-descarga" (p.ej. el usuario reinstala y verifica de nuevo): no debe duplicar.
    await db.insert('progreso_usuario', {...row, 'total_xp': 150}, conflictAlgorithm: ConflictAlgorithm.replace);

    final rows = await db.query('progreso_usuario', where: 'id_usuario = ?', whereArgs: [7]);
    expect(rows.length, 1);
    expect(rows.single['total_xp'], 150);
    expect(rows.single['sincronizado'], 1, reason: 'lo que viene de Supabase ya está sincronizado, no debe re-subirse');

    await db.close();
  });

  test('leccion_palabras: dedup por clave natural evita duplicar en una segunda recuperación', () async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        version: 3,
        onCreate: (db, v) async => DatabaseService.createSchemaForTest(db),
      ),
    );

    Future<void> insertarSiNoExiste(Map<String, dynamic> r) async {
      final existing = await db.query('leccion_palabras',
          where: 'id_leccion = ? AND id_palabra = ? AND id_usuario = ? AND id_juego = ?',
          whereArgs: [r['id_leccion'], r['id_palabra'], r['id_usuario'], r['id_juego']],
          limit: 1);
      if (existing.isNotEmpty) return;
      await db.insert('leccion_palabras', r);
    }

    final fila = {
      'id_leccion': 5, 'id_palabra': 73, 'id_juego': 1, 'veces_revisada': 1,
      'aprendida': 1, 'respuesta': 1, 'id_usuario': 13,
      'fecha_registro': '2026-01-01T00:00:00Z', 'estado': 1, 'sincronizado': 1,
    };
    await insertarSiNoExiste(fila);
    await insertarSiNoExiste(fila); // segunda "recuperación": no debe duplicar

    final rows = await db.query('leccion_palabras', where: 'id_usuario = ?', whereArgs: [13]);
    expect(rows.length, 1);

    await db.close();
  });

  test('estado_leccion: upsert por (id_leccion, id_usuario) actualiza en vez de duplicar', () async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        version: 3,
        onCreate: (db, v) async => DatabaseService.createSchemaForTest(db),
      ),
    );

    Future<void> upsert(Map<String, dynamic> data) async {
      final existing = await db.query('estado_leccion',
          where: 'id_leccion = ? AND id_usuario = ?',
          whereArgs: [data['id_leccion'], data['id_usuario']], limit: 1);
      if (existing.isEmpty) {
        await db.insert('estado_leccion', data);
      } else {
        await db.update('estado_leccion', data,
            where: 'id_leccion = ? AND id_usuario = ?', whereArgs: [data['id_leccion'], data['id_usuario']]);
      }
    }

    await upsert({'id_leccion': 5, 'id_usuario': 13, 'id_juego': 1, 'sincronizado': 1});
    await upsert({'id_leccion': 5, 'id_usuario': 13, 'id_juego': 2, 'sincronizado': 1});

    final rows = await db.query('estado_leccion', where: 'id_usuario = ?', whereArgs: [13]);
    expect(rows.length, 1, reason: 'una sola fila de resume por lección×usuario, igual que guardarEstadoLeccion');
    expect(rows.single['id_juego'], 2);

    await db.close();
  });
}
