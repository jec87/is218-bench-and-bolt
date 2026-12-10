import os, secrets, hmac, io
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort, g, send_file, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_connection, migrate
import click
app=Flask(__name__)
keyfile=Path(__file__).with_name('.session-key')
if not os.environ.get('SECRET_KEY') and not keyfile.exists():
    with os.fdopen(os.open(keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f: f.write(secrets.token_hex(32))
app.secret_key=os.environ.get('SECRET_KEY') or keyfile.read_text()
app.config.update(MAX_CONTENT_LENGTH=6*1024*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.environ.get('HTTPS_ONLY')=='1')
migrate()
# The one place the status rules live. The server checks changes against it,
# and the detail page builds its buttons from it, so the two can't disagree.
STATUS_RULES={'Pending review':('Accepted','Declined'),'Accepted':('In progress','Completed'),'In progress':('Completed',)}
SERVICES={'Tires & wheels':15,'Brakes & gears':25,'Tune-up':60,'Other / inspection':0,'Flat tire / tire issue':27.5,'Gears / shifting':42.5,'Brakes':47.5,'Chain / drivetrain':50,'Wheel / spoke':50,'Pedals / crank':65,'Seat / seat post':25,'Handlebars / steering':40,'Lights / electrical':32.5,'General maintenance':90,'Loose or broken part':45,'Bike assembly':100,'Inspection / diagnosis':30}
@app.before_request
def load():
    g.user=None
    if session.get('uid'):
        with get_connection() as db: g.user=db.execute('SELECT * FROM users WHERE id=?',(session['uid'],)).fetchone()
    if request.method=='POST' and not hmac.compare_digest(str(session.get('csrf','')),str(request.form.get('csrf','!'))): abort(400,'Invalid form token. Refresh and try again.')
@app.context_processor
def context():
    if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
    return dict(csrf=session['csrf'],services=SERVICES,status_rules=STATUS_RULES)
def require(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapped(*a,**kw):
            if not g.user: return redirect(url_for('login',kind='admin' if role=='admin' else 'customer'))
            if role and g.user['role']!=role:
                if request.method=='GET': return redirect(url_for('login',kind=role))
                abort(403)
            return fn(*a,**kw)
        return wrapped
    return deco
@app.cli.command('create-admin')
@click.option('--email',prompt=True)
@click.password_option()
def create_admin(email,password):
    if len(password)<10: raise click.ClickException('Use at least 10 characters.')
    with get_connection() as db:
        db.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',('Workshop admin',email.strip().lower(),generate_password_hash(password),'admin'))
    click.echo('Admin created.')
@app.route('/')
def home(): return render_template('index.html')
@app.get('/request')
@require()
def new_request(): return render_template('request.html')
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        if not name or not email.isalnum() or len(pw)<10 or pw != request.form.get('confirm_password'): return render_template('auth.html',kind='register',error='Enter a name, username using letters and numbers and matching passwords of at least 10 characters.'),400
        import sqlite3
        try:
            with get_connection() as db: db.execute('INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)',(name,email,generate_password_hash(pw),'customer'))
        except sqlite3.IntegrityError: return render_template('auth.html',kind='register',error='Unable to register with that username.'),400
        return redirect(url_for('login',kind='customer'))
    return render_template('auth.html',kind='register')
@app.route('/login/<kind>',methods=['GET','POST'])
def login(kind):
    if kind not in ('customer','admin'): abort(404)
    if request.method=='POST':
        with get_connection() as db: user=db.execute('SELECT * FROM users WHERE email=? AND role=?',(request.form.get('email','').strip().lower(),kind)).fetchone()
        if user and check_password_hash(user['password'],request.form.get('password','')):
            session.clear(); session['uid']=user['id']; return redirect(url_for('queue' if kind=='admin' else 'dashboard'))
        return render_template('auth.html',kind=kind,error='Incorrect username or password.'),401
    return render_template('auth.html',kind=kind)
@app.post('/logout')
def logout(): session.clear(); return redirect('/')
def fields():
    rider=request.form.get('rider','').strip(); bike=request.form.get('bike_type',''); problem=request.form.get('problem','').strip(); day=request.form.get('preferred_day','').strip(); selected=list(dict.fromkeys(request.form.getlist('service'))); selected=selected or ['Other / inspection']; service=' | '.join(selected)
    if not rider or len(rider)>120 or bike not in ('city','road','other') or not 1<=len(problem)<=240 or len(day)>40 or any(x not in SERVICES for x in selected): abort(400,'Check repair details.')
    photo=None; upload=request.files.get('photo')
    if upload and upload.filename:
        from PIL import Image, ImageOps
        try:
            with Image.open(upload.stream) as im:
                if im.width*im.height>20000000: abort(400,'Photo too large.')
                im=ImageOps.exif_transpose(im).convert('RGB'); im.thumbnail((1600,1600)); out=io.BytesIO(); im.save(out,'JPEG',quality=85); photo=out.getvalue()
        except (OSError,ValueError): abort(400,'Invalid photo.')
    preferred=request.form.get('preferred_payment','')
    if preferred not in ('Cash','Card'): abort(400,'Choose Cash or Card.')
    return rider,bike,problem,day,service,sum(SERVICES[x] for x in selected),photo,preferred
@app.post('/submit')
@require()
def submit():
    rider,bike,problem,day,service,estimate,photo,preferred=fields()
    with get_connection() as db:
        cur=db.execute("INSERT INTO repairs(rider,bike_type,problem,preferred_day,user_id,service,estimate,photo,tracking,preferred_payment,created) VALUES(?,?,?,?,?,?,?,?,?,?,date('now'))",(rider,bike,problem,day,g.user['id'],service,estimate,photo,None,preferred))
        rid=cur.lastrowid
        db.execute("UPDATE repairs SET tracking=? WHERE id=?",(f"BB-{rid:06d}",rid))
        db.execute("INSERT INTO status_history(repair_id,from_status,to_status,changed_by) VALUES(?,NULL,'Pending review',?)",(rid,g.user['id']))
    flash(f'Request BB-{rid:06d} submitted.')
    return redirect(url_for('dashboard' if g.user['role']=='customer' else 'queue'))
@app.get('/dashboard')
@require('customer')
def dashboard():
    with get_connection() as db: repairs=db.execute('SELECT * FROM repairs WHERE user_id=? ORDER BY id DESC',(g.user['id'],)).fetchall()
    return render_template('dashboard.html',repairs=repairs)
@app.get('/queue')
@require('admin')
def queue():
    with get_connection() as db: repairs=db.execute('SELECT * FROM repairs ORDER BY id DESC').fetchall()
    from datetime import date
    today=date.today().isoformat()
    def overdue(r):
        try: return r['status'] in ('Pending review','Accepted','In progress') and date.fromisoformat(r['preferred_day'] or '') < date.today()
        except ValueError: return False
    groups={'Requested':[r for r in repairs if r['status']=='Pending review'], 'In progress':[r for r in repairs if r['status'] in ('Accepted','In progress')], 'Completed':[r for r in repairs if r['status']=='Completed'], 'Overdue':[r for r in repairs if overdue(r)], 'Declined':[r for r in repairs if r['status']=='Declined']}
    stage=request.args.get('stage','Requested'); q=request.args.get('q','').strip().lower()
    if stage not in groups: stage='Requested'
    visible=[r for r in groups[stage] if not q or q in ' '.join(str(r[k] or '') for k in ('rider','tracking','problem','id')).lower()]
    return render_template('queue.html',groups=groups,visible=visible,stage=stage,q=q,today=date.today().strftime('%A, %B %d'))

def get_repair(rid):
    with get_connection() as db: r=db.execute('SELECT * FROM repairs WHERE id=?',(rid,)).fetchone()
    if not r or (g.user['role']!='admin' and r['user_id']!=g.user['id']): abort(404)
    return r
@app.get('/repair/<int:repair_id>')
@require()
def repair_detail(repair_id):
    r=get_repair(repair_id)
    with get_connection() as db:
        history=db.execute('SELECT h.from_status,h.to_status,h.changed_at,u.name AS who FROM status_history h LEFT JOIN users u ON u.id=h.changed_by WHERE h.repair_id=? ORDER BY h.id',(repair_id,)).fetchall()
    return render_template('detail.html',repair=r,history=history)
@app.get('/repair/<int:repair_id>/photo')
@require()
def photo( repair_id):
    r=get_repair(repair_id)
    if not r['photo']: abort(404)
    return send_file(io.BytesIO(r['photo']),mimetype='image/jpeg',max_age=0)
@app.route('/repair/<int:repair_id>/edit',methods=['GET','POST'])
@require('customer')
def edit(repair_id):
    r=get_repair(repair_id)
    if r['status']!='Pending review': abort(403)
    if request.method=='POST':
        rider,bike,problem,day,service,estimate,photo,preferred=fields()
        with get_connection() as db: db.execute("UPDATE repairs SET rider=?,bike_type=?,problem=?,preferred_day=?,service=?,estimate=?,photo=COALESCE(?,photo),preferred_payment=? WHERE id=? AND status='Pending review'",(rider,bike,problem,day,service,estimate,photo,preferred,repair_id))
        return redirect(url_for('repair_detail',repair_id=repair_id))
    return render_template('edit.html',repair=r)
@app.post('/repair/<int:repair_id>/status')
@require('admin')
def update_status(repair_id):
    r=get_repair(repair_id); new=request.form.get('status','')
    if new not in STATUS_RULES.get(r['status'],()): abort(400,'Invalid status change.')
    with get_connection() as db:
        changed=db.execute('UPDATE repairs SET status=? WHERE id=? AND status=?',(new,repair_id,r['status'])).rowcount
        # Only log it if the update actually happened (another tab may have changed it first).
        if changed: db.execute('INSERT INTO status_history(repair_id,from_status,to_status,changed_by) VALUES(?,?,?,?)',(repair_id,r['status'],new,g.user['id']))
    return redirect(url_for('repair_detail',repair_id=repair_id))
@app.post('/repair/<int:repair_id>/payment')
@require('admin')
def payment(repair_id):
    r=get_repair(repair_id)
    method=request.form.get('method')
    from decimal import Decimal, InvalidOperation
    try:
        amount=Decimal(request.form.get('amount',''))
        if not amount.is_finite() or amount<=0 or amount>100000 or amount*100 != int(amount*100): raise ValueError()
    except (InvalidOperation, ValueError, OverflowError): abort(400,'Invalid payment amount.')
    if r['status']!='Completed' or method not in ('Cash','Card'): abort(400)
    with get_connection() as db:
        db.execute("UPDATE repairs SET payment_method=?,paid_amount=?,paid_date=date('now') WHERE id=? AND paid_amount IS NULL",(method,int(amount*100),repair_id))
    return redirect(url_for('repair_detail',repair_id=repair_id))
@app.get('/analytics')
@require('admin')
def analytics():
    from collections import defaultdict
    with get_connection() as db:
        repairs=db.execute("SELECT * FROM repairs WHERE status='Completed'").fetchall()
    months=defaultdict(int); methods={k:{'amount':0,'count':0} for k in ('Card','Cash','Other')}; breakdown=defaultdict(lambda:{'amount':0,'count':0})
    total=0; paid_count=0
    for r in repairs:
        if r['paid_amount'] is None: continue
        amount=r['paid_amount']; total+=amount; paid_count+=1
        months[(r['paid_date'] or 'Unknown')[:7]]+=amount
        method=methods.get(r['payment_method'],methods['Other']); method['amount']+=amount; method['count']+=1
        names=(r['service'] or 'Other / inspection').split(' | ')
        weights=[max(0,SERVICES.get(n,0)) for n in names]; denom=sum(weights)
        shares=[int(amount*w/denom) if denom else amount//len(names) for w in weights]; shares[-1]+=amount-sum(shares)
        for name,share in zip(names,shares): breakdown[name]['amount']+=share; breakdown[name]['count']+=1
    rows=sorted(months.items()); peak=max([v for _,v in rows]+[1]); points=[(40+(i*500/max(1,len(rows)-1) if len(rows)>1 else 250),180-140*v/peak) for i,(_,v) in enumerate(rows)]
    colors=['#24483b','#e88d55','#8ba58e','#b99b68','#527b77','#a95b42']; slices=[]; cursor=0
    for i,(name,data) in enumerate(sorted(breakdown.items())):
        end=cursor+100*data['amount']/total if total else cursor
        slices.append(dict(name=name,amount=data['amount'],count=data['count'],share=end-cursor,color=colors[i%len(colors)],start=cursor,end=end)); cursor=end
    gradient=', '.join(f"{x['color']} {x['start']}% {x['end']}%" for x in slices)
    return render_template('analytics.html',total=total,completed=len(repairs),paid_count=paid_count,average=total/paid_count if paid_count else 0,rows=rows,points=points,peak=peak,methods=methods,slices=slices,gradient=gradient)
