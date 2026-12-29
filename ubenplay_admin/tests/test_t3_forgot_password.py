"""T3 (S3, S5, S6, S11): "olvidé mi contraseña" — paso 1 (genera y envía código).

RED antes de tocar auth.py/routes.py/email_service.py: `request_password_reset`
todavía no existe y la ruta /olvide-password todavía no responde.
"""
from datetime import datetime

import pytest


def test_request_password_reset_creates_code_for_existing_user(app, db_session, monkeypatch):
    from auth import signup_user, request_password_reset
    from models import User, PasswordResetCode

    signup_user(email="existe@example.com", password="clave12345",
                password_confirm="clave12345", nombre="A", apellido="B")

    enviados = []
    monkeypatch.setattr(
        "email_service.enviar_correo_recuperacion",
        lambda user, codigo: enviados.append((user.correo, codigo)),
    )

    request_password_reset("existe@example.com")

    u = User.query.filter_by(username="existe@example.com").first()
    codigos = PasswordResetCode.query.filter_by(user_id=u.id).all()
    assert len(codigos) == 1
    assert codigos[0].usado is False
    assert codigos[0].fecha_expiracion > datetime.utcnow()
    assert len(enviados) == 1
    assert enviados[0][0] == "existe@example.com"
    # el codigo nunca se guarda en texto plano
    assert codigos[0].check_codigo(enviados[0][1]) is True


def test_request_password_reset_silent_for_unknown_email(app, db_session, monkeypatch):
    from auth import request_password_reset
    from models import PasswordResetCode

    enviados = []
    monkeypatch.setattr(
        "email_service.enviar_correo_recuperacion",
        lambda user, codigo: enviados.append(user),
    )

    # No debe lanzar excepcion ni filtrar si el email existe o no.
    request_password_reset("noexiste@example.com")

    assert enviados == []
    assert PasswordResetCode.query.count() == 0


def test_olvide_password_route_responds_same_message_known_and_unknown_email(client, monkeypatch):
    monkeypatch.setattr("email_service.enviar_correo_recuperacion", lambda user, codigo: None)

    client.post("/crear-cuenta", data={
        "email": "conocido@example.com", "password": "clave12345",
        "password_confirm": "clave12345", "nombre": "A", "apellido": "B",
    })

    r_conocido = client.post("/olvide-password", data={"email": "conocido@example.com"})
    r_desconocido = client.post("/olvide-password", data={"email": "noexiste2@example.com"})

    assert r_conocido.status_code == r_desconocido.status_code == 200
    body_conocido = r_conocido.get_data(as_text=True)
    body_desconocido = r_desconocido.get_data(as_text=True)
    assert body_conocido == body_desconocido
