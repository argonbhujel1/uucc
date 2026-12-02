import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

BASE = os.path.dirname(os.path.abspath(__file__))
APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()
VERCEL_ENV = os.environ.get("VERCEL_ENV", "").strip().lower()
IS_PROD = APP_ENV == "production" or VERCEL_ENV == "production"


def _db_url():
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        if IS_PROD:
            raise RuntimeError(
                "DATABASE_URL is missing. Add the Neon PostgreSQL connection string "
                "to Vercel Project Settings > Environment Variables, then redeploy."
            )
        return "sqlite:///" + os.path.join(BASE, "dev.db")

    # Catch the sample values from .env.example before they become a confusing DNS error.
    if IS_PROD and any(token in url.upper() for token in ("USER:PASSWORD@", "@HOST/", "/DBNAME", "REAL_USER", "REAL_PASSWORD", "REAL_NEON_HOST", "REAL_DATABASE", "YOUR_")):
        raise RuntimeError(
            "DATABASE_URL still contains example placeholders. Replace USER, PASSWORD, HOST "
            "and DBNAME with the real Neon connection details in Vercel, then redeploy."
        )

    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"): ]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"): ]

    # Neon requires TLS. Preserve existing query parameters and add sslmode only if absent.
    if url.startswith("postgresql+"):
        parts = urlsplit(url)
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        query.setdefault("sslmode", "require")
        url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))
    return url


class Config:
    IS_PROD = IS_PROD
    SECRET_KEY = os.environ.get("SECRET_KEY") or (None if IS_PROD else "dev-only-insecure-key")
    SITE_URL = os.environ.get("SITE_URL", "https://uucc.org.np").rstrip("/")
    SQLALCHEMY_DATABASE_URI = _db_url()
    # Keep each warm serverless instance's DB pool small; use Neon pooled connection strings.
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
        "pool_size": 1,
        "max_overflow": 0,
        "connect_args": {"connect_timeout": 10} if SQLALCHEMY_DATABASE_URI.startswith("postgresql+") else {},
    }
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PROD
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8
    WTF_CSRF_TIME_LIMIT = None
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024
    ASSET_VERSION = "4"
