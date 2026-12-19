import re
from xml.sax.saxutils import escape as xesc
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, Response, current_app
from datetime import datetime, timedelta
from extensions import db
from models import Service, Project, Partner, TeamMember, ContactMessage, SEOSetting, Media, now
from utils import get_settings, client_ip, send_contact_email
from catalog_data import CATALOG

bp = Blueprint("pub", __name__)
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9+()\-.\s]{6,30}$")


def page(tpl, key, title=None, desc=None, image_id=None, **ctx):
    s = get_settings()
    row = SEOSetting.query.filter_by(key=key).first() if key else None
    if row and row.title:
        t = row.title
    elif key == "home":
        t = "%s: %s" % (s["site_name"], s["company_name"])
    else:
        t = "%s | %s" % (title or s["site_name"], s["site_name"])
    d = (row.description if row and row.description else None) or desc or s["meta_description"]
    img = (row.og_image_id if row and row.og_image_id else None) or image_id
    base = current_app.config["SITE_URL"]
    meta = dict(title=t, description=d[:300], canonical=base + request.path,
                image=(base + url_for("pub.media", mid=img)) if img else base + "/static/img/logo-512.png",
                noindex=bool(row and row.noindex), og_type="website")
    return render_template(tpl, meta=meta, **ctx)


def published(model):
    return model.query.filter_by(published=True).order_by(model.position, model.id)


@bp.route("/")
def index():
    return page("index.html", "home", services=published(Service).all(),
                projects=published(Project).limit(3).all(),
                catalog_items=[dict(code=x[0], category=x[1], name=x[2], price=x[3], description=x[4], features=x[5], period=x[6]) for x in CATALOG[:6]],
                partners=Partner.query.filter_by(confirmed=True).order_by(Partner.position).all(),
                members=TeamMember.query.filter_by(published=True).order_by(TeamMember.position, TeamMember.id).all(),
                form={}, errors={})


@bp.route("/about/")
def about():
    return page("about.html", "about", "About")


@bp.route("/services/")
def services():
    return page("services.html", "services", "Services", services=published(Service).all())


@bp.route("/catalog/")
def catalog():
    items = [dict(code=x[0], category=x[1], name=x[2], price=x[3], description=x[4], features=x[5], period=x[6]) for x in CATALOG]
    categories = ["All", "Website Development", "Software Development", "Digital Marketing & Branding", "AI, Automation & Support"]
    return page("catalog.html", "catalog", "Digital Solutions Catalog", catalog_items=items, categories=categories)


@bp.route("/catalog/<code>/")
def catalog_item(code):
    row = next((x for x in CATALOG if x[0].lower() == code.lower()), None)
    if row is None:
        abort(404)
    item = dict(code=row[0], category=row[1], name=row[2], price=row[3], description=row[4], features=row[5], period=row[6])
    return page("catalog_detail.html", None, item["name"] + " | " + item["code"], item["description"], item=item)

@bp.route("/services/<slug>/")
def service(slug):
    sv = published(Service).filter_by(slug=slug).first_or_404()
    others = [x for x in published(Service).all() if x.id != sv.id]
    return page("service_detail.html", None, sv.seo_title or sv.title, sv.seo_description or sv.summary,
                service=sv, others=others)


@bp.route("/solutions/")
def solutions():
    return page("solutions.html", "solutions", "Solutions")


@bp.route("/projects/")
def projects():
    return page("projects.html", "projects", "Projects", projects=published(Project).all())


@bp.route("/projects/<slug>/")
def project(slug):
    p = published(Project).filter_by(slug=slug).first_or_404()
    return page("project_detail.html", None, p.seo_title or p.title, p.seo_description or p.summary,
                image_id=p.image_id, project=p)


@bp.route("/partners/")
def partners():
    return page("partners.html", "partners", "Partners",
                partners=Partner.query.filter_by(confirmed=True).order_by(Partner.position, Partner.id).all())


