import 'progreso_repository.dart';
import 'supabase_service.dart';

/// Hueco 2 (directriz): si el usuario cambia de dispositivo, debe poder
/// recuperar sus avances con solo su correo + código de verificación. Este
/// servicio baja TODO lo que tenga en Supabase (progreso, leccion_palabras,
/// estado_leccion, eventos_usuario) y lo persiste en SQLite local, marcado
/// como ya sincronizado (para que la cola de subida no lo vuelva a subir).
///
/// Se dispara una sola vez por dispositivo/usuario: solo cuando todavía no
/// hay avance local para ese `id_usuario` (ver `shouldRecover`).
class AvancesRecoveryService {
  /// true si corresponde recuperar avances: hay sesión remota para este
  /// usuario pero el dispositivo actual todavía no tiene nada local.
  static Future<bool> shouldRecover(int idUsuario) async {
    final tieneLocal = await ProgresoRepository.tieneAvanceLocal(idUsuario);
    return !tieneLocal;
  }

  /// Descarga y persiste todos los avances remotos del usuario. Cada paso
  /// está aislado en su propio try/catch: un fallo parcial no debe dejar al
  /// usuario sin poder entrar a la app.
  static Future<void> downloadAll(int idUsuario) async {
    try {
      final progreso = await SupabaseService.fetchProgresoUsuario(idUsuario);
      if (progreso != null) {
        await ProgresoRepository.upsertProgresoUsuarioSincronizado(progreso);
      }
    } catch (_) {}

    try {
      final leccionPalabras = await SupabaseService.fetchLeccionPalabrasByUsuario(idUsuario);
      await ProgresoRepository.insertLeccionPalabrasSincronizadas(leccionPalabras);
    } catch (_) {}

    try {
      final estadoLeccion = await SupabaseService.fetchEstadoLeccionByUsuario(idUsuario);
      for (final r in estadoLeccion) {
        await ProgresoRepository.upsertEstadoLeccionSincronizado(r);
      }
    } catch (_) {}

    try {
      final eventos = await SupabaseService.fetchEventosUsuario(idUsuario);
      await ProgresoRepository.insertEventosUsuarioSincronizados(eventos);
    } catch (_) {}
  }
}
