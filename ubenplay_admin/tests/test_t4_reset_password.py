"""T4 (S4, S5, S6, S11): restablecer contraseña — paso 2 (código + password nueva).

RED antes de tocar auth.py/routes.py: `reset_password` todavía no existe y la
ruta /restablecer-password todavía no responde.
"""
from datetime import datetime, timedelta


def _crear_codigo(db_session, email, codigo, vencido=False, usado=False):
    from auth import signup_user
    from models import User, PasswordResetCode

    signup_user(email=email, password="claveVieja123", password_confirm="claveVieja123",
                nombre="A", apellido="B")
    user = User.query.filter_by(username=email).first()
    prc = PasswordResetCode(user_id=user.id, usado=usado)
    prc.set_codigo(codigo)
    prc.fecha_expiracion = datetime.utcnow() + (timedelta(minutes=-5) if vencido else timedelta(minutes=30))
    db_session.add(prc)
    db_session.commit()
    return user, prc


def test_reset_password_with_valid_code_updates_password(app, db_session):
    from auth import reset_password
    from models import User

    user, _ = _crear_codigo(db_session, "reset1@example.com", "AB2345")

    ok, error = reset_password("AB2345", "claveNueva123", "claveNueva123")

    assert ok is True
    assert error is None
    fetched = User.query.filter_by(username="reset1@example.com").first()
    assert fetched.check_password("claveNueva123") is True
    assert fetched.check_password("claveVieja123") is False


def test_reset_password_marks_code_as_used(app, db_session):
    from auth import reset_password
    from models import PasswordResetCode

    _, prc = _crear_codigo(db_session, "reset2@example.com", "CD6789")
    reset_password("CD6789", "claveNueva123", "claveNueva123")

    fetched = PasswordResetCode.query.get(prc.id)
    assert fetched.usado is True


def test_reset_password_rejects_unknown_code_without_changing_any_password(app, db_session):
    from auth import reset_password
    from models import User

    user, _ = _crear_codigo(db_session, "reset3@example.com", "EF2345")

    ok, error = reset_password("ZZ9999", "claveNueva123", "claveNueva123")

    assert ok is False
    assert error
    fetched = User.query.filter_by(username="reset3@example.com").first()
    assert fetched.check_password("claveVieja123") is True


def test_reset_password_rejects_expired_code(app, db_session):
    from auth import reset_password
    from models import User

    user, _ = _crear_codigo(db_session, "reset4@example.com", "GH2345", vencido=True)

    ok, error = reset_password("GH2345", "claveNueva123", "claveNueva123")

    assert ok is False
    assert error
    fetched = User.query.filter_by(username="reset4@example.com").first()
    assert fetched.check_password("claveVieja123") is True


def test_reset_password_rejects_already_used_code(app, db_session):
    from auth import reset_password
    from models import User

    user, _ = _crear_codigo(db_session, "reset5@example.com", "JK2345", usado=True)

    ok, error = reset_password("JK2345", "claveNueva123", "claveNueva123")

    assert ok is False
    assert error
    fetched = User.query.filter_by(username="reset5@example.com").first()
    assert fetched.check_password("claveVieja123") is True


def test_reset_password_rejects_mismatched_confirmation(app, db_session):
    from auth import reset_password

    _crear_codigo(db_session, "reset6@example.com", "LM2345")

    ok, error = reset_password("LM2345", "claveNueva123", "otraCosa456")

    assert ok is False
    assert error


def test_restablecer_password_route_valid_code_redirects_to_login(client, db_session):
    _crear_codigo(db_session, "reset7@example.com", "NP2345")

    resp = client.post("/restablecer-password", data={
        "codigo": "NP2345", "password": "claveNueva123", "password_confirm": "claveNueva123",
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert "login" in resp.request.path


def test_restablecer_password_route_invalid_code_rerenders_same_page_with_error(client):
    resp = client.post("/restablecer-password", data={
        "codigo": "NOEXISTE", "password": "claveNueva123", "password_confirm": "claveNueva123",
    })

    assert resp.status_code == 200
    body = resp.get_data(as_text=True).lower()
    assert "inv" in body or "expir" in body or "c\u00f3digo" in body or "codigo" in body
