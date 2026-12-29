"""T1 (S2, S6, S10): columna User.apellido + modelo PasswordResetCode.

RED antes de tocar models.py/auth.py/app.py: estos tests fallan hoy porque
`User.apellido` y `PasswordResetCode` todavía no existen.
"""
from datetime import datetime, timedelta


def test_user_model_has_apellido_column(app, db_session):
    from models import User

    u = User(username="ana@example.com", role="user", name="Ana", apellido="Pérez")
    u.set_password("secreta123")
    db_session.add(u)
    db_session.commit()

    fetched = User.query.filter_by(username="ana@example.com").first()
    assert fetched is not None
    assert fetched.apellido == "Pérez"


def test_ensure_apellido_column_is_idempotent(app):
    from auth import ensure_apellido_column

    with app.app_context():
        ensure_apellido_column()
        ensure_apellido_column()  # segunda llamada no debe romper nada


def test_password_reset_code_model_create_and_defaults(app, db_session):
    from models import User, PasswordResetCode

    u = User(username="bruno@example.com", role="user", name="Bruno")
    u.set_password("secreta123")
    db_session.add(u)
    db_session.commit()

    prc = PasswordResetCode(user_id=u.id)
    prc.set_codigo("AB2345")
    prc.fecha_expiracion = datetime.utcnow() + timedelta(minutes=30)
    db_session.add(prc)
    db_session.commit()

    fetched = PasswordResetCode.query.filter_by(user_id=u.id).first()
    assert fetched is not None
    assert fetched.usado in (0, False, None) or fetched.usado == 0
    assert fetched.check_codigo("AB2345") is True
    assert fetched.check_codigo("WRONG1") is False
    assert fetched.fecha_expiracion > datetime.utcnow()