@bp.route("/contact/", methods=["GET", "POST"])
def contact():
    form, errors = {}, {}
    if request.method == "POST":
        form = {k: (request.form.get(k) or "").strip() for k in ("name", "email", "phone", "subject", "message")}
        if request.form.get("website"):  # honeypot
            flash("Thank you. Your message has been sent.", "ok")
            return redirect(url_for("pub.contact") + "#contact-form")
        if not 2 <= len(form["name"]) <= 120:
            errors["name"] = "Enter your name (2 to 120 characters)."
        if not EMAIL_RE.match(form["email"]) or len(form["email"]) > 254:
            errors["email"] = "Enter a valid email address."
        if form["phone"] and not PHONE_RE.match(form["phone"]):
            errors["phone"] = "Use digits, spaces, + ( ) - only."
        if not 3 <= len(form["subject"]) <= 200:
            errors["subject"] = "Enter a subject (3 to 200 characters)."
        if not 10 <= len(form["message"]) <= 5000:
            errors["message"] = "Write a message of 10 to 5000 characters."
        ip = client_ip()
        recent = ContactMessage.query.filter(ContactMessage.ip == ip, ContactMessage.created_at > now() - timedelta(minutes=15)).count()
        if not errors and recent >= 5:
            errors["form"] = "Too many messages from your connection. Please try again later."
        if not errors:
            m = ContactMessage(ip=ip, **form)
            db.session.add(m)
            db.session.commit()
            s = get_settings()
            send_contact_email(m, s["contact_notify_email"] or s["contact_email"] or "support@uucc.org.np")
            flash("Thank you. Your message has been sent and we will reply soon.", "ok")
            return redirect(url_for("pub.contact") + "#contact-form")
    return page("contact.html", "contact", "Contact", form=form, errors=errors)


@bp.route("/privacy-policy/")
def privacy():
    return page("legal.html", None, "Privacy Policy", heading="Privacy Policy", body=get_settings()["privacy_body"])


@bp.route("/terms/")
def terms():
    return page("legal.html", None, "Terms of Use", heading="Terms of Use", body=get_settings()["terms_body"])


@bp.route("/media/<int:mid>")
def media(mid):
    m = db.session.get(Media, mid) or abort(404)
    r = Response(m.data, mimetype=m.mimetype)
    r.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    if m.mimetype == "image/svg+xml":
        r.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
    return r


@bp.route("/robots.txt")
def robots():
    base = current_app.config["SITE_URL"]
    return Response("User-agent: *\nDisallow: /admin/\nDisallow: /portal/\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % base, mimetype="text/plain")


@bp.route("/sitemap.xml")
def sitemap():
    base = current_app.config["SITE_URL"]
    noindex = {r.key for r in SEOSetting.query.filter_by(noindex=True)}
    pages = [("home", "/"), ("about", "/about/"), ("services", "/services/"), ("catalog", "/catalog/"), ("solutions", "/solutions/"),
             ("projects", "/projects/"), ("partners", "/partners/"), ("contact", "/contact/"), ("team", "/team/"), ("case-studies", "/case-studies/"), ("insights", "/insights/"), ("faq", "/faq/"), ("packages", "/packages/"), ("careers", "/careers/"), ("testimonials", "/testimonials/"), ("quote", "/request-quote/"), ("brief", "/project-brief/")]
    items = [(base + p, None) for k, p in pages if k not in noindex]
    items += [(base + "/privacy-policy/", None), (base + "/terms/", None)]
    items += [(base + "/catalog/" + x[0] + "/", None) for x in CATALOG]
    items += [("%s/services/%s/" % (base, x.slug), x.updated_at) for x in published(Service)]
    items += [("%s/projects/%s/" % (base, x.slug), x.updated_at) for x in published(Project)]
    from models import BlogPost
    items += [("%s/insights/%s/" % (base, x.slug), x.updated_at) for x in BlogPost.query.filter_by(published=True)]
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, mod in items:
        xml.append("<url><loc>%s</loc>%s</url>" % (xesc(loc), "<lastmod>%s</lastmod>" % mod.date().isoformat() if mod else ""))
    xml.append("</urlset>")
    return Response("\n".join(xml), mimetype="application/xml")
