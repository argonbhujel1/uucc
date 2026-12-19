import io, os, re, smtplib, logging
from datetime import datetime
from email.message import EmailMessage
from flask import g, request, current_app, url_for
from markupsafe import Markup, escape
from PIL import Image, ImageOps
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.utils import secure_filename
from extensions import db
from models import SiteSetting, Media, Service
import content

Image.MAX_IMAGE_PIXELS = 40_000_000
log = logging.getLogger(__name__)
IMG_EXT = {"png", "jpg", "jpeg", "webp", "gif", "svg"}


def get_settings():
    if "settings" not in g:
        s = dict(content.DEFAULTS)
        try:
            for row in SiteSetting.query.all():
                if row.key in s:
                    s[row.key] = row.value or ""
        except SQLAlchemyError:
            db.session.rollback()
        legal_contact = "\\n\\n## Contact\\nFor privacy questions, requests about your personal information, or questions about these website terms, contact UUCC at:\\n\\n- General and company contact: argon@uucc.org.np\\n- Support: support@uucc.org.np"
        for key in ("privacy_body", "terms_body"):
            body = s.get(key, "")
            if "argon@uucc.org.np" not in body or "support@uucc.org.np" not in body:
                s[key] = body.rstrip() + legal_contact
        for k in content.BOOLS:
            s[k] = str(s[k]) == "1"
        g.settings = s
    return g.settings


def pairs(text):
    out = []
    for line in (text or "").splitlines():
        if line.strip():
            a, _, b = line.partition("|")
            out.append((a.strip(), b.strip()))
    return out


def lines(text):
    return [l.strip() for l in (text or "").splitlines() if l.strip()]


def text_html(text):
    out = []
    for block in re.split(r"\n\s*\n", (text or "").strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith("## "):
            out.append("<h2>%s</h2>" % escape(block[3:]))
        else:
            out.append("<p>%s</p>" % "<br>".join(str(escape(l)) for l in block.splitlines()))
    return Markup("".join(out))


def icon(name, size=24):
    path = content.ICONS.get(name, content.ICONS["layers"])
    return Markup('<svg class="icon" width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
                  'stroke-width="1.5" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true" focusable="false">%s</svg>' % (size, size, path))


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:100]


def client_ip():
    xff = request.headers.get("X-Forwarded-For", "")
    return (xff.split(",")[0].strip() or request.remote_addr or "")[:64]


def store_media(fs, alt=""):
    """Validate, optimise (resize + WebP) and store an uploaded image in the database."""
    name = secure_filename(fs.filename or "")
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in IMG_EXT:
        raise ValueError("Unsupported file type. Use PNG, JPG, WebP, GIF or SVG.")
    raw = fs.read()
    if not raw:
        raise ValueError("The file is empty.")
    w = h = None
    if ext == "svg":
        if b"<svg" not in raw[:4000].lower():
            raise ValueError("That file is not a valid SVG.")
        data, mime = raw, "image/svg+xml"
    else:
        try:
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(raw)))
            img.thumbnail((1600, 1600))
            img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
            buf = io.BytesIO()
            img.save(buf, "WEBP", quality=82, method=4)
        except Exception:
            raise ValueError("That image could not be read.")
        data, mime, w, h = buf.getvalue(), "image/webp", img.width, img.height
    m = Media(filename=name or "image", mimetype=mime, data=data, width=w, height=h, size=len(data), alt=(alt or "")[:200])
    db.session.add(m)
    db.session.flush()
    return m


def send_contact_email(msg, to):
    host = os.environ.get("SMTP_HOST")
    if not host or not to:
        return False
    try:
        m = EmailMessage()
        m["Subject"] = "[Website] " + msg.subject
        m["From"] = os.environ.get("MAIL_FROM") or os.environ.get("SMTP_USER") or to
        m["To"] = to
        m["Reply-To"] = msg.email
        m.set_content("From: %s <%s>\nPhone: %s\n\n%s" % (msg.name, msg.email, msg.phone or "-", msg.message))
        with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=10) as s:
            s.starttls()
            if os.environ.get("SMTP_USER"):
                s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
            s.send_message(m)
        return True
    except Exception:
        log.exception("Contact email failed")
        return False


def register_helpers(app):
    app.jinja_env.filters.update(pairs=pairs, lines=lines, text_html=text_html)
    app.jinja_env.globals["icon"] = icon

    @app.context_processor
    def inject():
        s = get_settings()
        base = current_app.config["SITE_URL"]
        year = datetime.utcnow().year
        wa = re.sub(r"\D", "", s["contact_whatsapp"])
        path = request.path

        def active(url):
            return path == url or (url not in ("/",) and url.startswith("/") and path.startswith(url))

        same = [s[k] for k in ("social_facebook", "social_linkedin", "social_github", "social_x") if s[k]]
        org = {"@context": "https://schema.org", "@type": "Organization", "name": s["company_name"],
               "alternateName": s["site_name"], "url": base, "logo": base + "/static/img/logo-512.png",
               "description": s["meta_description"]}
        if same:
            org["sameAs"] = same
        if s["contact_email"] or s["contact_phone"]:
            cp = {"@type": "ContactPoint", "contactType": "customer support"}
            if s["contact_email"]:
                cp["email"] = s["contact_email"]
            if s["contact_phone"]:
                cp["telephone"] = s["contact_phone"]
            org["contactPoint"] = cp
        if s["contact_address"]:
            org["address"] = {"@type": "PostalAddress", "streetAddress": s["contact_address"]}
        try:
            fs = Service.query.filter_by(published=True).order_by(Service.position, Service.id).limit(8).all()
        except SQLAlchemyError:
            db.session.rollback()
            fs = []
        return dict(groups_nav=[(g[0], g[1]) for g in content.GROUPS], footer_services=fs, site=s, nav_items=[x for x in pairs(s["nav_items"]) if x[0].strip().lower() != "partners" and x[1].strip().rstrip("/") != "/partners"], footer_links=[x for x in pairs(s["footer_links"]) if x[0].strip().lower() != "partners" and x[1].strip().rstrip("/") != "/partners"],
                    copyright=s["footer_copyright"].replace("{year}", str(year)), site_url=base,
                    org_schema=org, asset_v=current_app.config["ASSET_VERSION"], is_active=active,
                    wa_link=("https://wa.me/" + wa) if wa else "", year=year)
