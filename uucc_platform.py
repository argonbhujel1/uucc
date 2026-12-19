"""Public and authenticated UUCC platform features."""
import re
from datetime import datetime, timedelta
from urllib.parse import urlsplit
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app, send_file
from flask_login import current_user, login_user, logout_user, login_required
from sqlalchemy import func
from extensions import db
from models import (TeamMember, CaseStudy, QuoteRequest, Lead, Client, ClientProject, SupportTicket,
                    Testimonial, FAQ, ServicePackage, Career, JobApplication, BlogPost, AnalyticsEvent,
                    BackupRecord, Admin, now)
from utils import slugify
import io, os, sqlite3, subprocess

bp = Blueprint('platform', __name__)
EMAIL_RE = re.compile(r'^[^@\s]{1,64}@[^@\s]+\.[^@\s]+$')

def _safe_list(query_fn, default=None):
    """Run a query; return empty list if the table/column does not exist yet (migration pending)."""
    from sqlalchemy.exc import ProgrammingError, OperationalError
    try:
        return query_fn()
    except (ProgrammingError, OperationalError):
        try:
            db.session.rollback()
        except Exception:
            pass
        return default if default is not None else []

def _public(template, title, **ctx):
    base=current_app.config['SITE_URL']
    ctx.setdefault('heading', title)
    return render_template(template, meta={'title': title+' | UUCC','description':'UUCC — Universal Utility & Computing Company','canonical':base+request.path,'image':base+'/static/img/logo-512.png','noindex':False}, **ctx)

def _admin():
    if not current_user.is_authenticated or not isinstance(current_user, Admin): abort(403)

def _owner():
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner',):
        # allow owner only for client provisioning
        abort(403)

@bp.before_app_request
def track_pageview():
    if request.method == 'GET' and request.endpoint and request.endpoint.startswith(('pub.', 'platform.')) and not request.path.startswith(('/static/','/media/','/admin/','/portal/')):
        try:
            db.session.add(AnalyticsEvent(path=request.path[:500], referrer=(urlsplit(request.referrer).netloc + urlsplit(request.referrer).path if request.referrer else '')[:500]))
            db.session.commit()
        except Exception:
            db.session.rollback()

@bp.route('/team/')
def team():
    members = _safe_list(lambda: TeamMember.query.filter_by(published=True).order_by(TeamMember.position, TeamMember.id).all())
    return _public('platform/team.html', 'Our Team', members=members)

@bp.route('/case-studies/')
def case_studies():
    cases = _safe_list(lambda: CaseStudy.query.filter_by(published=True).order_by(CaseStudy.created_at.desc()).all())
    return _public('platform/cases.html', 'Case Studies', cases=cases)

@bp.route('/insights/')
def insights():
    posts = _safe_list(lambda: BlogPost.query.filter_by(published=True).order_by(BlogPost.published_at.desc(), BlogPost.id.desc()).all())
    return _public('platform/blog.html', 'Insights', posts=posts)

@bp.route('/insights/<slug>/')
def blog_post(slug):
    p = _safe_list(lambda: BlogPost.query.filter_by(slug=slug, published=True).first(), default=None)
    if not p:
        abort(404)
    return _public('platform/post.html', p.title, post=p)

@bp.route('/faq/')
def faq():
    faqs = _safe_list(lambda: FAQ.query.filter_by(published=True).order_by(FAQ.category, FAQ.position).all())
    return _public('platform/faq.html', 'Frequently Asked Questions', faqs=faqs)

@bp.route('/packages/')
def packages():
    packages = _safe_list(lambda: ServicePackage.query.filter_by(published=True).all())
    return _public('platform/packages.html', 'Service Packages', packages=packages)

@bp.route('/careers/')
def careers():
    jobs = _safe_list(lambda: Career.query.filter_by(published=True).order_by(Career.created_at.desc()).all())
    return _public('platform/careers.html', 'Careers', jobs=jobs)

