import re, time
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session
from flask_login import login_user, logout_user, current_user
from sqlalchemy import func
from extensions import db
from models import Admin, Service, Project, Partner, ContactMessage, SEOSetting, SiteSetting, Media, now
from utils import get_settings, slugify, store_media
import content

bp = Blueprint("adm", __name__, url_prefix="/admin")
_fails = {}  # per-instance login throttle (best effort on serverless; DB-backed limits are a v2 item)
URL_RE = re.compile(r"^https?://[^\s]+$", re.I)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def fld(name, label, type="text", required=False, maxlen=300, default="", help=""):
    return dict(name=name, label=label, type=type, required=required, maxlen=maxlen, default=default, help=help)


SEO_F = [fld("seo_title", "SEO title (optional)", maxlen=200), fld("seo_description", "SEO description (optional)", "textarea", maxlen=300)]
RES = {
    "services": dict(model=Service, one="Service", many="Services", cols=[("Title", "title"), ("Slug", "slug"), ("Order", "position")],
        fields=[fld("title", "Title", required=True, maxlen=200), fld("slug", "URL slug", help="Auto-generated from the title if blank.", maxlen=120),
                fld("summary", "Summary", "textarea", True, 400), fld("body", "Description", "textarea", maxlen=20000, help="Blank line = new paragraph. '## ' starts a heading."),
                fld("features", "Features (one per line)", "textarea", maxlen=4000), fld("icon", "Icon", "select"),
                fld("position", "Display order", "int", default=0), fld("published", "Published", "bool", default=True)] + SEO_F),
    "projects": dict(model=Project, one="Project", many="Projects", cols=[("Title", "title"), ("Stack", "stack"), ("Order", "position")],
        fields=[fld("title", "Title", required=True, maxlen=200), fld("slug", "URL slug", maxlen=120), fld("summary", "Summary", "textarea", True, 400),
                fld("body", "Description", "textarea", maxlen=20000), fld("stack", "Technology stack", help="Comma separated, e.g. Flask, PostgreSQL"),
                fld("url", "External project link", "url", maxlen=500), fld("image_id", "Image", "image"),
                fld("position", "Display order", "int", default=0), fld("published", "Published", "bool", default=True)] + SEO_F),
    "partners": dict(model=Partner, one="Partner", many="Partners", cols=[("Name", "name"), ("Order", "position")],
        fields=[fld("name", "Organisation name", required=True, maxlen=200), fld("description", "Description", "textarea", maxlen=600),
                fld("url", "Website", "url", maxlen=500), fld("logo_id", "Logo", "image"),
                fld("confirmed", "Partnership confirmed (only confirmed partners are shown publicly)", "bool", default=False),
                fld("position", "Display order", "int", default=0)]),
}


@bp.before_request
def guard():
    if request.endpoint == "adm.login":
        return
    if not current_user.is_authenticated or not isinstance(current_user, Admin):
        return redirect(url_for("adm.login", next=request.path))
    # Tolerate missing role column until the platform migration has been applied.
    role = getattr(current_user, "role", None) or "owner"
    endpoint = request.endpoint or ""
    if role not in ("owner", "manager", "editor", "support"):
        abort(403)
    if role == "support" and endpoint not in ("adm.messages", "adm.message", "adm.message_unread", "adm.logout"):
        return redirect(url_for("platform.workspace"))
    if role == "editor" and endpoint in ("adm.settings", "adm.seo", "adm.account", "adm.media_delete"):
        abort(403)
    if role == "manager" and endpoint in ("adm.settings", "adm.seo", "adm.account"):
        abort(403)


