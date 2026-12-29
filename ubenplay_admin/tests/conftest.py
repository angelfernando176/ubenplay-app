"""Fixtures de pytest para ubenplay_admin.

Aísla la app Flask de la base SQLite real (lingo_nouns.db): fija
LINGO_DB_PATH a un archivo temporal ANTES de importar `app`, porque
app.py crea las tablas y el usuario root al importarse (no solo bajo
`if __name__ == '__main__'`).
"""
import os
import tempfile

import pytest


@pytest.fixture()
def app(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("LINGO_DB_PATH", str(db_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)

    # Import tardío: debe pasar DESPUÉS de fijar las env vars de arriba y
    # solo la primera vez por proceso (el módulo `app` ya habría quedado
    # cacheado en sys.modules si otro test lo importó antes). Cada test
    # que necesite datos limpios debe usar su propia base: por eso el
    # fixture exige que este sea el único punto de importación de `app`.
    import sys
    for mod in ("app", "routes", "routes_crud", "routes_usuarios",
                "routes_usuarios_api", "auth", "models", "database"):
        sys.modules.pop(mod, None)

    import app as app_module
    flask_app = app_module.app
    flask_app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db_session(app):
    from database import db
    with app.app_context():
        yield db.session
