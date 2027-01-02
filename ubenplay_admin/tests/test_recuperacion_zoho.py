"""T: "Olvidé mi contraseña" vía la API REST de Zoho Mail (OAuth2), igual
patrón que la clase ZohoMail de C:/data/data/exxasoft/server/zoho.js
(renovar access_token con refresh_token, POST a
 {mail_domain}/api/accounts/{account_id}/messages con
 Authorization: Zoho-oauthtoken <token>), portado a Python/stdlib.

Reemplaza el proveedor Resend (decisión explícita del usuario): no depende
de SMTP/IMAP, reusa las credenciales de exxasoft.com, sin Resend/DNS nuevo.

Sigue sin tocar enviar_correo_codigo/enviar_correo_autorizacion/
enviar_correo_bienvenida (siguen usando _enviar() vía SMTP, sin cambios).

RED antes de tocar email_service.py: _enviar_via_zoho_api/_zoho_config no
existen todavía, y enviar_correo_recuperacion siempre llama a smtplib.SMTP.
"""
import io
import json
import urllib.error


class _FakeSMTP:
    instances = []

    def __init__(self, host, port):
        self.sent = None
        _FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def sendmail(self, from_, to, msg):
        self.sent = (from_, to, msg)


class _FakeHTTPResponse:
    def __init__(self, body=b'{}'):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._body


def _user(correo='destino@exxasoft.com', name='Admin'):
    class U:
        pass
    u = U()
    u.correo = correo
    u.name = name
    return u


def _set_zoho_env(monkeypatch):
    monkeypatch.setenv('EMAIL_PROVIDER', 'zoho_api')
    monkeypatch.setenv('ZOHO_CLIENT_ID', 'cid')
    monkeypatch.setenv('ZOHO_CLIENT_SECRET', 'csecret')
    monkeypatch.setenv('ZOHO_REFRESH_TOKEN', 'rtoken')
    monkeypatch.setenv('ZOHO_ACCOUNT_ID', 'acc123')
    monkeypatch.setenv('MAIL_FROM', 'administracion@exxasoft.com')


def test_enviar_correo_recuperacion_uses_smtp_by_default(monkeypatch):
    """Previo comportamiento intacto: sin EMAIL_PROVIDER, sigue usando SMTP."""
    import email_service

    monkeypatch.delenv('EMAIL_PROVIDER', raising=False)
    _FakeSMTP.instances.clear()
    monkeypatch.setattr(email_service.smtplib, 'SMTP', _FakeSMTP)

    def _boom(*a, **kw):
        raise AssertionError('no debe llamar a Zoho API si EMAIL_PROVIDER no es zoho_api')
    monkeypatch.setattr(email_service, '_enviar_via_zoho_api', _boom)

    email_service.enviar_correo_recuperacion(_user(), '123456')

    assert len(_FakeSMTP.instances) == 1
    from_, to, msg = _FakeSMTP.instances[0].sent
    assert to == ['destino@exxasoft.com']
    assert 'Content-Type: multipart/mixed' in msg


def test_enviar_correo_recuperacion_uses_zoho_api_when_configured(monkeypatch):
    import email_service

    _set_zoho_env(monkeypatch)

    calls = []

    def _fake_urlopen(req, timeout=None):
        calls.append(req)
        if 'oauth/v2/token' in req.full_url:
            assert req.full_url.startswith('https://accounts.zoho.com/oauth/v2/token?')
            assert 'grant_type=refresh_token' in req.full_url
            assert 'refresh_token=rtoken' in req.full_url
            assert 'client_id=cid' in req.full_url
            assert 'client_secret=csecret' in req.full_url
            return _FakeHTTPResponse(json.dumps({'access_token': 'tok-abc', 'expires_in': 3600}).encode())
        assert req.full_url == 'https://mail.zoho.com/api/accounts/acc123/messages'
        assert req.headers.get('Authorization') == 'Zoho-oauthtoken tok-abc'
        body = json.loads(req.data.decode('utf-8'))
        assert body['fromAddress'] == 'administracion@exxasoft.com'
        assert body['toAddress'] == 'destino@exxasoft.com'
        assert body['mailFormat'] == 'html'
        assert '654321' in body['content']
        return _FakeHTTPResponse(b'{}')

    monkeypatch.setattr(email_service.urllib.request, 'urlopen', _fake_urlopen)

    def _boom(*a, **kw):
        raise AssertionError('no debe usar SMTP cuando EMAIL_PROVIDER=zoho_api')
    monkeypatch.setattr(email_service.smtplib, 'SMTP', _boom)

    email_service.enviar_correo_recuperacion(_user(correo='destino@exxasoft.com'), '654321')

    assert len(calls) == 2


def test_enviar_correo_recuperacion_zoho_api_raises_on_http_error(monkeypatch):
    import email_service

    _set_zoho_env(monkeypatch)

    def _raise(req, timeout=None):
        if 'oauth/v2/token' in req.full_url:
            return _FakeHTTPResponse(json.dumps({'access_token': 'tok-abc', 'expires_in': 3600}).encode())
        raise urllib.error.HTTPError(
            req.full_url, 401, 'Unauthorized', {}, io.BytesIO(b'{"message":"invalid token"}')
        )

    monkeypatch.setattr(email_service.urllib.request, 'urlopen', _raise)

    try:
        email_service.enviar_correo_recuperacion(_user(), '111111')
        assert False, 'debia lanzar'
    except RuntimeError as e:
        assert '401' in str(e)
        assert 'invalid token' in str(e)


def test_enviar_correo_recuperacion_zoho_api_raises_when_token_renewal_fails(monkeypatch):
    import email_service

    _set_zoho_env(monkeypatch)
    monkeypatch.setattr(
        email_service.urllib.request, 'urlopen',
        lambda req, timeout=None: _FakeHTTPResponse(b'{"error":"invalid_client"}'),
    )

    try:
        email_service.enviar_correo_recuperacion(_user(), '111111')
        assert False, 'debia lanzar'
    except RuntimeError as e:
        assert 'invalid_client' in str(e) or 'token' in str(e).lower()


def test_enviar_correo_recuperacion_zoho_api_requires_all_env_vars(monkeypatch):
    import email_service

    monkeypatch.setenv('EMAIL_PROVIDER', 'zoho_api')
    for k in ('ZOHO_CLIENT_ID', 'ZOHO_CLIENT_SECRET', 'ZOHO_REFRESH_TOKEN', 'ZOHO_ACCOUNT_ID'):
        monkeypatch.delenv(k, raising=False)

    try:
        email_service.enviar_correo_recuperacion(_user(), '111111')
        assert False, 'debia lanzar'
    except RuntimeError as e:
        assert 'ZOHO_' in str(e)
