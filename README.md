# UUCC website (Universal Utility & Computing Company)

Flask + Jinja2 + SQLAlchemy (PostgreSQL/Neon) + vanilla CSS/JS. No frontend frameworks.
Everything on the public site is editable from `/admin/` without touching code.

## Architecture
- `app.py` application factory, security headers, error pages, CLI (`init-db`, `seed`, `create-admin`)
- `public.py` public routes, contact form, `sitemap.xml`, `robots.txt`, `/media/<id>`
- `admin.py` authenticated dashboard (settings, services, projects, partners, media, SEO, messages, password)
- `models.py` Admin, Service, Project, Partner, ContactMessage, SiteSetting, SEOSetting, Media
- `content.py` editable-field definitions, default copy (generic, no invented facts), icons, seed services
- `utils.py` settings loader, image optimisation, SMTP email, template helpers
- Images are stored **in the database** (resized, WebP) because Vercel's filesystem is read-only.
- Security: scrypt password hashing, CSRF on every POST, server-side validation, http(s)-only URLs,
  HttpOnly/SameSite/Secure session cookie, CSP and other headers, honeypot + DB-backed form rate limit,
  login throttling (in-memory, best effort on serverless), admin pages `noindex` and `no-store`.

## Local setup
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # edit it; without DATABASE_URL a local SQLite file is used
export FLASK_APP=app.py
flask db upgrade            # create tables (or: flask init-db for a quick start)
flask seed                  # default services + SEO rows
flask create-admin          # prompts for email + password (10+ chars)
flask run                   # http://127.0.0.1:5000  and  /admin/
```
(Load `.env` with your shell, e.g. `export $(grep -v '^#' .env | xargs)`.)

## Deploy: GitHub -> Neon -> Vercel -> Cloudflare
1. **Neon**: create a project, copy the pooled connection string (keep `sslmode=require`).
2. **Initialise the database once from your machine** with `DATABASE_URL` set to the Neon string:
   `flask db upgrade && flask seed && flask create-admin`
3. **GitHub**: push this folder (`.env` and `*.db` are git-ignored).
4. **Vercel**: import the repository with the Flask project folder as the Root Directory (the folder containing `app.py`, `requirements.txt`, and `vercel.json`). Vercel detects the root-level Flask `app.py` automatically; no `api/index.py` or catch-all rewrite is required. Set Production (and Preview if needed) environment variables: `APP_ENV=production`, `SECRET_KEY` (random 64 hex chars), `SITE_URL=https://uucc.org.np`, and the real Neon pooled `DATABASE_URL`. Optional: `SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD/MAIL_FROM`. The app also recognizes Vercel's `VERCEL_ENV=production` automatically.
5. **Domain**: Vercel > Settings > Domains > add `uucc.org.np`. In Cloudflare DNS add the records Vercel shows
   (typically `A @ 76.76.21.21` and `CNAME www cname.vercel-dns.com`), proxy set to "DNS only" while verifying.
6. **Search Console**: choose the HTML-tag method, paste the `content` value in Admin > General and brand, then submit `/sitemap.xml`.

Notes: uploads are limited to ~4 MB per request (Vercel limit). Contact messages are always saved; email is sent only if SMTP is configured. After deployment, check `/healthz` (function) and `/healthz/database` (Neon connection). Never paste the sample `USER:PASSWORD@HOST/DBNAME` URL into Vercel; use the real Neon pooled connection string.

## Information still needed from UUCC (also listed on the admin dashboard)
Public email, phone, WhatsApp number, address, business hours, social links, real mission/vision/about wording,
projects (links, stack, images), confirmed partners (with logos), reviewed Privacy Policy and Terms
(shipped text is a marked placeholder), Search Console token. Empty contact fields are hidden publicly; Projects and
Partners show neutral empty states until real entries exist. Only partners marked "confirmed" appear.

## UUCC business platform modules

The platform expansion adds public Team, Case Studies, Insights, FAQ, Testimonials, Service Packages, Careers, Request a Quote and Project Brief pages; a separately authenticated client portal; a staff workspace for leads, quotes, applications and support tickets; admin role controls; and first-party page-view analytics.

### Deploy / migrate

Back up the database first, then deploy the code and run:

```bash
flask db upgrade
```

Do not rerun or edit the original `31da1b1dcb27_initial_schema` migration. The new additive migration is `8c4f2a9d7e31_platform_expansion`.

### Roles

- `owner`: full administration, client provisioning, role management and backup actions.
- `manager`: business operations and content management; cannot change global settings, SEO or account credentials.
- `editor`: content workspace; cannot change global settings, SEO, account credentials or media deletion.
- `support`: ticket/message support workspace.

Create an admin using `flask create-admin`. The client portal does not expose public self-registration: an owner provisions a client account from the Business Workspace and assigns client projects there. Client accounts are separate from administrator accounts.

### Backups and analytics limitations

`flask backup-db` creates a consistent SQLite snapshot for local/persistent deployments. The admin backup action also supports SQLite only. The production site uses PostgreSQL and Vercel's serverless filesystem is ephemeral, so this code deliberately does not claim that a local backup file is a durable PostgreSQL backup. Configure Neon/provider-managed automated backups or a secured scheduled `pg_dump` job to durable external storage, with retention and restore testing. Do not store production backups on the Vercel function filesystem.

Analytics records page paths and referrers only; it does not store visitor IP addresses or set tracking cookies. For higher traffic, move event writes to a queue or analytics provider rather than committing one row synchronously per page view.

### Operational notes

- Set a strong production `SECRET_KEY` and `APP_ENV=production`.
- Keep `DATABASE_URL` private and enable database backups before migration.
- Admin and client forms are protected by Flask-WTF CSRF; client accounts are provisioned by staff.
- Populate content from the admin sidebar after migrating. Public pages remain intentionally empty until content is published.