@bp.route('/careers/<int:career_id>/apply/', methods=['GET', 'POST'])
def apply(career_id):
    job = _safe_list(lambda: Career.query.filter_by(id=career_id, published=True).first(), default=None)
    if not job:
        abort(404)
    error = None
    if request.method == 'POST':
        if request.form.get('website'):
            flash('Application received. Thank you.', 'ok')
            return redirect(url_for('platform.careers'))
        name = (request.form.get('name') or '').strip()
        email = (request.form.get('email') or '').strip().lower()
        letter = (request.form.get('cover_letter') or '').strip()
        portfolio = (request.form.get('portfolio_url') or '').strip()
        if len(name) < 2 or not EMAIL_RE.match(email) or len(letter) > 8000:
            error = 'Enter a valid name, email and cover letter (maximum 8,000 characters).'
        else:
            try:
                db.session.add(JobApplication(
                    career_id=job.id, name=name, email=email,
                    phone=(request.form.get('phone') or '')[:40],
                    portfolio_url=portfolio[:500], cover_letter=letter
                ))
                db.session.commit()
                flash('Application received. Thank you.', 'ok')
                return redirect(url_for('platform.careers'))
            except Exception:
                db.session.rollback()
                error = 'Could not save application. Please try again later.'
    return _public('platform/apply.html', 'Apply for ' + job.title, job=job, error=error)
@bp.route('/request-quote/',methods=['GET','POST'])
def request_quote():
    error=None; services=request.args.get('service','')
    if request.method=='POST':
        f={k:(request.form.get(k) or '').strip() for k in ('name','email','phone','service','budget','timeline','details')}
        if len(f['name'])<2 or not EMAIL_RE.match(f['email']) or len(f['details'])<15 or len(f['details'])>6000: error='Please provide a valid name, email and project description (15–6,000 characters).'
        elif request.form.get('website'): flash('Thank you.','ok'); return redirect(url_for('platform.request_quote'))
        else:
            q=QuoteRequest(**f); db.session.add(q); db.session.flush(); db.session.add(Lead(name=q.name,email=q.email,phone=q.phone,source='quote request',notes=q.details)); db.session.commit(); flash('Your quote request has been received. We will contact you soon.','ok'); return redirect(url_for('platform.request_quote'))
    from models import Service
    return _public('platform/quote.html','Request a Quote',services=Service.query.filter_by(published=True).all(),selected=services,error=error)
@bp.route('/project-brief/',methods=['GET','POST'])
def project_brief():
    result=None
    if request.method=='POST':
        answers={k:(request.form.get(k) or '').strip() for k in ('project_type','goal','audience','features','budget','timeline','references')}
        result='''PROJECT BRIEF\nProject type: {project_type}\nGoal: {goal}\nTarget audience: {audience}\nRequired features: {features}\nBudget: {budget}\nTimeline: {timeline}\nReferences: {references}'''.format(**answers)
    return _public('platform/brief.html','Project Brief Generator',result=result)

# Client accounts are provisioned by UUCC staff; public self-registration is deliberately disabled.
@bp.route('/portal/login/',methods=['GET','POST'])
def portal_login():
    error=None
    if request.method=='POST':
        c=Client.query.filter_by(email=(request.form.get('email') or '').strip().lower(),active=True).first()
        if c and c.check_password(request.form.get('password') or ''):
            logout_user(); login_user(c); return redirect(url_for('platform.portal'))
        error='Email or password is incorrect.'
    return _public('platform/portal_login.html','Client Portal Login',error=error)
@bp.route('/portal/logout/',methods=['POST'])
def portal_logout(): logout_user(); return redirect(url_for('platform.portal_login'))
@bp.route('/portal/')
def portal():
    if not current_user.is_authenticated or not isinstance(current_user,Client): return redirect(url_for('platform.portal_login'))
    projects = _safe_list(lambda: ClientProject.query.filter_by(client_id=current_user.id).order_by(ClientProject.updated_at.desc()).all())
    tickets = _safe_list(lambda: SupportTicket.query.filter_by(client_id=current_user.id).order_by(SupportTicket.created_at.desc()).all())
    return _public('platform/portal.html','Client Portal',projects=projects,tickets=tickets)
