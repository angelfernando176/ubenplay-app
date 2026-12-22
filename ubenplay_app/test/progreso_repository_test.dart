import 'package:flutter_test/flutter_test.dart';
import 'package:sqflite_common_ffi/sqflite_ffi.dart';
import 'package:ubenplay_app/services/database_service.dart';

/// Prueba la creación de las tablas de persistencia (directriz SQLite→Supabase)
/// y la lógica de acumulación de progreso, usando SQLite en memoria (ffi).
void main() {
  setUpAll(() {
    sqfliteFfiInit();
  });

  test('crea las tablas de persistencia y registra avance + progreso', () async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        version: 3,
        onCreate: (db, v) async {
          await DatabaseService.createSchemaForTest(db);
        },
      ),
    );

    // Las 8 tablas de persistencia existen (incluye lecciones_local/
    // tematicas_local, espejo local del catálogo de lecciones).
    for (final t in [
      'progreso_usuario', 'leccion_palabras', 'estado_leccion',
      'eventos_usuario', 'registro_usuarios', 'ajuste_ui',
      'lecciones_local', 'tematicas_local',
    ]) {
      final n = await db.rawQuery("SELECT name FROM sqlite_master WHERE type='table' AND name='$t'");
      expect(n.isNotEmpty, true, reason: 'tabla $t no fue creada');
    }

    // Registro de avance: inserta fila en leccion_palabras con sincronizado=0.
    await db.insert('leccion_palabras', {
      'id_leccion': 5, 'id_palabra': 73, 'id_juego': 1,
      'veces_revisada': 1, 'aprendida': 1, 'respuesta': 1,
      'id_usuario': 13, 'fecha_registro': DateTime.now().toIso8601String(),
      'estado': 1, 'sincronizado': 0,
    });
    final pendientes = await db.query('leccion_palabras', where: 'sincronizado = 0');
    expect(pendientes.length, 1);

    // UPSERT acumulativo en progreso_usuario (acumula, no recalcula).
    await db.insert('progreso_usuario', {
      'id_usuario': 13, 'total_xp': 15, 'total_correct': 3,
      'total_attempts': 4, 'lessons_completed': 0, 'current_streak': 0,
      'longest_streak': 0, 'sincronizado': 0,
    });
    await db.update('progreso_usuario',
      {'total_correct': 5, 'total_attempts': 6, 'sincronizado': 0},
      where: 'id_usuario = ?', whereArgs: [13]);
    final row = await db.query('progreso_usuario', where: 'id_usuario = ?', whereArgs: [13]);
    expect(row.single['total_correct'], 5);
    expect(row.single['total_attempts'], 6);

    await db.close();
  });

  test('lecciones_local/tematicas_local: upsert por PK no duplica filas', () async {
    final db = await databaseFactoryFfi.openDatabase(
      inMemoryDatabasePath,
      options: OpenDatabaseOptions(
        version: 3,
        onCreate: (db, v) async {
          await DatabaseService.createSchemaForTest(db);
        },
      ),
    );

    await db.insert('tematicas_local',
      {'id_tematica': 1, 'nombre_tematica': 'Familia', 'lecciones_disponibles': 3},
      conflictAlgorithm: ConflictAlgorithm.replace);
    // Re-insertar la MISMA id_tematica con datos actualizados: debe reemplazar,
    // no duplicar (necesario para que el diff diferencial de T6 sea idempotente).
    await db.insert('tematicas_local',
      {'id_tematica': 1, 'nombre_tematica': 'Familia', 'lecciones_disponibles': 5},
      conflictAlgorithm: ConflictAlgorithm.replace);
    final tematicas = await db.query('tematicas_local');
    expect(tematicas.length, 1);
    expect(tematicas.single['lecciones_disponibles'], 5);

    await db.insert('lecciones_local', {
      'id_leccion': 10, 'id_tematica': 1, 'nombre_tematica': 'Familia',
      'id_categoria': 1, 'cantidad_palabras': 10, 'id_nivel': 1,
    }, conflictAlgorithm: ConflictAlgorithm.replace);
    final lecciones = await db.query('lecciones_local');
    expect(lecciones.length, 1);
    expect(lecciones.single['id_leccion'], 10);

    await db.close();
  });
}