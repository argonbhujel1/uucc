import click
from flask import Flask, render_template, jsonify
from werkzeug.exceptions import RequestEntityTooLarge
from config import Config
from extensions import db, migrate, login_manager, csrf
from models import Admin, Client, Service, SEOSetting, SiteSetting
import content
from utils import register_helpers
from sqlalchemy import text


def seed():
    """Idempotent: adds default services and SEO rows only when missing."""
    if not Service.query.first():
        for i, (slug, title, ic, summary, body, feats) in enumerate(content.SERVICES):
            db.session.add(Service(slug=slug, title=title, icon=ic, summary=summary, body=body, features=feats, position=i))
    have = {r.key for r in SEOSetting.query.all()}
    for key, _ in content.SEO_PAGES:
        if key not in have:
            db.session.add(SEOSetting(key=key))
    db.session.commit()





def seed_uucc_showcase_projects():
    """Import the active delivery portfolio from the former Argon showcase.
    Idempotent: never overwrites or removes projects already managed in UUCC.
    """
    from models import Project

    projects = [
        {
            "slug": "uucc-company-platform",
            "title": "UUCC — Company Website",
            "summary": "The official UUCC website and digital solutions platform, presenting the company, services, catalog and ways to work with our team.",
            "body": "Project type: Company platform\n\nDelivered by UUCC as the company's official digital home. The platform brings together company information, service pages, a digital solutions catalog, project showcase and contact pathways.",
            "stack": "Flask, Python, JavaScript, PostgreSQL",
            "url": "https://uucc.org.np/",
        },
        {
            "slug": "new-vision-academy",
            "title": "New Vision Academy",
            "summary": "A school website presenting academic information, admissions, notices, facilities and contact details for the school community.",
            "body": "Project type: Education / School website\n\nDesigned and developed by UUCC to give the school a clear, accessible online presence for parents, students and prospective families. The website organizes school information, admissions details, notices, facilities and contact information.",
            "stack": "Web Development, HTML, CSS, JavaScript",
            "url": "https://www.newvisionacademy.com.np/",
        },
        {
            "slug": "kathmandu-rayzers",
            "title": "Kathmandu Rayzers",
            "summary": "The official digital platform for Kathmandu Rayzers, a Nepal football club, delivered by UUCC as Technology Partner.",
            "body": "Project type: Sports / Football club website\n\nDelivered by UUCC as Technology Partner. The platform supports the club's digital presence and provides a dedicated place for club information, updates and supporter engagement.",
            "stack": "Web Development, JavaScript, HTML, CSS",
            "url": "https://kathmandurayzers.uucc.org.np/",
        },
        {
            "slug": "sr-travels",
            "title": "SR Travels & Tours",
            "summary": "A business website for SR Travels & Tours, building a clear online presence for its travel services and customer enquiries.",
            "body": "Project type: Travel / Business website\n\nDesigned and developed by UUCC to help SR Travels & Tours present its business online and make it easier for visitors to discover the service and get in touch.",
            "stack": "Web Development, HTML, CSS, JavaScript",
            "url": "https://srtravels.argan.com.np/",
        },
        {
            "slug": "dharan-bulls-fc",
            "title": "Dharan Bulls FC",
            "summary": "The official club website concept and digital platform for Dharan Bulls FC, built and maintained by UUCC.",
            "body": "Project type: Sports / Football club website\n\nBuilt by UUCC for Dharan Bulls FC. The platform gives the club a dedicated digital home for club identity, news, team information, fixtures and supporter updates.",
            "stack": "Flask, Python, JavaScript, PostgreSQL",
            "url": "https://dharanbullsfootballclub.onrender.com/",
        },
    ]
    existing = {p.slug for p in Project.query.all()}
    for index, item in enumerate(projects):
        if item["slug"] not in existing:
            db.session.add(Project(**item, position=100 + index, published=True))

    # Keep the public team contact convention consistent across all members.
    from models import TeamMember
    members = TeamMember.query.all()
    argon = next((m for m in members if (m.name or "").strip().lower() in ("argon", "argon bhujel")), None)
    if argon is None:
        argon = TeamMember(name="Argon Bhujel", role="Founder & Head Developer",
                           bio="Founder of UUCC, leading software development and digital product delivery.",
                           email="argon@uucc.org.np", position=0, published=True)
        db.session.add(argon)
    for member in members:
        member.email = "argon@uucc.org.np" if member is argon or (member.name or "").strip().lower() in ("argon", "argon bhujel") else "hello@uucc.org.np"
    db.session.commit()