@bp.after_request
def nocache(resp):
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Robots-Tag"] = "noindex, nofollow"
    return resp


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated and isinstance(current_user, Admin):
        return redirect(url_for("adm.dashboard"))
    if current_user.is_authenticated:
        logout_user()
    error = None
    if request.method == "POST":
        ip = (request.remote_addr or "")[:64]
        recent = [t for t in _fails.get(ip, []) if t > time.time() - 900]
        _fails[ip] = recent
        if len(recent) >= 5:
            error = "Too many failed attempts. Try again in 15 minutes."
        else:
            from sqlalchemy.exc import ProgrammingError, OperationalError
            try:
                u = Admin.query.filter_by(email=(request.form.get("email") or "").strip().lower()).first()
            except (ProgrammingError, OperationalError):
                # Schema is behind (admin.role missing). Try a minimal column load.
                db.session.rollback()
                from sqlalchemy import text
                email = (request.form.get("email") or "").strip().lower()
                row = db.session.execute(
                    text("SELECT id, email, password_hash, created_at, last_login FROM admin WHERE email = :email"),
                    {"email": email}
                ).mappings().first()
                u = None
                if row:
                    u = Admin()
                    u.id = row["id"]
                    u.email = row["email"]
                    u.password_hash = row["password_hash"]
                    u.created_at = row["created_at"]
                    u.last_login = row["last_login"]
                    # role column does not exist yet – treat as owner
                    try:
                        u.role = "owner"
                    except Exception:
                        pass
            if u and u.check_password(request.form.get("password") or ""):
                session.clear()
                session.permanent = True
                login_user(u)
                try:
                    u.last_login = now()
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                nxt = request.args.get("next", "")
                return redirect(nxt if nxt.startswith("/admin/") and not nxt.startswith("//") else url_for("adm.dashboard"))
            recent.append(time.time())
            error = "Incorrect email or password."
    return render_template("admin/login.html", error=error)


@bp.route("/logout", methods=["POST"])
def logout():
    logout_user()
    session.clear()
    return redirect(url_for("adm.login"))


@bp.route("/")
def dashboard():
    if getattr(current_user, "role", "owner") == "support":
        return redirect(url_for("platform.workspace"))
    s = get_settings()
    todo = []
    for k, label in (("contact_email", "Public email"), ("contact_phone", "Phone number"), ("contact_whatsapp", "WhatsApp number"),
                     ("contact_address", "Business address"), ("gsc_verification", "Google Search Console verification")):
        if not s[k]:
            todo.append(label + " is not set")
    if not any(s[k] for k in ("social_facebook", "social_linkedin", "social_github", "social_x")):
        todo.append("No social links are set")
    if "[Placeholder" in s["privacy_body"] or "[Placeholder" in s["terms_body"]:
        todo.append("Privacy policy / Terms still contain placeholder text")
    if not Project.query.count():
        todo.append("No projects added yet")
    if not Partner.query.filter_by(confirmed=True).count():
        todo.append("No confirmed partners added yet")
    return render_template("admin/dashboard.html", todo=todo,
        counts=dict(services=Service.query.count(), projects=Project.query.count(), partners=Partner.query.count(),
                    media=Media.query.count(), unread=ContactMessage.query.filter_by(is_read=False).count()),
        recent=ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(5).all())


# ---------- site settings ----------
@bp.route("/settings/<group>", methods=["GET", "POST"])
def settings(group):
    g = next((x for x in content.GROUPS if x[0] == group), None) or abort(404)
    errors, cur = {}, get_settings()
    values = {f["key"]: cur[f["key"]] for f in g[2]}
    if request.method == "POST":
        for f in g[2]:
            k = f["key"]
            if f["type"] == "bool":
                values[k] = "1" if k in request.form else "0"
                continue
            v = (request.form.get(k) or "").strip()
            values[k] = v
            if f["required"] and not v:
                errors[k] = "Required."
            elif len(v) > f["maxlen"]:
                errors[k] = "Too long (max %d)." % f["maxlen"]
            elif v and f["type"] == "url" and not URL_RE.match(v):
                errors[k] = "Enter a full URL starting with http:// or https://"
            elif v and f["type"] == "email" and not EMAIL_RE.match(v):
                errors[k] = "Enter a valid email address."
            elif k == "contact_whatsapp" and v and not re.fullmatch(r"\+?[0-9 ]{7,20}", v):
                errors[k] = "Digits only, with country code."
            elif k in ("nav_items", "footer_links") and v:
                for line in v.splitlines():
                    u = line.partition("|")[2].strip()
                    if line.strip() and not (u.startswith("/") or u.startswith("#") or URL_RE.match(u)):
                        errors[k] = "Each line needs Label|/path/ or Label|https://..."
                        break
            elif k == "nav_cta_url" and not (v.startswith("/") or URL_RE.match(v)):
                errors[k] = "Use /path/ or a full https:// URL."
        if not errors:
            for f in g[2]:
                row = db.session.get(SiteSetting, f["key"]) or SiteSetting(key=f["key"])
                row.value = values[f["key"]]
                db.session.add(row)
            db.session.commit()
            flash("%s saved." % g[1], "ok")
            return redirect(url_for("adm.settings", group=group))
    return render_template("admin/settings.html", groups=content.GROUPS, group=g, values=values, errors=errors)


