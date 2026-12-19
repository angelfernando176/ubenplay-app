import 'package:flutter_test/flutter_test.dart';
import 'package:ubenplay_app/services/content_sync_service.dart';

void main() {
  group('ContentSyncService.hasNewContent', () {
    test('devuelve false (nunca lanza) si Supabase no fue inicializado', () async {
      // Sin Supabase.initialize() en este entorno de test, acceder a
      // Supabase.instance lanza. hasNewContent() debe atraparlo y devolver
      // false, nunca bloquear ni tirar abajo el caller.
      final result = await ContentSyncService.hasNewContent();
      expect(result, isFalse);
    });
  });
}
