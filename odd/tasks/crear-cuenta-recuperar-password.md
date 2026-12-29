# Crear cuenta y recuperar contraseña (ubenplay_admin)

Agregar "Crear cuenta" (signup) y "Olvidé mi contraseña" (flujo de 2 pasos:
código por mail + reset) al panel admin (`User`, tabla `users`), replicando
el comportamiento del flujo de auth de Eco pero adaptado a esta stack
(Flask + Flask-Login + SQLAlchemy, sin Supabase, sin Alembic/Flask-Migrate).

## Specs

- S1. Ruta + template de registro de usuario (crear_cuenta): email único,
  password con confirmación, nombre y apellido. Rechazar email duplicado
  con mensaje claro sin crear el registro.
- S2. Nueva tabla/columna para código de recuperación: user_id, código,
  fecha de expiración, estado usado/no usado.
- S3. Ruta "olvidé mi contraseña": recibe email, genera código, lo persiste
  con expiración, lo envía con email_service.py. Responde igual exista o
  no el email (no filtrar si un correo está registrado).
- S4. Ruta "restablecer contraseña": recibe código + nueva contraseña,
  valida vigencia y que no haya sido usado, actualiza el hash de password
  del User, marca el código como usado.
- S5. Templates HTML siguiendo el estilo visual ya existente en
  ubenplay_admin (reusar su CSS/layout actual — `templates/login.html` +
  `static/login_assets/styles.css` + `static/css/tokens.css` —, no inventar
  un estilo nuevo ni copiar el de Eco).
- S6. No agregar ninguna dependencia de Supabase; todo sobre
  SQLAlchemy/Flask-Login existente (tampoco Alembic: este proyecto migra
  columnas nuevas a mano, con una función `ensure_*_column()` estilo
  `auth.ensure_id_rol_column`, llamada antes de `db.create_all()`/queries).
- S7. (decisión L2) Al crear la cuenta exitosamente se envía un mail de
  bienvenida simple vía `email_service.py`. Si falla el envío, la cuenta
  queda creada igual (mismo patrón de no-bloqueo que
  `enviar_correo_codigo`/`enviar_correo_autorizacion`: se captura la
  excepción y se informa por flash, no se revierte el alta).
- S8. (decisión L3) Tras crear la cuenta NO se hace auto-login: se
  redirige a `/login` con un flash de éxito para que ingrese manualmente.
- S9. El campo de login (`username`) de las cuentas creadas por signup es
  el email ingresado (el formulario de signup no pide username aparte).
  La unicidad de `User.correo` se valida a nivel aplicación (como ya hace
  `auth.create_user` con `Usuario.correo` para profesores), no se agrega
  constraint `UNIQUE` a nivel de columna existente.
- S10. El modelo `User` no tiene campo `apellido` hoy (solo `name`); se
  agrega una columna nueva `apellido` a la tabla `users` vía migración
  manual (mismo patrón que `ensure_id_rol_column`), sin tocar
  `username`/`password`/`role` existentes.
- S11. El código de recuperación sigue la convención ya usada en este
  proyecto para códigos de un solo uso (`routes_usuarios._generar_codigo`:
  alfanumérico de 6 caracteres sin 0/O/1/I, guardado como hash con
  `generate_password_hash`/`check_password_hash`, nunca en texto plano),
  con expiración de 30 minutos.

## Tasks

- [x] T1 (S2,S6,S10) — Modelo `PasswordResetCode` (tabla
      `password_reset_codes`: id, user_id FK users.id, codigo_hash,
      fecha_creacion, fecha_expiracion, usado) en models.py. Columna
      `apellido` en `User` + `ensure_apellido_column()` en auth.py,
      invocada en app.py junto a `ensure_id_rol_column()`. Setup de tests
      (pytest + Flask test client, `tests/conftest.py` con app/BD
      temporales) ya que el proyecto no tiene suite previa. Route:
      ninguna (solo modelos/migración/tests harness). Commit: 2f4752a.