@bp.route('/portal/tickets/new/',methods=['POST'])
def portal_ticket():
    if not current_user.is_authenticated or not isinstance(current_user,Client):
        return redirect(url_for('platform.portal_login'))
    from sqlalchemy.exc import ProgrammingError, OperationalError
    subject=(request.form.get('subject') or '').strip()
    message=(request.form.get('message') or '').strip()
    try:
        if 3<=len(subject)<=200 and 10<=len(message)<=5000:
            db.session.add(SupportTicket(client_id=current_user.id,subject=subject,message=message,status='open'))
            db.session.commit()
            flash('Support ticket submitted.','ok')
        else:
            flash('Please enter a subject and a message of at least 10 characters.','err')
    except (ProgrammingError, OperationalError):
        db.session.rollback()
        flash('Ticket system is not ready yet. Please try again shortly.','err')
    except Exception:
        db.session.rollback()
        flash('Could not submit ticket. Please try again.','err')
    return redirect(url_for('platform.portal'))

# Staff workspace: access checked on every request; only owners manage accounts and backups.
@bp.route('/admin/workspace/')
def workspace():
    _admin()
    support_only = getattr(current_user, 'role', 'owner') == 'support'
    leads = [] if support_only else _safe_list(lambda: Lead.query.order_by(Lead.created_at.desc()).limit(100).all())
    quotes = [] if support_only else _safe_list(lambda: QuoteRequest.query.order_by(QuoteRequest.created_at.desc()).limit(100).all())
    tickets = _safe_list(lambda: SupportTicket.query.order_by(SupportTicket.created_at.desc()).limit(100).all())
    applications = [] if support_only else _safe_list(lambda: JobApplication.query.order_by(JobApplication.created_at.desc()).limit(100).all())
    clients = [] if support_only else _safe_list(lambda: Client.query.order_by(Client.name).all())
    counts = {
        'leads': 0 if support_only else len(leads),
        'quotes': 0 if support_only else len(quotes),
        'tickets': len(tickets),
        'applications': 0 if support_only else len(applications),
    }
    return render_template('platform/admin_workspace.html', leads=leads, quotes=quotes, tickets=tickets, applications=applications, clients=clients, counts=counts)
@bp.route('/admin/leads/<int:item_id>/stage/',methods=['POST'])
def lead_stage(item_id):
    _admin()
    if getattr(current_user, 'role', 'owner') == 'support': abort(403)
    lead=db.get_or_404(Lead,item_id); stage=request.form.get('stage','new')
    if stage not in ('new','contacted','qualified','proposal','won','lost'): abort(400)
    lead.stage=stage; db.session.commit(); return redirect(url_for('platform.workspace'))
@bp.route('/admin/tickets/<int:item_id>/reply/',methods=['POST'])
def ticket_reply(item_id):
    _admin(); t=db.get_or_404(SupportTicket,item_id); t.staff_reply=(request.form.get('staff_reply') or '')[:5000]; status=request.form.get('status','open'); t.status=status if status in ('open','in_progress','resolved','closed') else 'open'; db.session.commit(); return redirect(url_for('platform.workspace'))
@bp.route('/admin/tickets/new/',methods=['POST'])
def ticket_create():
    _admin()
    from sqlalchemy.exc import ProgrammingError, OperationalError
    client_id=request.form.get('client_id','')
    subject=(request.form.get('subject') or '').strip()
    message=(request.form.get('message') or '').strip()
    try:
        client=Client.query.filter_by(id=int(client_id)).first() if str(client_id).isdigit() else None
        if not client or len(subject)<3 or len(message)<10:
            flash('Select a client and enter subject + message (10+ chars).','err')
        else:
            db.session.add(SupportTicket(
                client_id=client.id, subject=subject[:200], message=message[:5000],
                status='open', priority=(request.form.get('priority') or 'normal')[:20]
            ))
            db.session.commit()
            flash('Support ticket created.','ok')
    except (ProgrammingError, OperationalError):
        db.session.rollback()
        flash('Ticket table missing. Open the homepage once, then try again.','err')
    except Exception as e:
        db.session.rollback()
        flash('Could not create ticket: '+str(e)[:180],'err')
    return redirect(url_for('platform.workspace'))