def ensure_schema_and_admin():
    """Bootstrap missing platform tables + admin from env.
    Safe to call repeatedly. Lets content manager / workspace work
    even if `flask db upgrade` was never run on production.
    """
    import os
    from sqlalchemy import text, inspect
    from sqlalchemy.exc import ProgrammingError, OperationalError
    from werkzeug.security import generate_password_hash

    # --- 1) Ensure role column + platform tables exist ---
    try:
        insp = inspect(db.engine)
        tables = set(insp.get_table_names())

        if "admin" in tables:
            cols = {c["name"] for c in insp.get_columns("admin")}
            if "role" not in cols:
                db.session.execute(text(
                    "ALTER TABLE admin ADD COLUMN role VARCHAR(30) NOT NULL DEFAULT 'owner'"
                ))
                db.session.commit()

        # Import platform models and create any missing tables
        from models import (
            TeamMember, CaseStudy, QuoteRequest, Lead, Client, ClientProject,
            SupportTicket, Testimonial, FAQ, ServicePackage, Career,
            JobApplication, BlogPost, AnalyticsEvent, BackupRecord,
        )
        needed = [
            TeamMember, CaseStudy, QuoteRequest, Lead, Client, ClientProject,
            SupportTicket, Testimonial, FAQ, ServicePackage, Career,
            JobApplication, BlogPost, AnalyticsEvent, BackupRecord,
        ]
        missing = [m for m in needed if m.__tablename__ not in tables]
        if missing:
            db.metadata.create_all(
                bind=db.engine,
                tables=[m.__table__ for m in missing],
                checkfirst=True,
            )
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass

    # --- 2) Admin from ADMIN_EMAIL + ADMIN_PASSWORD ---
    email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD") or ""
    if not email or len(password) < 10:
        return

    try:
        a = Admin.query.filter_by(email=email).first()
        if a is None:
            a = Admin(email=email)
            db.session.add(a)
        a.set_password(password)
        if hasattr(a, "role"):
            try:
                if not getattr(a, "role", None):
                    a.role = "owner"
            except Exception:
                pass
        db.session.commit()
        return
    except (ProgrammingError, OperationalError):
        try:
            db.session.rollback()
        except Exception:
            pass

    try:
        pw_hash = generate_password_hash(password, method="scrypt")
        row = db.session.execute(
            text("SELECT id FROM admin WHERE email = :email"), {"email": email}
        ).first()
        if row:
            db.session.execute(
                text("UPDATE admin SET password_hash = :pw WHERE email = :email"),
                {"pw": pw_hash, "email": email},
            )
        else:
            db.session.execute(
                text(
                    "INSERT INTO admin (email, password_hash, created_at) "
                    "VALUES (:email, :pw, NOW())"
                ),
                {"email": email, "pw": pw_hash},
            )
        db.session.commit()
    except Exception:
        try:
            db.session.rollback()
        except Exception:
            pass



