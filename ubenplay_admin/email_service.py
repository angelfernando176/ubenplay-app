"""Envío de correos (SMTP Gmail) — código de activación y autorización LOPDP."""
import json
import os
import secrets
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

_BASE = os.path.dirname(os.path.abspath(__file__))
SUPABASE_URL = 'https://jtrrqbnxhxxqjcpizjuy.supabase.co'
# Nombre de la Edge Function desplegada en Supabase (se puede cambiar con LOPDP_FUNC)
FUNC_AUTORIZAR = os.environ.get('LOPDP_FUNC', 'smart-api')


def _smtp_config():
    """Lee SMTP_* de variables de entorno del proceso (prioridad, igual que
    DATABASE_URL en app.py) y usa el archivo .env local solo como fallback
    para desarrollo (PaaS como DigitalOcean App Platform/Render/Heroku
    inyectan env vars reales, no un archivo .env en el filesystem: leer
    solo el archivo haria que produccion caiga siempre en los defaults
    hardcodeados, con password vacio, y el envio de mail fallaria en
    silencio)."""
    env = {}
    try:
        with open(os.path.join(_BASE, '.env')) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    if k.startswith('SMTP_'):
                        env[k] = v.strip()
    except FileNotFoundError:
        pass
    for k in ('SMTP_HOST', 'SMTP_PORT', 'SMTP_USER', 'SMTP_PASSWORD', 'SMTP_FROM'):
        if os.environ.get(k):
            env[k] = os.environ[k]
    return {
        'host': env.get('SMTP_HOST', 'smtp.gmail.com'),
        'port': int(env.get('SMTP_PORT', '587')),
        'user': env.get('SMTP_USER', 'a.fernando1468@gmail.com'),
        'password': env.get('SMTP_PASSWORD', '').replace(' ', ''),
        'from': env.get('SMTP_FROM', 'a.fernando1468@gmail.com'),
    }


def generar_token():
    return secrets.token_hex(16)


def link_autorizacion(usuario, token):
    return f'{SUPABASE_URL}/functions/v1/{FUNC_AUTORIZAR}?id={usuario.id_usuario}&token={token}'


def _html_boton_autorizar(link):
    """Botón de autorización compatible con Gmail + URL cruda de respaldo."""
    return (
        f'<table role="presentation" cellspacing="0" cellpadding="0" border="0" '
        f'style="margin:18px 0"><tr><td style="border-radius:8px;background:#58CC02" '
        f'align="center"><a href="{link}" style="display:inline-block;padding:14px 26px;'
        f'color:#ffffff;font-size:16px;font-weight:bold;text-decoration:none">'
        f'AUTORIZAR TRATAMIENTO DE DATOS PERSONALES</a></td></tr></table>'
        f'<p style="font-size:12px;color:#888888;word-break:break-all;margin-top:6px">'
        f'Si el botón no funciona, copia y pega este enlace en tu navegador:<br/>'
        f'<a href="{link}">{link}</a></p>'
    )


