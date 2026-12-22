import 'progreso_repository.dart';
import 'supabase_service.dart';

/// Detecta y sincroniza CONTENIDO (tabla `palabras`) entre Supabase y SQLite
/// local. Complementa a `SyncProgresoService`, que sincroniza AVANCES del
/// estudiante en la dirección opuesta (SQLite → Supabase).
///
/// Directriz: al entrar a la app, si Supabase tiene contenido más nuevo que
/// el guardado localmente, ofrecer al usuario descargarlo.
class ContentSyncService {
  /// Clave en `ajuste_ui` donde se guarda el timestamp del último contenido
  /// bajado con éxito desde Supabase.
  static const lastSyncKey = 'last_content_sync';

  /// true si Supabase tiene contenido (`palabras.fecha_actualizacion`) más
  /// nuevo que el último guardado localmente. false también ante cualquier
  /// error (sin conexión, Supabase no inicializado, etc.) — nunca bloquea
  /// el arranque de la app ni genera una excepción no controlada.
  static Future<bool> hasNewContent() async {
    try {
      final remoteMax = await SupabaseService.maxFechaActualizacion();
      if (remoteMax == null) return false;
      final localStr = await ProgresoRepository.getAjuste(lastSyncKey);
      if (localStr == null) return true;
      final local = DateTime.tryParse(localStr);
      if (local == null) return true;
      return remoteMax.isAfter(local);
    } catch (_) {
      return false;
    }
  }
}