- [x] T2 (S1,S7,S8,S9) — Ruta `GET/POST /crear-cuenta` en routes.py +
      `templates/crear_cuenta.html` (estilo `login.html`) + helper en
      auth.py para crear el `User` (valida email único, passwords
      coinciden, hashea password, agrega `apellido`) + mail de bienvenida
      en email_service.py (`enviar_correo_bienvenida`) + link "Crear
      cuenta" en `templates/login.html`. Commit: _ver siguiente commit_.
- [ ] T3 (S3,S5,S6,S11) — Ruta `GET/POST /olvide-password` en routes.py +
      `templates/olvide_password.html` + `enviar_correo_recuperacion` en
      email_service.py. Respuesta idéntica exista o no el email. Link
      "Olvidé mi contraseña" en `templates/login.html`. Commit:
      _pendiente_.
- [ ] T4 (S4,S5,S6,S11) — Ruta `GET/POST /restablecer-password` en
      routes.py + `templates/restablecer_password.html`: valida código
      (existe, no usado, no expirado), confirma password nueva, actualiza
      hash del `User`, marca código usado. Commit: _pendiente_.

## Log

- L1. Pedido original del usuario (verbatim):

  > Necesito que implementes "Crear cuenta" y "Olvidé mi contraseña" en este
  > proyecto, replicando el comportamiento y la experiencia de usuario de un
  > flujo ya existente en otro proyecto (Eco C:\data\data\eco), pero
  > adaptado a esta stack.
  >
  > ## Contexto de referencia (proyecto Eco)
  > Eco tiene una pantalla de auth con 5 estados: signin, signup, forgot,
  > reset, confirm.
  > - "Crear cuenta" (signup): formulario con email, password, nombre,
  >   apellido (y en Eco también rango de edad/género, que acá NO aplican,
  >   son de otro dominio). Al enviarse, crea el usuario y dispara
  >   confirmación/bienvenida por mail.
  > - "Olvidé mi contraseña" es un flujo de DOS pasos, no el reset-link
  >   clásico:
  >   1. Pantalla "forgot": el usuario ingresa su email. El sistema genera
  >      un código y lo envía por correo (en Eco esto lo hace un servicio
  >      externo; acá tenemos que usar nuestro email_service.py propio).
  >   2. Pantalla "reset": el usuario ingresa el código recibido + nueva
  >      contraseña (con confirmación). Se valida el código
  >      (vigencia/expiración, uso único) y si es correcto se actualiza la
  >      contraseña.
  > - Mensajes de error/éxito inline en el propio formulario (sin
  >   redirecciones silenciosas), estado "busy" mientras se procesa, y
  >   texto en español neutro.
  >
  > ## Specs a implementar en ubenplay_admin
  > S1-S6 (ver sección Specs arriba, copiadas tal cual).
  >
  > ## Antes de escribir código
  > Revisá primero routes_usuarios.py y models.py por si ya existe algo
  > parcial de registro o recuperación, para no duplicar. Seguí el flujo de
  > trabajo ODD del proyecto: documento de tareas, test-first donde
  > aplique, commits por unidad de trabajo.

- L2. Decisión del usuario (ask_user_question): sí enviar mail de
  bienvenida tras crear la cuenta (no bloqueante si falla el envío).
- L3. Decisión del usuario (ask_user_question): tras crear la cuenta, NO
  auto-login; redirigir a `/login` con flash de éxito.
- L4. Revisión previa (sin duplicados encontrados): `routes_usuarios.py` y
  `models.py` solo tienen código/recuperación para `Usuario` (estudiantes
  de la APK, tabla `usuarios`, dominio distinto) vía
  `RegistroUsuario`/`Usuario.codigo_hash`/`Usuario.codigo_expiracion` y
  `routes_usuarios_api.py` (`/api/usuarios/registro`); nada existente para
  `User` (admin, tabla `users`). No hay rutas ni strings `signup`,
  `crear_cuenta`, `forgot`, `olvide`, `reset_password` ni `recuperar` en
  el proyecto fuera de lo ya citado.
