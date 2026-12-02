from datetime import datetime, timezone
from flask_login import UserMixin
from sqlalchemy.orm import deferred
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Stamped:
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    updated_at = db.Column(db.DateTime, default=now, onupdate=now, nullable=False)


class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False)
    last_login = db.Column(db.DateTime)
    role = db.Column(db.String(30), default="owner", nullable=False)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw, method="scrypt")

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)


class Media(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)
    mimetype = db.Column(db.String(60), nullable=False)
    data = deferred(db.Column(db.LargeBinary, nullable=False))
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)
    size = db.Column(db.Integer, default=0)
    alt = db.Column(db.String(200), default="")
    created_at = db.Column(db.DateTime, default=now, nullable=False)


class Service(Stamped, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.String(400), nullable=False)
    body = db.Column(db.Text, default="")
    features = db.Column(db.Text, default="")
    icon = db.Column(db.String(30), default="layers")
    position = db.Column(db.Integer, default=0)
    published = db.Column(db.Boolean, default=True, nullable=False)
    seo_title = db.Column(db.String(200), default="")
    seo_description = db.Column(db.String(300), default="")


class Project(Stamped, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    summary = db.Column(db.String(400), nullable=False)
    body = db.Column(db.Text, default="")
    stack = db.Column(db.String(300), default="")
    url = db.Column(db.String(500), default="")
    image_id = db.Column(db.Integer, db.ForeignKey("media.id", ondelete="SET NULL"))
    image = db.relationship("Media", foreign_keys=[image_id])
    position = db.Column(db.Integer, default=0)
    published = db.Column(db.Boolean, default=True, nullable=False)
    seo_title = db.Column(db.String(200), default="")
    seo_description = db.Column(db.String(300), default="")


class Partner(Stamped, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(600), default="")
    url = db.Column(db.String(500), default="")
    logo_id = db.Column(db.Integer, db.ForeignKey("media.id", ondelete="SET NULL"))
    logo = db.relationship("Media", foreign_keys=[logo_id])
    confirmed = db.Column(db.Boolean, default=False, nullable=False)
    position = db.Column(db.Integer, default=0)


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(254), nullable=False)
    phone = db.Column(db.String(40), default="")
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    ip = db.Column(db.String(64), default="", index=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=now, nullable=False, index=True)


class SiteSetting(db.Model):
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, default="")


class SEOSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(40), unique=True, nullable=False)
    title = db.Column(db.String(200), default="")
    description = db.Column(db.String(300), default="")
    og_image_id = db.Column(db.Integer, db.ForeignKey("media.id", ondelete="SET NULL"))
    noindex = db.Column(db.Boolean, default=False, nullable=False)

# UUCC platform expansion. Existing tables remain unchanged; new features are additive.
class TeamMember(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); role=db.Column(db.String(160),nullable=False); bio=db.Column(db.Text,default=""); email=db.Column(db.String(254),default=""); photo_id=db.Column(db.Integer,db.ForeignKey('media.id',ondelete='SET NULL')); photo=db.relationship('Media'); linkedin=db.Column(db.String(500),default=""); github=db.Column(db.String(500),default=""); position=db.Column(db.Integer,default=0); published=db.Column(db.Boolean,default=True,nullable=False)
class CaseStudy(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); slug=db.Column(db.String(140),unique=True,nullable=False,index=True); title=db.Column(db.String(200),nullable=False); client=db.Column(db.String(160),default=""); challenge=db.Column(db.Text,default=""); solution=db.Column(db.Text,default=""); outcome=db.Column(db.Text,default=""); stack=db.Column(db.String(400),default=""); project_url=db.Column(db.String(500),default=""); published=db.Column(db.Boolean,default=False,nullable=False)
class QuoteRequest(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(120),nullable=False); email=db.Column(db.String(254),nullable=False,index=True); phone=db.Column(db.String(40),default=""); service=db.Column(db.String(160),default=""); budget=db.Column(db.String(80),default=""); timeline=db.Column(db.String(80),default=""); details=db.Column(db.Text,nullable=False); status=db.Column(db.String(30),default="new",nullable=False,index=True)
class Lead(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); email=db.Column(db.String(254),default="",index=True); phone=db.Column(db.String(40),default=""); company=db.Column(db.String(180),default=""); source=db.Column(db.String(100),default="website"); stage=db.Column(db.String(40),default="new",nullable=False,index=True); value=db.Column(db.Numeric(12,2)); notes=db.Column(db.Text,default=""); assigned_to=db.Column(db.Integer,db.ForeignKey('admin.id',ondelete='SET NULL'))
class Client(UserMixin, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); email=db.Column(db.String(254),unique=True,nullable=False,index=True); password_hash=db.Column(db.String(255),nullable=False); active=db.Column(db.Boolean,default=True,nullable=False); created_at=db.Column(db.DateTime,default=now,nullable=False)
    def get_id(self): return 'client:'+str(self.id)
    def set_password(self,pw): self.password_hash=generate_password_hash(pw,method='scrypt')
    def check_password(self,pw): return check_password_hash(self.password_hash,pw)