def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    if Config.IS_PROD and not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY must be set in production")
    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "adm.login"
    def load_user(uid):
        """Load admin or client. Tolerates missing platform columns/tables until migration runs."""
        from sqlalchemy.exc import ProgrammingError, OperationalError
        try:
            if str(uid).startswith("client:"):
                try:
                    return db.session.get(Client, int(str(uid).split(":", 1)[1]))
                except (ValueError, TypeError):
                    return None
            try:
                return db.session.get(Admin, int(uid))
            except (ValueError, TypeError):
                return None
        except (ProgrammingError, OperationalError):
            # Schema is behind (e.g. admin.role or platform tables missing).
            # Clear the failed transaction so the rest of the request can continue.
            try:
                db.session.rollback()
            except Exception:
                pass
            return None
    login_manager.user_loader(load_user)
    register_helpers(app)

    from public import bp as public_bp
    from admin import bp as admin_bp
    from uucc_platform import bp as platform_bp
    app.register_blueprint(public_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(platform_bp)

    # One-time admin bootstrap from Vercel env (ADMIN_EMAIL + ADMIN_PASSWORD)
    @app.before_request
    def _bootstrap_admin_once():
        if getattr(app, "_schema_bootstrapped", False):
            return
        app._schema_bootstrapped = True
        try:
            ensure_schema_and_admin()
            seed_uucc_showcase_projects()
        except Exception:
            db.session.rollback()
            app.logger.exception("Schema/admin/project bootstrap failed")

    @app.get("/healthz")
    def healthz():
        # Confirms the function is running without depending on the database.
        return jsonify(status="ok", service="uucc"), 200

    @app.get("/healthz/database")
    def database_healthz():
        try:
            db.session.execute(text("SELECT 1"))
            return jsonify(status="ok", database="connected"), 200
        except Exception:
            app.logger.exception("UUCC database health check failed")
            db.session.rollback()
            return jsonify(status="error", database="unavailable"), 503

    @app.after_request
    def headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        resp.headers.setdefault("Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src https://fonts.gstatic.com; script-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
        if Config.IS_PROD:
            resp.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return resp

    @app.errorhandler(404)
    def e404(e):
        return render_template("404.html", meta=dict(title="Page not found", description="", canonical=Config.SITE_URL, noindex=True)), 404

    @app.errorhandler(RequestEntityTooLarge)
    def e413(e):
        return "File too large (max 4 MB).", 413

    @app.errorhandler(500)
    def e500(e):
        db.session.rollback()
        return render_template("500.html", meta=dict(title="Something went wrong", description="", canonical=Config.SITE_URL, noindex=True)), 500

    @app.cli.command("init-db")
    def init_db():
        """Create tables (quick start) and seed defaults. Prefer `flask db upgrade` + `flask seed`."""
        db.create_all()
        seed()
        click.echo("Database initialised and seeded.")

    @app.cli.command("seed")
    def seed_cmd():
        seed()
        click.echo("Seeded.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.password_option(confirmation_prompt=True)
    def create_admin(email, password):
        """Create or reset an admin account."""
        if len(password) < 10:
            raise click.ClickException("Password must be at least 10 characters.")
        a = Admin.query.filter_by(email=email.strip().lower()).first() or Admin(email=email.strip().lower())
        a.set_password(password)
        # Only set role if the column exists (migration applied)
        if hasattr(a, "role") and not getattr(a, "role", None):
            try:
                a.role = "owner"
            except Exception:
                pass
        db.session.add(a)
        db.session.commit()
        click.echo("Admin saved: " + a.email)


    @app.cli.command("backup-db")
    @click.option("--directory", default="instance/backups", show_default=True)
    def backup_db(directory):
        """Create a consistent SQLite backup. Schedule externally; serverless disks are ephemeral."""
        import os, sqlite3
        uri = app.config["SQLALCHEMY_DATABASE_URI"]
        if not uri.startswith("sqlite:///"):
            raise click.ClickException("This command currently supports SQLite only. Use managed PostgreSQL backups or a secured pg_dump schedule for PostgreSQL.")
        source = uri.replace("sqlite:///", "", 1)
        if not os.path.isabs(source): source = os.path.join(app.root_path, source)
        if not os.path.exists(source): raise click.ClickException("Database file not found.")
        if not os.path.isabs(directory): directory = os.path.join(app.root_path, directory)
        os.makedirs(directory, exist_ok=True)
        name = "uucc-" + __import__("datetime").datetime.utcnow().strftime("%Y%m%d-%H%M%S") + ".sqlite3"
        src, dst = sqlite3.connect(source), sqlite3.connect(os.path.join(directory, name))
        try: src.backup(dst)
        finally: dst.close(); src.close()
        click.echo("Backup created: " + os.path.join(directory, name))

    return app


app = create_app()
