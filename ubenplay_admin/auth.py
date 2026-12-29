"""Autenticación y gestión de usuarios"""
import random
from datetime import datetime, timedelta

import email_service
from database import db
from models import User
from flask_login import login_user, logout_user, login_required, current_user

_CODIGO_RECUPERACION_MINUTOS = 30


def _generar_codigo_recuperacion():
    """Codigo alfanumerico de 6 caracteres (sin 0/O ni 1/I), misma
    convencion que routes_usuarios._generar_codigo (S11). Duplicado aca
    (no importado) para evitar un import circular con routes_usuarios,
    que importa `app`.
    """
    alfabeto = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
    return ''.join(random.choice(alfabeto) for _ in range(6))


def init_auth():
    """Crear usuario root por defecto si no existe"""
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', role='root', name='Administrador')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("[OK] Usuario root creado: admin / admin123")


def ensure_id_rol_column():
    """Agrega la columna id_rol a 'users' si falta. Debe correr ANTES de
    cualquier query sobre User (incluido init_auth): la tabla 'users' ya
    existia antes de este cambio, asi que db.create_all() no la altera, y
    el modelo SQLAlchemy ya declara id_rol en el SELECT * implicito.
    """
    from sqlalchemy import inspect, text
    inspector = inspect(db.engine)
    columnas = [c['name'] for c in inspector.get_columns('users')]
    if 'id_rol' not in columnas:
        db.session.execute(text('ALTER TABLE users ADD COLUMN id_rol INTEGER'))
        db.session.commit()


def ensure_apellido_column():
    """Agrega la columna 'apellido' a 'users' si falta (misma logica que
    ensure_id_rol_column: la tabla ya existia antes de este cambio, asi que
    db.create_all() no la altera). Debe correr ANTES de cualquier query
    sobre User.
    """
    from sqlalchemy import inspect, text
    inspector = inspect(db.engine)
    columnas = [c['name'] for c in inspector.get_columns('users')]
    if 'apellido' not in columnas:
        db.session.execute(text('ALTER TABLE users ADD COLUMN apellido VARCHAR(100)'))
        db.session.commit()


# Mapeo del campo legado User.role (string libre) al nuevo id_rol (FK a la
# tabla rol). Se usa tanto para migrar usuarios existentes como al crear uno
# nuevo. Roles sin mapeo (ej. 'user') quedan sin id_rol -> sin menu (fail-closed).
_ROLE_TO_ID_ROL = {'root': 1, 'profesor': 3}


def init_menu():
    """Crea el catalogo de roles y el arbol de menu si no existen (idempotente).
    Migra el admin y los profesores existentes a su id_rol correspondiente.
    Debe llamarse DESPUES de init_auth() (necesita que el admin ya exista) y
    DESPUES de ensure_id_rol_column().
    """
    from models import Rol, ManageMenu, RolMenu, User

    if not Rol.query.first():
        db.session.add_all([
            Rol(id_rol=1, nombre_rol='Administrador'),
            Rol(id_rol=2, nombre_rol='coordinador'),
            Rol(id_rol=3, nombre_rol='Profesor'),
            Rol(id_rol=4, nombre_rol='Estidiante'),
        ])
        db.session.commit()

    if not ManageMenu.query.first():
        items = [
            (1, 'Datos', None, None, 1),
            (2, 'Configuración', None, None, 1),
            (3, 'Credenciales', None, None, 1),
            (4, 'Importar', 'Importar información para el funcionamiento de app', 1, 2),
            (5, 'Palabras', 'Interfaz de consulta: palabras', 1, 2),
            (6, 'Oraciones', 'Interfaz de consulta: oraciones', 1, 2),
            (7, 'Activar Lecciones', 'Interfaz para activar las lecciones', 2, 2),
            (8, 'Dashboard', 'Estadísticas de información cargada', 2, 2),
            (9, 'Usuarios', 'Crear usuarios', 3, 2),
            (10, 'Estudiantes', 'Gestión de información de usuarios', 3, 2),
        ]
        for id_, texto, desc, padre, nivel in items:
            db.session.add(ManageMenu(id=id_, texto_menu=texto, descripcion=desc,
                                       codigo_padre=padre, nivel=nivel))
        db.session.commit()

    if not RolMenu.query.first():
        # Administrador: todo el menu.
        filas = [RolMenu(id_rol=1, id_menu=i) for i in range(1, 11)]
        # Profesor: mismo menu que ve hoy un no-root (todo salvo Usuarios/Estudiantes,
        # que hoy estan detras de `current_user.is_root`). Evita que migrar a menu
        # dinamico le quite acceso a profesores que ya usan el panel.
        filas += [RolMenu(id_rol=3, id_menu=i) for i in (1, 2, 4, 5, 6, 7, 8)]
        db.session.add_all(filas)
        db.session.commit()

    # Migrar cualquier usuario existente (admin incluido) que todavia no
    # tenga id_rol, usando su 'role' string legado.
    for u in User.query.filter_by(id_rol=None).all():
        if u.role in _ROLE_TO_ID_ROL:
            u.id_rol = _ROLE_TO_ID_ROL[u.role]
    db.session.commit()