# ── PDF de autorización (texto del documento .docx) ──────────────
_PDF_TITULO = 'AUTORIZACIÓN PARA EL TRATAMIENTO DE DATOS PERSONALES'
_PDF_SECCIONES = [
    ('1. Finalidad de este documento',
     'Este documento tiene por objeto informar sobre el tratamiento de datos personales realizado por '
     'CORPORACIÓN PRISMA en relación con el uso de HEPTASOFT y obtener la autorización correspondiente. '
     'La autorización comprende el tratamiento de los datos personales del usuario que realiza el registro '
     'y, cuando corresponda, de los datos del niño, niña o adolescente respecto del cual actúa como representante legal.'),
    ('2. Datos personales tratados',
     'Durante el registro podrán proporcionarse: nombre, apellido, correo electrónico, rango de edad, país; '
     'y en el caso de menores: nombre, apellido, rango de edad y país del niño, niña o adolescente. '
     'Los datos serán tratados únicamente para las finalidades informadas y conforme a la normativa aplicable.'),
    ('3. Finalidades del tratamiento',
     'Funcionamiento de la APP (gestionar el registro, administrar el perfil y permitir el funcionamiento de las '
     'funcionalidades de HEPTASOFT); perfilamiento y personalización; publicidad y comunicaciones; y recordatorios de uso.'),
    ('4. Autorización',
     'Al pulsar el enlace "AUTORIZAR TRATAMIENTO DE DATOS PERSONALES", el titular declara haber leído la información, '
     'tener acceso a la Política de Privacidad, comprender las finalidades y autorizar el tratamiento de los datos '
     'personales para las finalidades indicadas.'),
    ('5. Autorización y finalidades opcionales',
     'En la página de confirmación podrá seleccionar las finalidades opcionales (perfilamiento, publicidad, '
     'recordatorios), que podrán aceptarse o rechazarse de manera independiente.'),
    ('6. Representación legal',
     'Cuando los datos correspondan a un niño, niña o adolescente, la persona que realiza la autorización declara '
     'actuar en calidad de padre, madre o representante legal.'),
    ('7. Retiro de la autorización',
     'La autorización podrá ser retirada mediante los mecanismos habilitados. Correo: a.fernando1468@gmail.com'),
    ('8. Registro de la autorización',
     'Se registrará: identificador de la solicitud, correo electrónico, fecha y hora de envío, de acceso y de '
     'autorización, versión del documento y finalidades autorizadas.'),
    ('9. Confirmación',
     'La autorización se completa mediante la página segura a la que conduce el enlace. La fecha y hora registradas '
     'constituirán parte de la evidencia del proceso de autorización.'),
]


def generar_pdf_autorizacion(usuario):
    """Genera el PDF de autorización LOPDP y devuelve sus bytes."""
    from io import BytesIO
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm)
    styles = getSampleStyleSheet()
    titulo = ParagraphStyle('titulo', parent=styles['Title'], fontSize=13, leading=18, spaceAfter=12)
    cuerpo = ParagraphStyle('cuerpo', parent=styles['BodyText'], fontSize=9.5, leading=13, spaceAfter=8)

    elementos = [Paragraph(_PDF_TITULO, titulo)]
    elementos.append(Paragraph(
        f'Aplicación: HEPTASOFT<br/>Responsable del tratamiento: Fernando Escobar<br/>'
        f'Correo de contacto: a.fernando1468@gmail.com<br/>Versión: 1.0<br/>'
        f'Fecha: {datetime.now().strftime("%Y/%m/%d")}', cuerpo))
    for t, txt in _PDF_SECCIONES:
        elementos.append(Paragraph(f'<b>{t}</b>', cuerpo))
        elementos.append(Paragraph(txt, cuerpo))
        elementos.append(Spacer(1, 4))
    doc.build(elementos)
    return buf.getvalue()


def _email_provider():
    """'smtp' (default, sin cambios) o 'zoho_api' — opt-in explícito via env
    var. Solo afecta enviar_correo_recuperacion (Olvidé mi contraseña);
    enviar_correo_codigo/enviar_correo_autorizacion/enviar_correo_bienvenida
    siguen usando _enviar() (SMTP) sin cambios."""
    return os.environ.get('EMAIL_PROVIDER', 'smtp').strip().lower()


def _zoho_config():
    """Mismas credenciales/variables que C:/data/data/exxasoft/server (zoho.js
    + setup-zoho.js): una app OAuth2 'Self Client' de api-console.zoho.com
    sobre la cuenta administracion@exxasoft.com. No requiere SMTP/IMAP
    habilitado (son vias de acceso distintas en Zoho)."""
    requeridas = ('ZOHO_CLIENT_ID', 'ZOHO_CLIENT_SECRET', 'ZOHO_REFRESH_TOKEN', 'ZOHO_ACCOUNT_ID')
    faltantes = [k for k in requeridas if not os.environ.get(k)]
    if faltantes:
        raise RuntimeError('Falta configurar ' + ', '.join(faltantes) + ' en el servidor.')
    return {
        'client_id': os.environ['ZOHO_CLIENT_ID'],
        'client_secret': os.environ['ZOHO_CLIENT_SECRET'],
        'refresh_token': os.environ['ZOHO_REFRESH_TOKEN'],
        'account_id': os.environ['ZOHO_ACCOUNT_ID'],
        'accounts_domain': os.environ.get('ZOHO_ACCOUNTS_DOMAIN', 'https://accounts.zoho.com').rstrip('/'),
        'mail_domain': os.environ.get('ZOHO_MAIL_DOMAIN', 'https://mail.zoho.com').rstrip('/'),
        'from': os.environ.get('MAIL_FROM') or _smtp_config()['from'],
    }


