"""T2 (S1, S7, S8, S9): registro de usuario (crear cuenta).

RED antes de tocar auth.py/routes.py/email_service.py: `signup_user` todavía
no existe y la ruta /crear-cuenta todavía no responde.
"""
import pytest


def test_signup_user_creates_user_with_email_as_username(app, db_session):
    from auth import signup_user
    from models import User

    ok, error = signup_user(
        email="nueva@example.com", password="clave12345",
        password_confirm="clave12345", nombre="Noe", apellido="Lito",
    )

    assert ok is True
    assert error is None
    u = User.query.filter_by(username="nueva@example.com").first()
    assert u is not None
    assert u.correo == "nueva@example.com"
    assert u.name == "Noe"
    assert u.apellido == "Lito"
    assert u.role == "user"
    assert u.check_password("clave12345") is True


def test_signup_user_rejects_duplicate_email_without_creating_second_row(app, db_session):
    from auth import signup_user
    from models import User

    signup_user(email="dup@example.com", password="clave12345",
                password_confirm="clave12345", nombre="A", apellido="B")

    ok, error = signup_user(email="dup@example.com", password="otraClave99",
                            password_confirm="otraClave99", nombre="C", apellido="D")

    assert ok is False
    assert error
    assert User.query.filter_by(username="dup@example.com").count() == 1


def test_signup_user_rejects_mismatched_password_confirmation(app, db_session):
    from auth import signup_user
    from models import User

    ok, error = signup_user(email="nomatch@example.com", password="clave12345",
                            password_confirm="otraCosa", nombre="A", apellido="B")

    assert ok is False
    assert error
    assert User.query.filter_by(username="nomatch@example.com").first() is None


def test_crear_cuenta_route_post_success_redirects_to_login_with_flash(client):
    resp = client.post("/crear-cuenta", data={
        "email": "web@example.com", "password": "clave12345",
        "password_confirm": "clave12345", "nombre": "Web", "apellido": "User",
    }, follow_redirects=True)

    assert resp.status_code == 200
    assert "login" in resp.request.path
    body = resp.get_data(as_text=True)
    assert "crear" in body.lower() or "cuenta" in body.lower() or "iniciar sesi\u00f3n" in body.lower()


def test_crear_cuenta_route_duplicate_email_shows_inline_error_same_page(client):
    client.post("/crear-cuenta", data={
        "email": "repetido@example.com", "password": "clave12345",
        "password_confirm": "clave12345", "nombre": "A", "apellido": "B",
    })

    resp = client.post("/crear-cuenta", data={
        "email": "repetido@example.com", "password": "clave12345",
        "password_confirm": "clave12345", "nombre": "A", "apellido": "B",
    })

    assert resp.status_code == 200
    body = resp.get_data(as_text=True).lower()
    assert "ya" in body or "existe" in body or "registrad" in body