def create_user(username, password, role='profesor', name='', correo=''):
    """Crear nuevo usuario. Si es profesor, crea también el espejo en 'usuarios' (persona)."""
    from models import User, Usuario
    if User.query.filter_by(username=username).first():
        return False, "El usuario ya existe"

    correo = (correo or '').strip()

    # Espejo en 'usuarios' (universo de personas): obligatorio para profesores.
    usuario_id = None
    if role == 'profesor':
        if not correo:
            return False, "El correo es obligatorio para crear un profesor (se usa en 'usuarios')"
        if Usuario.query.filter_by(correo=correo).first():
            return False, f"Ya existe un registro en 'usuarios' con el correo {correo}"
        persona = Usuario(
            nombre=name or '', correo=correo, tipo_usuario='profesor',
            nivel_acceso=2, estado=1, lopdp=1, id_suscripcion='0',
        )
        db.session.add(persona)
        db.session.flush()  # asigna persona.id_usuario
        usuario_id = persona.id_usuario

    user = User(username=username, role=role, name=name,
                correo=correo or None, id_usuario=usuario_id,
                id_rol=_ROLE_TO_ID_ROL.get(role))
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    # Sincronizar el espejo del profesor a Supabase (para que la APK lo vea)
    if usuario_id:
        try:
            from activacion import sync_usuario_to_supabase
            sync_usuario_to_supabase(usuario_id)
        except Exception:
            pass

    return True, f"Usuario {username} creado"


def authenticate(username, password):
    """Validar credenciales"""
    user = User.query.filter_by(username=username).first()
    if user and user.check_password(password):
        login_user(user)
        return True, None
    return False, "Usuario o contraseña incorrectos"


def signup_user(email, password, password_confirm, nombre, apellido):
    """Auto-registro desde /crear-cuenta (S1/S9/S10).

    El email ingresado es tambien el 'username' de login (el formulario no
    pide un username aparte). La unicidad del email se valida a nivel
    aplicacion contra User.correo/username, igual que create_user() ya hace
    con Usuario.correo para profesores (no hay UNIQUE a nivel de columna).
    Devuelve (ok: bool, error: str|None).
    """
    email = (email or '').strip().lower()
    nombre = (nombre or '').strip()
    apellido = (apellido or '').strip()

    if not email or '@' not in email:
        return False, "Ingresa un correo electrónico válido"
    if not nombre or not apellido:
        return False, "Nombre y apellido son obligatorios"
    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    if password != password_confirm:
        return False, "Las contraseñas no coinciden"
    if User.query.filter((User.username == email) | (User.correo == email)).first():
        return False, "Ya existe una cuenta registrada con ese correo"

    user = User(username=email, role='user', name=nombre, apellido=apellido, correo=email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return True, None


def request_password_reset(email):
    """Paso 1 de 'olvide mi contrasena' (S3): genera y envia un codigo si
    el email corresponde a un User existente. Nunca revela si el email
    existe o no: si no hay match, no hace nada y no lanza excepcion; el
    llamador (la ruta) debe mostrar siempre el mismo mensaje.
    """
    from models import PasswordResetCode

    email = (email or '').strip().lower()
    if not email:
        return

    user = User.query.filter((User.username == email) | (User.correo == email)).first()
    if not user:
        return

    codigo = _generar_codigo_recuperacion()
    prc = PasswordResetCode(
        user_id=user.id,
        fecha_expiracion=datetime.utcnow() + timedelta(minutes=_CODIGO_RECUPERACION_MINUTOS),
    )
    prc.set_codigo(codigo)
    db.session.add(prc)
    db.session.commit()

    try:
        email_service.enviar_correo_recuperacion(user, codigo)
    except Exception:
        pass  # no revela nada al llamador; el codigo ya quedo persistido


def reset_password(codigo, password, password_confirm):
    """Paso 2 de 'olvide mi contrasena' (S4): valida el codigo (existe, no
    usado, no vencido) y si es correcto actualiza el hash de password del
    User y marca el codigo como usado. El mensaje de error es generico
    ('codigo invalido o vencido') y no distingue codigo inexistente de
    vencido o ya usado, para no dar pistas (mismo espiritu anti-enumeracion
    que request_password_reset).
    """
    from models import PasswordResetCode

    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    if password != password_confirm:
        return False, "Las contraseñas no coinciden"

    candidatos = PasswordResetCode.query.filter(
        PasswordResetCode.usado.is_(False),
        PasswordResetCode.fecha_expiracion > datetime.utcnow(),
    ).all()
    prc = next((c for c in candidatos if c.check_codigo(codigo)), None)
    if prc is None:
        return False, "Código inválido o vencido"

    user = User.query.get(prc.user_id)
    user.set_password(password)
    prc.usado = True
    db.session.commit()
    return True, None
