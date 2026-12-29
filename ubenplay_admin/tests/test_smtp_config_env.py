"""Bug: _smtp_config() solo leía SMTP_* de un archivo .env en disco, nunca de
os.environ. En PaaS (DigitalOcean App Platform, Render, Heroku, etc.) las
variables se inyectan como variables de entorno reales del proceso, sin
desplegar ningún archivo .env — así que en producción siempre caía en los
valores por defecto hardcodeados (password vacío) y el envío de mail fallaba
en silencio para TODO el sistema (bienvenida, código de activación LOPDP,
recuperación de contraseña), no solo para el flujo nuevo.

RED: os.environ debe tener prioridad sobre el archivo .env; hoy no la tiene.
"""


def test_smtp_config_prefers_os_environ_over_env_file(monkeypatch):
    from email_service import _smtp_config

    monkeypatch.setenv('SMTP_HOST', 'smtp.ejemplo.com')
    monkeypatch.setenv('SMTP_PORT', '2525')
    monkeypatch.setenv('SMTP_USER', 'administracion@exxasoft.com')
    monkeypatch.setenv('SMTP_PASSWORD', 'clave secreta de app')
    monkeypatch.setenv('SMTP_FROM', 'administracion@exxasoft.com')

    cfg = _smtp_config()

    assert cfg['host'] == 'smtp.ejemplo.com'
    assert cfg['port'] == 2525
    assert cfg['user'] == 'administracion@exxasoft.com'
    assert cfg['password'] == 'clavesecretadeapp'  # se le sacan los espacios
    assert cfg['from'] == 'administracion@exxasoft.com'


def test_smtp_config_falls_back_to_defaults_without_env_or_file(monkeypatch):
    from email_service import _smtp_config

    for k in ('SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_FROM'):
        monkeypatch.delenv(k, raising=False)
    # Simula un despliegue sin archivo .env en disco (PaaS tipico).
    monkeypatch.setattr('email_service._BASE', '/ruta/que/no/existe')

    cfg = _smtp_config()

    assert cfg['host'] == 'smtp.gmail.com'
    assert cfg['port'] == 587