def _zoho_access_token(cfg):
    """Renueva el access token con el refresh token (dura 1 hora), igual
    que ZohoMail.renewToken() en zoho.js. Sin cache entre llamadas: este
    camino solo se usa en 'Olvidé mi contraseña', no es un camino caliente."""
    params = urllib.parse.urlencode({
        'refresh_token': cfg['refresh_token'],
        'client_id': cfg['client_id'],
        'client_secret': cfg['client_secret'],
        'grant_type': 'refresh_token',
    })
    req = urllib.request.Request(f"{cfg['accounts_domain']}/oauth/v2/token?{params}", method='POST')
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode('utf-8', errors='replace') if e.fp else ''
        raise RuntimeError(f'No se pudo renovar el token de Zoho ({e.code}). {cuerpo}'.strip()) from e
    # Zoho responde 200 incluso con credenciales invalidas; el error viene en "error" (ver zoho.js).
    token = data.get('access_token')
    if not token:
        raise RuntimeError('No se pudo renovar el token de Zoho: ' + json.dumps(data))
    return token


def _enviar_via_zoho_api(destinatarios, asunto, html):
    """Envía un correo vía la API REST de Zoho Mail (OAuth2), mismo patron
    que la clase ZohoMail de exxasoft/server/zoho.js — no usa SMTP/IMAP, por
    eso no depende de que el plan de Zoho tenga habilitado el protocolo de
    clientes de correo externos (lo que rompia el envio via _smtp_config())."""
    cfg = _zoho_config()
    token = _zoho_access_token(cfg)
    payload = json.dumps({
        'fromAddress': cfg['from'],
        'toAddress': ','.join(destinatarios),
        'subject': asunto,
        'content': html,
        'mailFormat': 'html',
    }).encode('utf-8')
    req = urllib.request.Request(
        f"{cfg['mail_domain']}/api/accounts/{cfg['account_id']}/messages",
        data=payload,
        headers={
            'Authorization': f'Zoho-oauthtoken {token}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=15):
            pass
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode('utf-8', errors='replace') if e.fp else ''
        raise RuntimeError(f'Zoho rechazó el envío ({e.code}). {cuerpo}'.strip()) from e


def _enviar(destinatarios, asunto, html, pdf_bytes=None, pdf_nombre='Autorizacion_Datos_Personales.pdf'):
    cfg = _smtp_config()
    msg = MIMEMultipart('mixed')
    msg['Subject'] = asunto
    msg['From'] = cfg['from']
    msg['To'] = ', '.join(destinatarios)
    msg.attach(MIMEText(html, 'html', 'utf-8'))
    if pdf_bytes:
        adj = MIMEApplication(pdf_bytes, _subtype='pdf')
        adj.add_header('Content-Disposition', 'attachment', filename=pdf_nombre)
        msg.attach(adj)

    with smtplib.SMTP(cfg['host'], cfg['port']) as s:
        s.starttls()
        s.login(cfg['user'], cfg['password'])
        s.sendmail(cfg['from'], destinatarios, msg.as_string())


def enviar_correo_codigo(usuario, codigo, token=None):
    """Correo de activación con el código de 6 dígitos + explicación LOPDP + PDF + link."""
    if token is None:
        token = generar_token()
    usuario.token_autorizacion = token
    link = link_autorizacion(usuario, token)
    pdf = generar_pdf_autorizacion(usuario)
    es_menor = usuario.rango_edad == 1

    nombre = usuario.nombre or ''
    cuerpo = (
        f'<p>Hola <b>{nombre}</b>,</p>'
        f'<p>Gracias por registrarte en <b>HEPTASOFT</b>. Este correo es para activar tu acceso.</p>'
        f'<p>Tu <b>código de activación</b> es:</p>'
        f'<p style="font-size:28px;letter-spacing:6px;font-weight:bold;color:#58CC02">{codigo}</p>'
        f'<p>Además, necesitamos que autorices el uso de tus datos personales (LOPDP). '
        f'Revisa el documento adjunto (PDF).</p>'
    )
    if es_menor:
        cuerpo += (
            f'<p>Este correo se envía también a tu representante legal, quien deberá autorizar '
            f'el tratamiento de tus datos personales.</p>'
        )
    else:
        cuerpo += _html_boton_autorizar(link)

    # Destinatarios: menor → usuario + representante (representante con link, menor sin link)
    if es_menor and usuario.correo_representante:
        # Correo al representante (CON link)
        html_rep = cuerpo + _html_boton_autorizar(link)
        _enviar([usuario.correo_representante], 'Autorización LOPDP — HEPTASOFT', html_rep, pdf)
        # Correo al menor (SIN link)
        _enviar([usuario.correo], 'Tu código de activación — HEPTASOFT', cuerpo, pdf)
    else:
        _enviar([usuario.correo], 'Tu código de activación — HEPTASOFT', cuerpo, pdf)


def enviar_correo_recuperacion(user, codigo):
    """Correo con el codigo de recuperacion de contraseña del panel admin (User).

    Mismo estilo visual que enviar_correo_codigo (codigo grande, sin PDF
    porque esto no es LOPDP). `user` es un models.User.
    """
    nombre = user.name or ''
    cuerpo = (
        f'<p>Hola <b>{nombre}</b>,</p>'
        f'<p>Recibimos un pedido para restablecer tu contraseña en <b>Ubenplay Admin</b>.</p>'
        f'<p>Tu <b>código de recuperación</b> es:</p>'
        f'<p style="font-size:28px;letter-spacing:6px;font-weight:bold;color:#58CC02">{codigo}</p>'
        f'<p>Este código vence en 30 minutos. Si no pediste este cambio, podés ignorar este correo.</p>'
    )
    asunto = 'Recuperar contraseña — Ubenplay Admin'
    if _email_provider() == 'zoho_api':
        _enviar_via_zoho_api([user.correo], asunto, cuerpo)
    else:
        _enviar([user.correo], asunto, cuerpo)


def enviar_correo_bienvenida(user):
    """Correo de bienvenida al crear una cuenta en el panel admin (/crear-cuenta).

    `user` es un models.User (no un models.Usuario): usa `name`/`correo`.
    No lleva PDF ni token de autorizacion LOPDP (eso es solo para Usuario).
    """
    nombre = user.name or ''
    cuerpo = (
        f'<p>Hola <b>{nombre}</b>,</p>'
        f'<p>Tu cuenta en <b>Ubenplay Admin</b> fue creada correctamente.</p>'
        f'<p>Ya podés iniciar sesión con tu correo y la contraseña que elegiste.</p>'
    )
    _enviar([user.correo], 'Bienvenido a Ubenplay Admin', cuerpo)


def enviar_correo_autorizacion(usuario, token=None):
    """Reenvío de la autorización LOPDP (sin código)."""
    if token is None:
        token = generar_token()
    usuario.token_autorizacion = token
    link = link_autorizacion(usuario, token)
    pdf = generar_pdf_autorizacion(usuario)
    es_menor = usuario.rango_edad == 1
    nombre = usuario.nombre or ''

    base = (
        f'<p>Hola <b>{nombre}</b>,</p>'
        f'<p>Te recordamos que aún no has autorizado el uso de tus datos personales (LOPDP). '
        f'Es fácil: revisa el documento adjunto (PDF) y pulsa el enlace de autorización.</p>'
    )
    html_con_link = base + _html_boton_autorizar(link)

    if es_menor and usuario.correo_representante:
        _enviar([usuario.correo_representante], 'Autorización LOPDP — HEPTASOFT', html_con_link, pdf)
        _enviar([usuario.correo], 'Autorización LOPDP — HEPTASOFT', base, pdf)
    else:
        _enviar([usuario.correo], 'Autorización LOPDP — HEPTASOFT', html_con_link, pdf)