@bp.route('/admin/client-projects/new/',methods=['POST'])
def client_project_create():
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner', 'manager'):
        abort(403)
    from sqlalchemy.exc import ProgrammingError, OperationalError
    client_id=request.form.get('client_id','')
    title=(request.form.get('title') or '').strip()
    try:
        client=Client.query.filter_by(id=int(client_id)).first() if client_id.isdigit() else None
        if not client or len(title)<2:
            flash('Select a client and enter a project title.','err')
        else:
            try: progress=max(0,min(100,int(request.form.get('progress') or 0)))
            except ValueError: progress=0
            db.session.add(ClientProject(
                client_id=client.id, title=title,
                description=(request.form.get('description') or '')[:5000],
                status=(request.form.get('status') or 'planning')[:40],
                progress=progress
            ))
            db.session.commit()
            flash('Client project assigned.','ok')
    except (ProgrammingError, OperationalError):
        db.session.rollback()
        flash('Project table missing. Open the homepage once, then try again.','err')
    except Exception as e:
        db.session.rollback()
        flash('Could not assign project: '+str(e)[:180],'err')
    return redirect(url_for('platform.workspace'))

@bp.route('/admin/clients/new/',methods=['POST'])
def client_create():
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner', 'manager'):
        abort(403)
    name=(request.form.get('name') or '').strip()
    email=(request.form.get('email') or '').strip().lower()
    password=request.form.get('password') or ''
    from sqlalchemy.exc import ProgrammingError, OperationalError
    try:
        if len(name)<2:
            flash('Client name must be at least 2 characters.','err')
        elif not EMAIL_RE.match(email):
            flash('Enter a valid email address.','err')
        elif len(password)<12:
            flash('Password must be at least 12 characters.','err')
        elif Client.query.filter_by(email=email).first():
            flash('A client with that email already exists.','err')
        else:
            c=Client(name=name,email=email,active=True)
            c.set_password(password)
            db.session.add(c)
            db.session.commit()
            flash('Client account created. Share the temporary password securely.','ok')
    except (ProgrammingError, OperationalError):
        db.session.rollback()
        flash('Client table missing. Open the homepage once to create tables, then try again.','err')
    except Exception as e:
        db.session.rollback()
        flash('Could not create client: '+str(e)[:180],'err')
    return redirect(url_for('platform.workspace'))
@bp.route('/admin/team/new/',methods=['POST'])
def team_create():
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner','manager','editor'): abort(403)
    name=(request.form.get('name') or '').strip(); role=(request.form.get('role') or '').strip()
    if len(name)<2 or not role: abort(400)
    db.session.add(TeamMember(name=name,role=role,bio=(request.form.get('bio') or '')[:5000],email='argon@uucc.org.np' if name.strip().lower() in ('argon','argon bhujel') else 'hello@uucc.org.np',published=True)); db.session.commit(); return redirect(url_for('platform.workspace'))
