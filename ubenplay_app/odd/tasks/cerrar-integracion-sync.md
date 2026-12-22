# Cerrar integración de la cola de sync (SyncProgresoService)

Cablear el disparo de `SyncProgresoService.sync()` también al terminar una lección (ya está cableado al abrir la app), confirmar que `idUsuario` real fluye desde la sesión, y probar el flujo end-to-end en el dispositivo Android conectado.

## Specs

- S1: Usuario (verbatim, pedido inicial de la sesión): "vamos a reiniciar el desarrollo de esta app. Vamos a comenzar por crear la APK con el estado actual de la aplicación(igualmente en la ruta C:\data\data\apk); luego, activa la app web (en modo local) para establecer las actividades que estan pendientes por realizar"
- S2: Usuario eligió, de la lista de pendientes presentada, la opción: "Cerrar la integración de sync" — "Cablear SyncProgresoService.sync() en main.dart/auth_gate.dart y verificar idUsuario real + prueba end-to-end en el APK".
- S3: `PROJECT_STATUS.md` (pendiente citado): "Disparar la cola `SyncProgresoService.sync()` al abrir la app / al terminar lección (no está cableado aún en `main.dart`/`auth_gate.dart`)."
- S4: `PROJECT_STATUS.md` (pendiente citado): "`id_usuario` real en `_enviarAvance`/`_finalizeLesson`: hoy `category_screen` pasa `idLeccion`/`idUsuario`; confirmar que `idUsuario` fluye desde la sesión (`UsuarioService.loadSession()`)."
- S5: `PROJECT_STATUS.md` (pendiente citado): "Verificar el avance contra Supabase: probar en APK que al jugar crea filas `leccion_palabras` (sincronizado=0) y luego la cola las sube."

## Tasks

- T1 [S3] ✅ DONE — Cablear `SyncProgresoService.sync()` también al terminar una lección (`_finalizeLesson` en `lib/screens/lesson_screen.dart`), fire-and-forget, sin bloquear la UI. Ya está cableado en `main.dart:37` al abrir la app (dentro de la rama `useSupabase`), falta el disparo al terminar lección. Verificar `flutter analyze` + `flutter test`.
- T2 [S4] Confirmar con evidencia `path:line` si `idUsuario` real fluye desde `UsuarioService.loadSession()` hasta `LessonScreen`/`_enviarAvance`/`_finalizeLesson`. Si ya fluye correctamente, documentar la evidencia sin cambiar código; si hay un hueco, corregirlo.
- T3 [S5] Prueba end-to-end en el dispositivo Android conectado (`25080RABDG`): instalar el APK, loguear un usuario real, jugar una lección completa, y verificar que se crean filas en `leccion_palabras` con `sincronizado=0` y que luego la cola las sube (`sincronizado=1`, `fecha_sync` seteada).

## Evidencia T1/T2

- T1 (revisión exhaustiva previa al commit): confirmado que `_syncTabla` envuelve cada tabla y cada fila en su propio `try/catch` (`sync_progreso_service.dart`), por lo que la llamada es segura incluso si Supabase no está inicializado. `flutter analyze` (0 errores nuevos, 98 issues preexistentes sin relación) y `flutter test` (15/15) pasan con el cambio. Se detectó una inconsistencia de diseño: `main.dart:37` solo dispara `sync()` si Supabase conectó (`if (connected)`), pero la llamada nueva en `lesson_screen.dart` no tenía esa guarda. Decisión del usuario: espejar la guarda. Se agregó `SupabaseService.connected` (bool estático, seteado en `main.dart` cuando `testConnection()` confirma), y `lesson_screen.dart:_finalizeLesson` ahora chequea `if (SupabaseService.connected)` antes de llamar `SyncProgresoService.sync()`. Re-verificado con `flutter analyze` + `flutter test` tras el cambio: mismos resultados (0 errores nuevos, 15/15 tests).

- T1: `lib/main.dart:37` ya disparaba `SyncProgresoService.sync()` al abrir la app (rama `useSupabase`). Agregado disparo equivalente en `lib/screens/lesson_screen.dart` `_finalizeLesson()`, dentro del bloque `if (widget.idUsuario != null && widget.idUsuario != 0)`, fire-and-forget (sin `await`), tras `completarLeccion`/`borrarEstadoLeccion`. `SyncProgresoService._syncTabla` ya atrapa cualquier excepción (incluido Supabase no inicializado) en su propio `try/catch`, por lo que es seguro invocarlo sin guardas extra.
- T2: confirmado que `idUsuario` real SÍ fluía correctamente, sin cambio de código:
  - `lib/screens/category_screen.dart:45` → `UsuarioService.loadSession()` obtiene la sesión real.
  - `lib/screens/category_screen.dart:47` → `_idUsuario = u.idUsuario ?? 0`.
  - `lib/screens/category_screen.dart:144` → `idUsuario: _idUsuario > 0 ? _idUsuario : null` pasado a `LessonScreen`.
  - `lib/screens/lesson_screen.dart:194,208,228,231,244` → `widget.idUsuario` usado consistentemente en `_enviarAvance`/`_finalizeLesson`.

## Log

- L1: Usuario (verbatim): "vamos a reiniciar el desarrollo de esta app. Vamos a comenzar por crear la APK con el estado actual de la aplicación(igualmente en la ruta C:\data\data\apk); luego, activa la app web (en modo local) para establecer las actividades que estan pendientes por realizar"
- L2: El Gentleman generó el APK (`C:\data\data\apk\ubenplay-release-20261219-1238.apk`), levantó `ubenplay_admin` local (http://localhost:9999) y presentó los pendientes de `PROJECT_STATUS.md` y `odd/tasks/rename-lingo-to-ubenplay.md`.
- L3: Usuario eligió (ask_user_choice): "Cerrar la integración de sync" (Cablear `SyncProgresoService.sync()` + verificar `idUsuario` real + prueba end-to-end en el APK).
