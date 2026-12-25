import os, sqlite3
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.abspath(os.path.dirname(__file__))
DB = os.path.join(BASE, 'stitchora.db')
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-secret-key-before-deployment')
app.config['DATABASE'] = DB

def db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys = ON')
    return g.db

@app.teardown_appcontext
def close_db(_=None):
    conn = g.pop('db', None)
    if conn is not None: conn.close()

def init_db():
    c = db()
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('customer','tailor','admin')),phone TEXT DEFAULT '',specialty TEXT DEFAULT '',created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS measurements(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER UNIQUE NOT NULL,chest TEXT,waist TEXT,shoulder TEXT,sleeve TEXT,length TEXT,notes TEXT,FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT,customer_id INTEGER NOT NULL,tailor_id INTEGER,design TEXT NOT NULL,service TEXT NOT NULL,appointment_date TEXT NOT NULL,delivery_date TEXT,measurements TEXT,notes TEXT,status TEXT DEFAULT 'Pending',created_at TEXT DEFAULT CURRENT_TIMESTAMP,FOREIGN KEY(customer_id) REFERENCES users(id),FOREIGN KEY(tailor_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY AUTOINCREMENT,order_id INTEGER NOT NULL,user_id INTEGER NOT NULL,rating INTEGER NOT NULL,comment TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP,UNIQUE(order_id,user_id),FOREIGN KEY(order_id) REFERENCES orders(id),FOREIGN KEY(user_id) REFERENCES users(id));
    ''')
    # Demo accounts are added only when absent.
    demos=[('Customer Demo','customer@stitchora.com','customer123','customer','',''),('Tailor Demo','tailor@stitchora.com','tailor123','tailor','9876543210','Blouse & Designer Wear'),('Admin Demo','admin@stitchora.com','admin123','admin','','')]
    for name,email,pw,role,phone,spec in demos:
        if not c.execute('SELECT id FROM users WHERE email=?',(email,)).fetchone():
            c.execute('INSERT INTO users(name,email,password,role,phone,specialty) VALUES(?,?,?,?,?,?)',(name,email,generate_password_hash(pw),role,phone,spec))
    c.commit()

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapped(*a,**kw):
            if not session.get('user_id'):
                flash('Please log in to continue.','warning'); return redirect(url_for('login'))
            if role and session.get('role') != role:
                flash('You do not have permission to view that page.','warning'); return redirect(url_for('dashboard'))
            return fn(*a,**kw)
        return wrapped
    return deco

@app.context_processor
def inject_user(): return {'current_user': session}

@app.route('/')
def home():
    designs=[('Classic Boat Neck','Elegant, timeless blouse styling','/static/images/boat-neck.jpg'),('Festive Embroidery','Detailed festive-inspired design','/static/images/festive-embroidery.jpg'),('Modern Minimal','Clean lines for everyday elegance','/static/images/modern-neck.jpg')]
    return render_template('home.html',designs=designs)

@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); pw=request.form.get('password',''); role=request.form.get('role','customer'); phone=request.form.get('phone','').strip(); specialty=request.form.get('specialty','').strip()
        if not name or not email or len(pw)<6 or role not in ('customer','tailor'):
            flash('Enter all required details. Password must contain at least 6 characters.','danger')
        else:
            try:
                db().execute('INSERT INTO users(name,email,password,role,phone,specialty) VALUES(?,?,?,?,?,?)',(name,email,generate_password_hash(pw),role,phone,specialty)); db().commit()
                flash('Registration successful. Please log in.','success'); return redirect(url_for('login'))
            except sqlite3.IntegrityError: flash('This email is already registered.','danger')
    return render_template('auth.html',mode='register')

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        email=request.form.get('email','').strip().lower(); pw=request.form.get('password','')
        u=db().execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
        if u and check_password_hash(u['password'],pw):
            session.clear(); session.update(user_id=u['id'],name=u['name'],email=u['email'],role=u['role']); return redirect(url_for('dashboard'))
        flash('Incorrect email or password. Please try again.','danger')
    return render_template('auth.html',mode='login')

@app.route('/logout')
def logout(): session.clear(); flash('You have been logged out.','success'); return redirect(url_for('home'))

@app.route('/dashboard')
@login_required()
def dashboard():
    c=db(); role=session['role']; uid=session['user_id']
    if role=='customer':
        orders=c.execute('SELECT o.*,u.name tailor_name FROM orders o LEFT JOIN users u ON u.id=o.tailor_id WHERE o.customer_id=? ORDER BY o.id DESC',(uid,)).fetchall()
        stats={'total':len(orders),'pending':sum(x['status'] in ('Pending','Accepted','In Progress') for x in orders),'completed':sum(x['status']=='Delivered' for x in orders)}
        return render_template('dashboard.html',orders=orders,stats=stats,tailors=[],users=[])
    if role=='tailor':
        orders=c.execute('SELECT o.*,u.name customer_name FROM orders o JOIN users u ON u.id=o.customer_id WHERE o.tailor_id=? OR o.tailor_id IS NULL ORDER BY o.id DESC',(uid,)).fetchall()
        return render_template('dashboard.html',orders=orders,stats={'total':len(orders),'pending':sum(x['status']=='Pending' for x in orders),'completed':sum(x['status']=='Delivered' for x in orders)},tailors=[],users=[])
    orders=c.execute('SELECT o.*,u.name customer_name,t.name tailor_name FROM orders o JOIN users u ON u.id=o.customer_id LEFT JOIN users t ON t.id=o.tailor_id ORDER BY o.id DESC').fetchall()
    users=c.execute('SELECT id,name,email,role,phone,specialty FROM users ORDER BY role,name').fetchall()
    return render_template('dashboard.html',orders=orders,stats={'total':len(orders),'pending':sum(x['status'] not in ('Delivered','Cancelled') for x in orders),'completed':sum(x['status']=='Delivered' for x in orders)},tailors=c.execute("SELECT id,name,specialty FROM users WHERE role='tailor'").fetchall(),users=users)

@app.route('/book',methods=['GET','POST'])
@login_required('customer')
def book():
    if request.method=='POST':
        design=request.form.get('design','Custom Design').strip(); service=request.form.get('service','Stitching'); date=request.form.get('appointment_date',''); delivery=request.form.get('delivery_date',''); notes=request.form.get('notes','').strip()
        if not date: flash('Please choose an appointment date.','danger')
        else:
            db().execute('INSERT INTO orders(customer_id,design,service,appointment_date,delivery_date,notes) VALUES(?,?,?,?,?,?)',(session['user_id'],design,service,date,delivery,notes)); db().commit(); flash('Your appointment request has been placed!','success'); return redirect(url_for('dashboard'))
    return render_template('book.html')

@app.route('/measurements',methods=['GET','POST'])
@login_required('customer')
def measurements():
    c=db(); uid=session['user_id']; old=c.execute('SELECT * FROM measurements WHERE user_id=?',(uid,)).fetchone()
    if request.method=='POST':
        vals=[request.form.get(k,'').strip() for k in ('chest','waist','shoulder','sleeve','length','notes')]
        c.execute('INSERT INTO measurements(user_id,chest,waist,shoulder,sleeve,length,notes) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET chest=excluded.chest,waist=excluded.waist,shoulder=excluded.shoulder,sleeve=excluded.sleeve,length=excluded.length,notes=excluded.notes',(uid,*vals)); c.commit(); flash('Measurements saved.','success'); return redirect(url_for('measurements'))
    return render_template('measurements.html',m=old)

@app.route('/order/<int:order_id>/update',methods=['POST'])
@login_required()
def update_order(order_id):
    c=db(); o=c.execute('SELECT * FROM orders WHERE id=?',(order_id,)).fetchone()
    if not o: flash('Order not found.','danger'); return redirect(url_for('dashboard'))
    role=session['role']; uid=session['user_id']
    if role=='customer' or (role=='tailor' and o['tailor_id'] not in (None,uid)):
        flash('You cannot update this order.','danger'); return redirect(url_for('dashboard'))
    status=request.form.get('status',o['status']); allowed=['Pending','Accepted','In Progress','Ready for Pickup','Delivered','Cancelled']
    if status not in allowed: status=o['status']
    tailor_id=request.form.get('tailor_id') if role=='admin' else (uid if role=='tailor' else o['tailor_id'])
    if tailor_id=='': tailor_id=None
    c.execute('UPDATE orders SET status=?,tailor_id=? WHERE id=?',(status,tailor_id,order_id)); c.commit(); flash('Order updated.','success'); return redirect(url_for('dashboard'))

@app.route('/order/<int:order_id>/feedback',methods=['POST'])
@login_required('customer')
def feedback(order_id):
    rating=request.form.get('rating',type=int); comment=request.form.get('comment','').strip()
    own=db().execute("SELECT id FROM orders WHERE id=? AND customer_id=? AND status='Delivered'",(order_id,session['user_id'])).fetchone()
    if own and rating in range(1,6):
        db().execute('INSERT INTO feedback(order_id,user_id,rating,comment) VALUES(?,?,?,?) ON CONFLICT(order_id,user_id) DO UPDATE SET rating=excluded.rating,comment=excluded.comment',(order_id,session['user_id'],rating,comment)); db().commit(); flash('Thank you for your feedback!','success')
    else: flash('Feedback is available after delivery.','warning')
    return redirect(url_for('dashboard'))

@app.route('/tailors')
def tailors(): return render_template('tailors.html',tailors=db().execute("SELECT name,specialty,phone FROM users WHERE role='tailor' ORDER BY name").fetchall())

@app.route('/health')
def health(): return {'status':'ok','app':'STITCHORA'}

with app.app_context(): init_db()

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