@bp.route('/admin/backup/',methods=['POST'])
def backup_create():
    _owner(); uri=current_app.config['SQLALCHEMY_DATABASE_URI']
    if not uri.startswith('sqlite:///'): flash('Automated database export is not enabled for this database provider. Configure a managed PostgreSQL backup or pg_dump job; no partial backup was created.','err'); return redirect(url_for('platform.workspace'))
    path=uri.replace('sqlite:///','',1); path=path if os.path.isabs(path) else os.path.join(current_app.root_path,path)
    if not os.path.exists(path): flash('Database file does not exist yet.','err'); return redirect(url_for('platform.workspace'))
    dest=os.path.join(current_app.instance_path,'backups'); os.makedirs(dest,exist_ok=True); name='uucc-'+datetime.utcnow().strftime('%Y%m%d-%H%M%S')+'.sqlite3'; target=os.path.join(dest,name)
    src=sqlite3.connect(path); out=sqlite3.connect(target)
    try: src.backup(out)
    finally: out.close(); src.close()
    rec=BackupRecord(filename=name,size=os.path.getsize(target)); db.session.add(rec); db.session.commit(); flash('Database backup created in the private instance backup directory.','ok'); return redirect(url_for('platform.workspace'))
@bp.route('/admin/roles/',methods=['GET','POST'])
def roles():
    _owner()
    if request.method=='POST':
        admin=db.get_or_404(Admin,int(request.form.get('admin_id','0'))); role=request.form.get('role')
        if role not in ('owner','manager','editor','support') or (admin.id==current_user.id and role!='owner'): abort(400)
        if getattr(admin, 'role', 'owner') == 'owner' and role != 'owner' and Admin.query.filter_by(role='owner').count() <= 1: abort(400)
        admin.role=role; db.session.commit(); flash('Role updated.','ok'); return redirect(url_for('platform.roles'))
    admins = _safe_list(lambda: Admin.query.order_by(Admin.id).all())
    return render_template('platform/roles.html', admins=admins)
@bp.route('/admin/analytics/')
def analytics():
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner','manager'): abort(403)
    since=now()-timedelta(days=30)
    rows = _safe_list(lambda: db.session.query(func.date(AnalyticsEvent.created_at),func.count(AnalyticsEvent.id)).filter(AnalyticsEvent.created_at>=since).group_by(func.date(AnalyticsEvent.created_at)).order_by(func.date(AnalyticsEvent.created_at)).all())
    popular = _safe_list(lambda: db.session.query(AnalyticsEvent.path,func.count(AnalyticsEvent.id).label('views')).filter(AnalyticsEvent.created_at>=since).group_by(AnalyticsEvent.path).order_by(func.count(AnalyticsEvent.id).desc()).limit(15).all())
    return render_template('platform/analytics.html',total=sum(x[1] for x in rows),days=rows,popular=popular)

