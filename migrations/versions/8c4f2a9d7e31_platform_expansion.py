"""Add UUCC business platform modules (safe additive migration)."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from extensions import db
from models import (
    TeamMember, CaseStudy, QuoteRequest, Lead, Client, ClientProject,
    SupportTicket, Testimonial, FAQ, ServicePackage, Career, JobApplication,
    BlogPost, AnalyticsEvent, BackupRecord,
)

revision = "8c4f2a9d7e31"
down_revision = "31da1b1dcb27"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    # Be safe if the role column was already added manually during deployment repair.
    if "admin" in inspector.get_table_names() and "role" not in {c["name"] for c in inspector.get_columns("admin")}:
        op.add_column("admin", sa.Column("role", sa.String(length=30), nullable=False, server_default="owner"))
        op.alter_column("admin", "role", server_default=None)

    # SQLAlchemy creates only missing tables; existing production data is untouched.
    tables = [TeamMember.__table__, CaseStudy.__table__, QuoteRequest.__table__, Lead.__table__, Client.__table__, ClientProject.__table__, SupportTicket.__table__, Testimonial.__table__, FAQ.__table__, ServicePackage.__table__, Career.__table__, JobApplication.__table__, BlogPost.__table__, AnalyticsEvent.__table__, BackupRecord.__table__]
    db.metadata.create_all(bind=bind, tables=tables, checkfirst=True)


def downgrade():
    # Deliberately keep this migration non-destructive: platform records may contain
    # live customer enquiries, support tickets, and client work.
    raise RuntimeError("This production data migration is intentionally irreversible.")
