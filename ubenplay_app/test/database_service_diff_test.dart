import 'package:flutter_test/flutter_test.dart';
import 'package:ubenplay_app/models/vocabulary_noun.dart';
import 'package:ubenplay_app/services/database_service.dart';

VocabularyNoun _n(String code) => VocabularyNoun(wordId: 1, spanish: 'x', german: 'y', imageCode: code);

void main() {
  group('DatabaseService.diffNewNouns (carga diferencial)', () {
    test('devuelve solo las palabras cuyo imageCode no existe localmente', () {
      final existing = {'0010000001', '0010000002'};
      final remote = [_n('0010000001'), _n('0010000002'), _n('0010000003')];

      final result = DatabaseService.diffNewNouns(existing, remote);

      expect(result.length, 1);
      expect(result.single.imageCode, '0010000003');
    });

    test('si no hay nada local, todas las remotas son nuevas', () {
      final remote = [_n('a'), _n('b')];
      final result = DatabaseService.diffNewNouns({}, remote);
      expect(result.length, 2);
    });

    test('si todo ya existe local, no hay nada que sincronizar (diff vacío)', () {
      final existing = {'a', 'b'};
      final remote = [_n('a'), _n('b')];
      final result = DatabaseService.diffNewNouns(existing, remote);
      expect(result, isEmpty);
    });
  });

  group('DatabaseService.diffNewById (lecciones/temáticas, carga diferencial)', () {
    test('ejemplo de la directriz: 50 locales, 60 remotas -> sincroniza solo la diferencia', () {
      final existing = {for (var i = 1; i <= 50; i++) i};
      final remote = [for (var i = 1; i <= 60; i++) {'id_leccion': i}];

      final result = DatabaseService.diffNewById(existing, remote, (r) => r['id_leccion'] as int);

      expect(result.length, 10);
      expect(result.map((r) => r['id_leccion']), containsAll([51, 52, 53, 54, 55, 56, 57, 58, 59, 60]));
    });

    test('sin nada local, todo es nuevo', () {
      final remote = [
        {'id_tematica': 1},
        {'id_tematica': 2},
      ];
      final result = DatabaseService.diffNewById({}, remote, (r) => r['id_tematica'] as int);
      expect(result.length, 2);
    });

    test('todo ya sincronizado -> diff vacío', () {
      final existing = {1, 2};
      final remote = [
        {'id_tematica': 1},
        {'id_tematica': 2},
      ];
      final result = DatabaseService.diffNewById(existing, remote, (r) => r['id_tematica'] as int);
      expect(result, isEmpty);
    });
  });
}