# ---------- generic CRUD ----------
def unique_slug(model, base, self_id):
    slug, n = base or "item", 2
    while True:
        q = model.query.filter(model.slug == slug)
        if self_id:
            q = q.filter(model.id != self_id)
        if not q.first():
            return slug
        slug, n = "%s-%d" % (base, n), n + 1


def populate(obj, cfg, form, files):
    errors = {}
    for f in cfg["fields"]:
        n, t = f["name"], f["type"]
        if t == "bool":
            setattr(obj, n, n in form)
            continue
        if t == "image":
            up = files.get(n + "_file")
            if up and up.filename:
                try:
                    setattr(obj, n, store_media(up, form.get("title") or form.get("name")).id)
                except ValueError as e:
                    errors[n] = str(e)
            else:
                raw = form.get(n, "")
                setattr(obj, n, int(raw) if raw.isdigit() else None)
            continue
        v = (form.get(n) or "").strip()
        if t == "int":
            try:
                setattr(obj, n, int(v or 0))
            except ValueError:
                errors[n] = "Enter a whole number."
            continue
        if n == "slug":
            continue
        if f["required"] and not v:
            errors[n] = "Required."
        elif len(v) > f["maxlen"]:
            errors[n] = "Too long (max %d)." % f["maxlen"]
        elif v and t == "url" and not URL_RE.match(v):
            errors[n] = "Enter a full URL starting with http:// or https://"
        elif t == "select" and v not in content.SERVICE_ICONS:
            errors[n] = "Choose an icon."
        setattr(obj, n, v)
    if any(f["name"] == "slug" for f in cfg["fields"]):
        base = slugify(form.get("slug") or form.get("title"))
        if not base:
            errors["slug"] = "Could not build a slug."
        else:
            obj.slug = unique_slug(cfg["model"], base, obj.id)
    return errors


def crud_list(res):
    cfg = RES[res]
    rows = cfg["model"].query.order_by(cfg["model"].position, cfg["model"].id).all()
    return render_template("admin/list.html", res=res, cfg=cfg, rows=rows)


def crud_edit(res, id=None):
    cfg = RES[res]
    obj = (db.get_or_404(cfg["model"], id)) if id else cfg["model"]()
    errors = {}
    if request.method == "POST":
        errors = populate(obj, cfg, request.form, request.files)
        if not errors:
            if not id:
                db.session.add(obj)
            db.session.commit()
            flash("%s saved." % cfg["one"], "ok")
            return redirect(url_for("adm.%s_list" % res))
        db.session.rollback()
        values = {f["name"]: (f["name"] in request.form if f["type"] == "bool" else request.form.get(f["name"], "")) for f in cfg["fields"]}
    else:
        values = {f["name"]: (getattr(obj, f["name"], None) if id else f["default"]) for f in cfg["fields"]}
    media = Media.query.order_by(Media.id.desc()).all() if any(f["type"] == "image" for f in cfg["fields"]) else []
    return render_template("admin/form.html", res=res, cfg=cfg, obj=obj if id else None, values=values, errors=errors,
                           media=media, icons=content.SERVICE_ICONS)


def crud_delete(res, id):
    cfg = RES[res]
    db.session.delete(db.get_or_404(cfg["model"], id))
    db.session.commit()
    flash("%s deleted." % cfg["one"], "ok")
    return redirect(url_for("adm.%s_list" % res))