class ClientProject(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); client_id=db.Column(db.Integer,db.ForeignKey('client.id',ondelete='CASCADE'),nullable=False,index=True); title=db.Column(db.String(200),nullable=False); description=db.Column(db.Text,default=""); status=db.Column(db.String(40),default="planning"); progress=db.Column(db.Integer,default=0); due_date=db.Column(db.Date)
class SupportTicket(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); client_id=db.Column(db.Integer,db.ForeignKey('client.id',ondelete='CASCADE'),nullable=False,index=True); subject=db.Column(db.String(200),nullable=False); message=db.Column(db.Text,nullable=False); status=db.Column(db.String(30),default="open",index=True); priority=db.Column(db.String(20),default="normal"); staff_reply=db.Column(db.Text,default="")
class Testimonial(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); client_name=db.Column(db.String(160),nullable=False); company=db.Column(db.String(160),default=""); quote=db.Column(db.Text,nullable=False); rating=db.Column(db.Integer,default=5); published=db.Column(db.Boolean,default=False,nullable=False)
class FAQ(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); question=db.Column(db.String(400),nullable=False); answer=db.Column(db.Text,nullable=False); category=db.Column(db.String(100),default="General"); position=db.Column(db.Integer,default=0); published=db.Column(db.Boolean,default=True,nullable=False)
class ServicePackage(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(160),nullable=False); price=db.Column(db.String(80),default="Custom"); description=db.Column(db.Text,default=""); features=db.Column(db.Text,default=""); cta_label=db.Column(db.String(80),default="Request a quote"); published=db.Column(db.Boolean,default=True,nullable=False)
class Career(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); title=db.Column(db.String(180),nullable=False); location=db.Column(db.String(120),default="Remote"); employment_type=db.Column(db.String(80),default="Full-time"); description=db.Column(db.Text,default=""); deadline=db.Column(db.Date); published=db.Column(db.Boolean,default=True,nullable=False)
class JobApplication(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); career_id=db.Column(db.Integer,db.ForeignKey('career.id',ondelete='SET NULL')); name=db.Column(db.String(160),nullable=False); email=db.Column(db.String(254),nullable=False); phone=db.Column(db.String(40),default=""); portfolio_url=db.Column(db.String(500),default=""); cover_letter=db.Column(db.Text,default=""); status=db.Column(db.String(30),default="new")
class BlogPost(Stamped, db.Model):
    id=db.Column(db.Integer,primary_key=True); slug=db.Column(db.String(160),unique=True,nullable=False,index=True); title=db.Column(db.String(220),nullable=False); summary=db.Column(db.String(500),default=""); body=db.Column(db.Text,nullable=False); author=db.Column(db.String(160),default="UUCC Team"); published=db.Column(db.Boolean,default=False,nullable=False); published_at=db.Column(db.DateTime)
class AnalyticsEvent(db.Model):
    id=db.Column(db.Integer,primary_key=True); path=db.Column(db.String(500),nullable=False,index=True); event=db.Column(db.String(80),default="pageview"); referrer=db.Column(db.String(500),default=""); created_at=db.Column(db.DateTime,default=now,nullable=False,index=True)
class BackupRecord(db.Model):
    id=db.Column(db.Integer,primary_key=True); filename=db.Column(db.String(200),nullable=False); size=db.Column(db.Integer,default=0); status=db.Column(db.String(30),default="created"); created_at=db.Column(db.DateTime,default=now,nullable=False)
