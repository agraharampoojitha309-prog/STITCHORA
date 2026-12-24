import os
import sqlite3
from functools import wraps
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "stitchora-local-demo-change-before-deployment")
DB_PATH = os.path.join(os.path.dirname(__file__), "stitchora.db")

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL, role TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS tailor_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL,
            phone TEXT, shop_name TEXT, shop_address TEXT,
            specialization TEXT, experience TEXT, description TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS measurements (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER UNIQUE NOT NULL,
            chest TEXT, waist TEXT, shoulder TEXT, sleeve TEXT,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL, tailor_id INTEGER,
            service TEXT NOT NULL, appointment_date TEXT NOT NULL,
            measurements TEXT, notes TEXT, status TEXT DEFAULT 'Pending',
            delivery_address TEXT, delivery_status TEXT DEFAULT 'Not assigned',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES users(id),
            FOREIGN KEY(tailor_id) REFERENCES users(id)
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL, booking_id INTEGER,
            rating INTEGER NOT NULL, comment TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(customer_id) REFERENCES users(id),
            FOREIGN KEY(booking_id) REFERENCES bookings(id)
        )""")

        demos = [
            ("Customer Demo", "customer@example.com", "Customer123!", "customer"),
            ("Tailor Demo", "tailor@example.com", "Tailor123!", "tailor"),
            ("Delivery Demo", "delivery@example.com", "Delivery123!", "delivery"),
            ("Admin Demo", "admin@example.com", "Admin123!", "admin"),
        ]
        for name, email, password, role in demos:
            if not con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
                con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                            (name, email, generate_password_hash(password), role))

def login_required(role=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You do not have permission to open that page.", "error")
                return redirect(url_for("dashboard"))
            return fn(*args, **kwargs)
        return wrapper
    return decorator

@app.context_processor
def inject_globals():
    lang = session.get("lang", "en")
    labels = {
        "en": {"home":"Home","dashboard":"Dashboard","login":"Login","register":"Get started","logout":"Logout",
               "welcome":"A perfect fit starts here.","tagline":"Your tailoring, appointments and order updates — beautifully organised in one place.",
               "dashboard_title":"Welcome back","save":"Save details","feedback":"Feedback","measurements":"Measurements",
               "profile":"Tailor profile","book":"Book an appointment","orders":"Your orders"},
        "te": {"home":"హోమ్","dashboard":"డాష్‌బోర్డ్","login":"లాగిన్","register":"ప్రారంభించండి","logout":"లాగౌట్",
               "welcome":"మీకు సరిపోయే స్టైల్ ఇక్కడ మొదలవుతుంది.","tagline":"మీ టైలరింగ్ అపాయింట్‌మెంట్లు, ఆర్డర్లు ఒకే చోట సులభంగా.",
               "dashboard_title":"తిరిగి స్వాగతం","save":"వివరాలు సేవ్ చేయండి","feedback":"అభిప్రాయం","measurements":"కొలతలు",
               "profile":"టైలర్ ప్రొఫైల్","book":"అపాయింట్‌మెంట్ బుక్ చేయండి","orders":"మీ ఆర్డర్లు"}
    }
    return {"t": labels[lang], "lang": lang, "today": date.today().isoformat()}

@app.route("/language/<code>")
def language(code):
    session["lang"] = "te" if code == "te" else "en"
    return redirect(request.referrer or url_for("home"))

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "customer")
        if role not in ("customer", "tailor", "delivery"):
            flash("Please select a valid account type.", "error")
        elif not name or "@" not in email or len(password) < 8:
            flash("Enter your name, a valid email and a password with at least 8 characters.", "error")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                                (name, email, generate_password_hash(password), role))
                flash("Your account is ready. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("This email is already registered. Please log in instead.", "error")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"], lang="en")
            flash("Welcome to your STITCHORA workspace.", "success")
            return redirect(url_for("dashboard"))
        flash("Email or password is incorrect. Please try again.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out successfully.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required()
def dashboard():
    role = session["role"]
    user_id = session["user_id"]
    with db() as con:
        if role == "customer":
            bookings = con.execute("""SELECT b.*, tu.name AS tailor_name, tp.shop_name AS tailor_shop
                FROM bookings b LEFT JOIN users tu ON b.tailor_id=tu.id
                LEFT JOIN tailor_profiles tp ON tp.user_id=tu.id
                WHERE b.customer_id=? ORDER BY b.id DESC""", (user_id,)).fetchall()
        elif role == "tailor":
            bookings = con.execute("""SELECT b.*, cu.name AS customer_name, cu.email AS customer_email,
                m.chest AS customer_chest, m.waist AS customer_waist,
                m.shoulder AS customer_shoulder, m.sleeve AS customer_sleeve
                FROM bookings b JOIN users cu ON b.customer_id=cu.id
                LEFT JOIN measurements m ON m.user_id=cu.id
                WHERE b.tailor_id=? OR b.tailor_id IS NULL ORDER BY b.id DESC""", (user_id,)).fetchall()
        elif role == "delivery":
            bookings = con.execute("""SELECT b.*, cu.name AS customer_name, cu.email AS customer_email
                FROM bookings b JOIN users cu ON b.customer_id=cu.id
                WHERE b.status IN ('Ready for Pickup','Delivered')
                ORDER BY b.id DESC""").fetchall()
        else:
            bookings = con.execute("""SELECT b.*, cu.name AS customer_name, cu.email AS customer_email
                FROM bookings b JOIN users cu ON b.customer_id=cu.id ORDER BY b.id DESC""").fetchall()

        profile = con.execute("SELECT * FROM tailor_profiles WHERE user_id=?", (user_id,)).fetchone()
        measure = con.execute("SELECT * FROM measurements WHERE user_id=?", (user_id,)).fetchone()
        feedbacks = con.execute("""SELECT f.*, u.name FROM feedback f JOIN users u ON f.customer_id=u.id
            ORDER BY f.id DESC LIMIT 10""").fetchall() if role in ("tailor", "admin") else []
        stats = {
            "total": len(bookings),
            "pending": sum(1 for b in bookings if b["status"] == "Pending"),
            "completed": sum(1 for b in bookings if b["status"] == "Delivered")
        }
        if role == "admin":
            stats["customers"] = con.execute("SELECT COUNT(*) FROM users WHERE role='customer'").fetchone()[0]
            stats["tailors"] = con.execute("SELECT COUNT(*) FROM users WHERE role='tailor'").fetchone()[0]
    return render_template("dashboard.html", bookings=bookings, profile=profile,
                           measure=measure, feedbacks=feedbacks, stats=stats)

@app.route("/book", methods=["GET", "POST"])
@login_required("customer")
def book():
    if request.method == "POST":
        service = request.form.get("service", "").strip()
        appointment_date = request.form.get("appointment_date", "")
        if not service or not appointment_date:
            flash("Please select a service and appointment date.", "error")
        elif appointment_date < date.today().isoformat():
            flash("Please choose today or a future date.", "error")
        else:
            with db() as con:
                con.execute("""INSERT INTO bookings(customer_id,service,appointment_date,measurements,notes,delivery_address)
                    VALUES(?,?,?,?,?,?)""", (session["user_id"], service, appointment_date,
                    request.form.get("measurements", "").strip(), request.form.get("notes", "").strip(),
                    request.form.get("delivery_address", "").strip()))
            flash("Your appointment request has been submitted.", "success")
            return redirect(url_for("dashboard"))
    return render_template("book.html")

@app.route("/measurements", methods=["GET", "POST"])
@login_required("customer")
def measurements():
    with db() as con:
        existing = con.execute("SELECT * FROM measurements WHERE user_id=?", (session["user_id"],)).fetchone()
        if request.method == "POST":
            vals = tuple(request.form.get(k, "").strip() for k in ("chest", "waist", "shoulder", "sleeve"))
            con.execute("""INSERT INTO measurements(user_id,chest,waist,shoulder,sleeve)
                VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET chest=excluded.chest,
                waist=excluded.waist, shoulder=excluded.shoulder, sleeve=excluded.sleeve,
                updated_at=CURRENT_TIMESTAMP""", (session["user_id"], *vals))
            flash("Your measurements have been saved.", "success")
            return redirect(url_for("dashboard"))
    return render_template("measurements.html", measure=existing)

@app.route("/tailor-profile", methods=["GET", "POST"])
@login_required("tailor")
def tailor_profile():
    with db() as con:
        if request.method == "POST":
            fields = tuple(request.form.get(k, "").strip() for k in
                           ("phone", "shop_name", "shop_address", "specialization", "experience", "description"))
            con.execute("""INSERT INTO tailor_profiles(user_id,phone,shop_name,shop_address,specialization,experience,description)
                VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET phone=excluded.phone,
                shop_name=excluded.shop_name, shop_address=excluded.shop_address,
                specialization=excluded.specialization, experience=excluded.experience,
                description=excluded.description""", (session["user_id"], *fields))
            flash("Your tailor profile has been updated.", "success")
            return redirect(url_for("dashboard"))
        profile = con.execute("SELECT * FROM tailor_profiles WHERE user_id=?", (session["user_id"],)).fetchone()
    return render_template("tailor_profile.html", profile=profile)

@app.route("/booking/<int:booking_id>/status", methods=["POST"])
@login_required()
def update_status(booking_id):
    if session["role"] not in ("tailor", "admin"):
        flash("Only a tailor or admin can update order progress.", "error")
        return redirect(url_for("dashboard"))
    status = request.form.get("status")
    allowed = ("Pending", "Accepted", "Stitching", "Ready for Pickup", "Delivered")
    if status not in allowed:
        flash("Invalid order status.", "error")
        return redirect(url_for("dashboard"))
    with db() as con:
        booking = con.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
        if not booking:
            flash("Order not found.", "error")
        elif session["role"] == "tailor" and booking["tailor_id"] not in (None, session["user_id"]):
            flash("This order belongs to another tailor.", "error")
        else:
            con.execute("UPDATE bookings SET status=?, tailor_id=COALESCE(tailor_id, ?) WHERE id=?",
                        (status, session["user_id"] if session["role"] == "tailor" else None, booking_id))
            flash("Order progress updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/booking/<int:booking_id>/delivery", methods=["POST"])
@login_required("delivery")
def delivery_status(booking_id):
    status = request.form.get("delivery_status")
    allowed = ("Picked up", "Out for delivery", "Delivered")
    if status not in allowed:
        flash("Invalid delivery status.", "error")
    else:
        with db() as con:
            con.execute("UPDATE bookings SET delivery_status=? WHERE id=?", (status, booking_id))
        flash("Delivery progress updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/feedback", methods=["GET", "POST"])
@login_required("customer")
def feedback():
    if request.method == "POST":
        try:
            rating = int(request.form.get("rating", "5"))
        except ValueError:
            rating = 0
        comment = request.form.get("comment", "").strip()
        if rating not in range(1, 6):
            flash("Please choose a rating from 1 to 5.", "error")
        else:
            with db() as con:
                con.execute("INSERT INTO feedback(customer_id,rating,comment) VALUES(?,?,?)",
                            (session["user_id"], rating, comment))
            flash("Thank you for sharing your feedback.", "success")
            return redirect(url_for("dashboard"))
    return render_template("feedback.html")

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
