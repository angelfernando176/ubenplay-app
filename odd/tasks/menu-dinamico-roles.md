# Menu dinamico por rol (ubenplay_admin)

Reemplazar el nav estatico de templates/base.html por un menu construido en
tiempo de ejecucion a partir de tablas de roles/menu, sin fusionar la tabla
`usuarios` (app movil) con `users` (panel admin).

## Specs

- S1. Crear tabla `manage_menu` con esta estructura exacta (ver imagen del
  usuario): columnas `id`, `texto_menu`, `descripcion`, `codigo_padre`,
  `nivel`. Datos semilla exactos (10 filas):
  | id | texto_menu | descripcion | codigo_padre | nivel |
  |---|---|---|---|---|
  | 1 | Datos | (vacio) | null | 1 |
  | 2 | Configuracion | (vacio) | null | 1 |
  | 3 | Credenciales | (vacio) | null | 1 |
  | 4 | Importar | Importar informacion para el funcionamiento de app | 1 | 2 |
  | 5 | Palabras | Interfaz de consulta: palabras | 1 | 2 |
  | 6 | Oraciones | Interfaz de consulta: oraciones | 1 | 2 |
  | 7 | Activar Lecciones | Interfaz para activar las lecciones | 2 | 2 |
  | 8 | Dashboard | Estadisticas de informacion cargada | 2 | 2 |
  | 9 | Usuarios | Crear usuarios | 3 | 2 |
  | 10 | Estudiantes | Gestion de informacion de usuarios | 3 | 2 |
- S2. Crear tabla `ROL` (`id_rol`, `Nombre rol`) con 4 filas semilla exactas:
  1=Administrador, 2=coordinador, 3=Profesor, 4=Estidiante (catalogo
  completo; por ahora solo Administrador tiene menu real asignado, segun
  decision del usuario en L3).
- S3. Crear tabla `ROL_MENU` (`id_rol`, `id_menu`) con 10 filas semilla
  exactas: id_rol=1 asociado a id_menu 1..10 (igual que la imagen del
  usuario). No crear filas para coordinador/Profesor/Estudiante todavia
  (decision L3: "Solo preparar el catalogo").
- S4. El menu visible en templates/base.html (nav) debe construirse de
  manera dinamica al ingresar al sistema, leyendo manage_menu + ROL_MENU
  filtrado por el rol del usuario logueado, agrupando nivel 1 (menu padre)
  y nivel 2 (submenu) por codigo_padre, en vez del nav hardcodeado actual
  (Dashboard/Importar/Palabras/Oraciones/Activar lecciones/Usuarios/
  Estudiantes).
- S5. Mapeo visual pedido por el usuario (imagen de la estructura final):
  Datos > Importar/Palabras/Oraciones; Configuracion > Activar
  Lecciones/Dashboard; Credenciales > Usuarios/Estudiantes.
- S6. NO fusionar `usuarios` (app movil, login por correo+codigo OTP) y
  `users` (panel admin, login por username+password) en una sola tabla:
  decision explicita del usuario (L4) tras advertir el riesgo de
  seguridad (password hashes de admins en la misma tabla que sincroniza a
  Supabase via endpoints publicos) e incompatibilidad de mecanismos de
  login.
- S7. En su lugar, agregar la columna `id_rol` (FK a `rol.id_rol`) a la
  tabla `users` existente, SIN tocar `username`, `password`, ni el campo
  `role` (string) actual, para no romper el login existente (decision L5,
  opcion "add_id_rol").
- S8. Migrar el usuario admin existente (`role='root'`) para que tenga
  `id_rol=1` (Administrador), de modo que el menu dinamico le siga
  mostrando todo lo que ve hoy.
- S9. No se crea autenticacion nueva para coordinador/Profesor/Estudiante
  en el panel web; eso queda fuera de alcance (L3).

## Tasks

- [x] T1 (S1,S2,S3) — Modelos `Rol`, `ManageMenu`, `RolMenu` en models.py +
      `init_menu()` (seed idempotente) en auth.py. Commit: (pendiente).
- [x] T2 (S7,S8) — `id_rol` agregado a `User` (models.py); migracion
      in-place via `ensure_id_rol_column()` (ALTER TABLE, corre ANTES de
      `init_auth()` porque el modelo ya declara la columna); admin
      migrado a id_rol=1. Commit: (pendiente).
- [x] T3 (S4,S5) — `menu.py::build_menu_tree(id_rol)` + context processor
      `inject_menu_tree` en app.py + nav dinamico con dropdown CSS
      (hover) en templates/base.html. Commit: (pendiente).
- [x] T4 — Verificado con servidor real (cookie de sesion firmada real,
      no solo test client): nav del admin muestra Datos/Configuracion/
      Credenciales en orden con sus submenus; cada dropdown individual se
      ve bien (screenshot); las 7 rutas del menu responden 200 y estan
      registradas en el url_map. Commit: (pendiente).

### Bug encontrado y corregido durante T4

`create_user()` no asignaba `id_rol` a los profesores creados DESPUES del
arranque (solo los usuarios ya existentes al iniciar la app se migraban en
`init_menu()`). Un profesor nuevo se quedaba sin menu (regresion real).
Fix: mapeo centralizado `_ROLE_TO_ID_ROL = {'root': 1, 'profesor': 3}` en
auth.py, usado tanto en la migracion de legado como en `create_user()`.
Verificado creando y borrando un usuario de prueba (`prof_test_tmp`) contra
la DB real: antes del fix `id_rol=None` y nav vacio; despues del fix
`id_rol=3` y nav con Datos/Configuracion (sin Credenciales), igual que el
comportamiento legado de un profesor no-root.

## Log

- L1 (usuario, verbatim): "Ahora organiza el menu de la siguiente manera:
  [Image#8] para ello es necesario que crees una tabla llamada: manage_menu
  que tenga la siguiente estructura [Image#9] [Image#10] [Image#11]
  [Image#12]. Solo a manera de aclaracion el menu debe construirse de
  manera dinamica al ingresar al sistema leyendo las tablas indicadas.
  Antes de iniciar, indicame como esta el flujo de informacion de usuarios
  (tanto de app web como de app movil), y si existe alguna otra tabla para
  gestionar el acceso a la app web y app movil"
- L2 (assistant, diagnostico): no existe tabla ROL/ROL_MENU/manage_menu;
  `users.role` es string libre sin tabla de roles; `usuarios` (app movil)
  usa login por correo+codigo OTP, separado de `users` (panel,
  username+password); puente actual = `User.id_usuario` FK a
  `Usuario.id_usuario`.
- L3 (usuario, decision): a la pregunta sobre el rol "Estudiante" en
  ROL_MENU, eligio "Solo preparar el catalogo" (crear los 4 roles, pero
  solo Administrador con menu real asignado por ahora).
- L4 (usuario, pregunta libre): "podemos unificar en una sola tabla
  usuarios y users??" — respondido: no conviene (login incompatible,
  riesgo de seguridad, escala distinta, el puente id_usuario ya cumple el
  proposito).
- L5 (usuario, decision): confirmo "Si, agregar id_rol a users" (no tocar
  username/password/role actuales).