for _r in RES:
    bp.add_url_rule("/%s/" % _r, "%s_list" % _r, crud_list, defaults={"res": _r})
    bp.add_url_rule("/%s/new" % _r, "%s_new" % _r, crud_edit, methods=["GET", "POST"], defaults={"res": _r})
    bp.add_url_rule("/%s/<int:id>/edit" % _r, "%s_edit" % _r, crud_edit, methods=["GET", "POST"], defaults={"res": _r})
    bp.add_url_rule("/%s/<int:id>/delete" % _r, "%s_delete" % _r, crud_delete, methods=["POST"], defaults={"res": _r})


# ---------- media ----------
@bp.route("/media/", methods=["GET", "POST"])
def media_list():
    if request.method == "POST":
        ok = 0
        for up in request.files.getlist("files"):
            if not up.filename:
                continue
            try:
                store_media(up, request.form.get("alt", ""))
                ok += 1
            except ValueError as e:
                flash("%s: %s" % (up.filename, e), "err")
        db.session.commit()
        if ok:
            flash("%d file(s) uploaded." % ok, "ok")
        return redirect(url_for("adm.media_list"))
    return render_template("admin/media.html", items=Media.query.order_by(Media.id.desc()).all())


@bp.route("/media/<int:id>/delete", methods=["POST"])
def media_delete(id):
    m = db.get_or_404(Media, id)
    used = (Project.query.filter_by(image_id=id).count() or Partner.query.filter_by(logo_id=id).count()
            or SEOSetting.query.filter_by(og_image_id=id).count())
    if used:
        flash("This file is in use. Remove it from its project, partner or SEO entry first.", "err")
    else:
        db.session.delete(m)
        db.session.commit()
        flash("File deleted.", "ok")
    return redirect(url_for("adm.media_list"))


# ---------- SEO ----------
@bp.route("/seo/", methods=["GET", "POST"])
def seo():
    rows = {r.key: r for r in SEOSetting.query.all()}
    errors = {}
    if request.method == "POST":
        for key, _ in content.SEO_PAGES:
            r = rows.get(key) or SEOSetting(key=key)
            t, d = (request.form.get(key + "__title") or "").strip(), (request.form.get(key + "__description") or "").strip()
            if len(t) > 200 or len(d) > 300:
                errors[key] = "Title max 200, description max 300 characters."
                continue
            img = request.form.get(key + "__og", "")
            r.title, r.description, r.noindex = t, d, (key + "__noindex") in request.form
            r.og_image_id = int(img) if img.isdigit() else None
            db.session.add(r)
        if not errors:
            db.session.commit()
            flash("SEO settings saved.", "ok")
            return redirect(url_for("adm.seo"))
        db.session.rollback()
    return render_template("admin/seo.html", pages=content.SEO_PAGES, rows=rows, errors=errors,
                           media=Media.query.order_by(Media.id.desc()).all())


# ---------- messages ----------
@bp.route("/messages/")
def messages():
    return render_template("admin/messages.html", rows=ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(300).all())


@bp.route("/messages/<int:id>")
def message(id):
    m = db.get_or_404(ContactMessage, id)
    if not m.is_read:
        m.is_read = True
        db.session.commit()
    return render_template("admin/message.html", m=m)


@bp.route("/messages/<int:id>/delete", methods=["POST"])
def message_delete(id):
    db.session.delete(db.get_or_404(ContactMessage, id))
    db.session.commit()
    flash("Message deleted.", "ok")
    return redirect(url_for("adm.messages"))


@bp.route("/messages/<int:id>/unread", methods=["POST"])
def message_unread(id):
    db.get_or_404(ContactMessage, id).is_read = False
    db.session.commit()
    return redirect(url_for("adm.messages"))


# ---------- account ----------
@bp.route("/account/", methods=["GET", "POST"])
def account():
    error = None
    if request.method == "POST":
        cur, new, conf = (request.form.get(k) or "" for k in ("current", "new", "confirm"))
        if not current_user.check_password(cur):
            error = "Current password is incorrect."
        elif len(new) < 10:
            error = "New password must be at least 10 characters."
        elif new != conf:
            error = "New passwords do not match."
        else:
            current_user.set_password(new)
            db.session.commit()
            flash("Password updated.", "ok")
            return redirect(url_for("adm.account"))
    return render_template("admin/account.html", error=error)