CONTENT_TYPES = {
 'team': (TeamMember, ('name','role','bio','email','linkedin','github','position'), ('name','role')),
 'case-studies': (CaseStudy, ('title','client','challenge','solution','outcome','stack','project_url'), ('title',)),
 'testimonials': (Testimonial, ('client_name','company','quote','rating'), ('client_name','quote')),
 'faqs': (FAQ, ('question','answer','category','position'), ('question','answer')),
 'packages': (ServicePackage, ('name','price','description','features','cta_label'), ('name',)),
 'careers': (Career, ('title','location','employment_type','description'), ('title',)),
 'blog': (BlogPost, ('title','summary','body','author'), ('title','body')),
}
@bp.route('/admin/content/<kind>/',methods=['GET','POST'])
def content_manager(kind):
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner','manager','editor'): abort(403)
    cfg=CONTENT_TYPES.get(kind)
    if not cfg: abort(404)
    model, fields, required=cfg
    from sqlalchemy.exc import ProgrammingError, OperationalError
    if request.method=='POST':
        data={k:(request.form.get(k) or '').strip() for k in fields}
        if any(not data[k] for k in required):
            flash('Please fill all required fields.','err')
            return redirect(url_for('platform.content_manager',kind=kind))
        try:
            if kind=='case-studies':
                slug=slugify(data['title']); base=slug; n=2
                while CaseStudy.query.filter_by(slug=slug).first(): slug=f'{base}-{n}'; n+=1
                obj=model(slug=slug,**data,published=True)
            elif kind=='blog':
                slug=slugify(data['title']); base=slug; n=2
                while BlogPost.query.filter_by(slug=slug).first(): slug=f'{base}-{n}'; n+=1
                obj=model(slug=slug,**data,published=True,published_at=now())
            elif kind=='testimonials':
                try: data['rating']=max(1,min(5,int(data.get('rating') or 5)))
                except ValueError: data['rating']=5
                obj=model(**data,published=True)
            elif kind=='faqs':
                try: data['position']=int(data.get('position') or 0)
                except ValueError: data['position']=0
                obj=model(**data,published=True)
            else:
                if kind=='team' and 'position' in data:
                    try: data['position']=int(data.get('position') or 0)
                    except ValueError: data['position']=0
                obj=model(**data,published=True)
            # Team member photo upload
            if kind=='team' and 'photo' in request.files:
                up = request.files.get('photo')
                if up and up.filename:
                    from utils import store_media
                    try:
                        media = store_media(up, data.get('name') or 'Team photo')
                        obj.photo_id = media.id
                    except ValueError as ve:
                        flash(str(ve),'err')
                        return redirect(url_for('platform.content_manager',kind=kind))
            if kind=='team' and 'position' in data:
                try: obj.position = int(data.get('position') or 0)
                except ValueError: obj.position = 0
            db.session.add(obj); db.session.commit()
            flash('Content published.','ok')
        except (ProgrammingError, OperationalError) as e:
            db.session.rollback()
            flash('Database table missing. Open the homepage once to auto-create tables, then try again.','err')
        except Exception as e:
            db.session.rollback()
            flash('Could not save: '+str(e)[:200],'err')
        return redirect(url_for('platform.content_manager',kind=kind))
    rows = _safe_list(lambda: model.query.order_by(model.id.desc()).limit(200).all())
    return render_template('platform/content_manager.html',kind=kind,fields=fields,rows=rows)

@bp.route('/testimonials/')
def testimonials():
    items = _safe_list(lambda: Testimonial.query.filter_by(published=True).order_by(Testimonial.created_at.desc()).all())
    return _public('platform/testimonials.html', 'Testimonials', items=items)

@bp.route('/admin/content/<kind>/<int:item_id>/',methods=['GET','POST'])
def content_edit(kind,item_id):
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner','manager','editor'): abort(403)
    cfg=CONTENT_TYPES.get(kind)
    if not cfg: abort(404)
    model, fields, required=cfg; obj=db.get_or_404(model,item_id)
    if request.method=='POST':
        data={k:(request.form.get(k) or '').strip() for k in fields}
        if any(not data[k] for k in required): abort(400)
        for key,value in data.items():
            if key=='rating':
                try: value=max(1,min(5,int(value or 5)))
                except ValueError: value=5
            if key=='position':
                try: value=int(value or 0)
                except ValueError: value=0
            setattr(obj,key,value)
        if kind=='blog' and not obj.published_at: obj.published_at=now()
        if kind=='team' and 'photo' in request.files:
            up = request.files.get('photo')
            if up and up.filename:
                from utils import store_media
                try:
                    media = store_media(up, getattr(obj,'name',None) or 'Team photo')
                    obj.photo_id = media.id
                except ValueError as ve:
                    flash(str(ve),'err')
                    return redirect(url_for('platform.content_edit',kind=kind,item_id=item_id))
        db.session.commit(); flash('Content updated.','ok'); return redirect(url_for('platform.content_manager',kind=kind))
    return render_template('platform/content_edit.html',kind=kind,fields=fields,obj=obj)

@bp.route('/admin/content/<kind>/<int:item_id>/delete/',methods=['POST'])
def content_delete(kind,item_id):
    _admin()
    if getattr(current_user, 'role', 'owner') not in ('owner','manager','editor'): abort(403)
    cfg=CONTENT_TYPES.get(kind)
    if not cfg: abort(404)
    db.session.delete(db.get_or_404(cfg[0],item_id)); db.session.commit(); flash('Content deleted.','ok')
    return redirect(url_for('platform.content_manager',kind=kind))
