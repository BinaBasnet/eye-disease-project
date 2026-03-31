import os
import sqlite3
import numpy as np
import json
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
from datetime import datetime

# =========================
# FLASK SETUP
# =========================
app = Flask(__name__)
app.secret_key = "your_secret_key"

# PATH CONFIG
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads")
MODEL_PATH = os.path.join(BASE_DIR, "model/eye_model.keras")
DB_PATH = os.path.join(BASE_DIR, "database/app.db")
CLASS_PATH = os.path.join(BASE_DIR, "model/class_indices.json")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# LOAD MODEL + CLASS MAP
model = load_model(MODEL_PATH)

with open(CLASS_PATH, "r") as f:
    class_indices = json.load(f)

classes = [None] * len(class_indices)
for name, idx in class_indices.items():
    classes[idx] = name

# ALLOWED FILES
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

# INIT DATABASE
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT DEFAULT 'user',
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            image TEXT,
            result TEXT,
            confidence REAL,
            date TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# =========================
# HOME
# =========================
@app.route("/")
def index():
    return render_template("index.html")

# =========================
# REGISTER USER
# =========================
@app.route("/register/user", methods=["GET", "POST"])
def register_user():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for("register_user"))

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, email, password, role)
                VALUES (?, ?, ?, ?)
            """, (username, email, hashed_password, "user"))
            conn.commit()
            conn.close()

            flash("User registration successful!")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already exists!")
            return redirect(url_for("register_user"))

    return render_template("auth/register_user.html")

# =========================
# REGISTER ADMIN
# =========================
@app.route("/register/admin", methods=["GET", "POST"])
def register_admin():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for("register_admin"))

        hashed_password = generate_password_hash(password)

        try:
            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, email, password, role)
                VALUES (?, ?, ?, ?)
            """, (username, email, hashed_password, "admin"))
            conn.commit()
            conn.close()

            flash("Admin registration successful!")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email already exists!")
            return redirect(url_for("register_admin"))

    return render_template("auth/register_admin.html")

# =========================
# LOGIN
# =========================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["username"] = user[1]
            session["role"] = user[4]

            if user[4] == "admin":
                return redirect(url_for("admin_dashboard"))
            else:
                return redirect(url_for("user_dashboard"))

        flash("Invalid email or password")
        return redirect(url_for("login"))

    return render_template("auth/login.html")

# =========================
# LOGOUT
# =========================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# =========================
# USER DASHBOARD
# =========================
@app.route("/user/dashboard")
def user_dashboard():
    if "user_id" not in session or session.get("role") != "user":
        return redirect(url_for("login"))
    return render_template("user/user_dashboard.html")

# =========================
# UPLOAD + PREDICTION
# =========================
@app.route("/user/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files.get("image")

        if not file:
            flash("No file selected!")
            return redirect(url_for("upload"))

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)

            img = image.load_img(filepath, target_size=(224, 224))
            img_array = image.img_to_array(img)
            img_array = np.expand_dims(img_array, axis=0) / 255.0

            try:
                prediction = model.predict(img_array)

                predicted_index = int(np.argmax(prediction))
                predicted_class = classes[predicted_index]
                confidence = float(np.max(prediction)) * 100

            except Exception:
                flash("Prediction failed!")
                return redirect(url_for("upload"))

            conn = sqlite3.connect(DB_PATH)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO predictions (user_id, image, result, confidence, date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                session["user_id"],
                filename,
                predicted_class,
                confidence,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))
            conn.commit()
            conn.close()

            return render_template(
                "user/result.html",
                result=predicted_class,
                confidence=confidence,
                image=filename
            )

        flash("Invalid file format!")
        return redirect(url_for("upload"))

    return render_template("user/upload.html")

# =========================
# USER HISTORY
# =========================
@app.route("/user/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM predictions WHERE user_id=?", (session["user_id"],))
    data = cursor.fetchall()
    conn.close()

    return render_template("user/history.html", predictions=data)

# =========================
# ADMIN DASHBOARD
# =========================
@app.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM predictions")
    total_predictions = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM users WHERE role='user'")
    total_normal_users = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "admin/admin_dashboard.html",
        total_users=total_users,
        total_predictions=total_predictions,
        total_normal_users=total_normal_users
    )

# =========================
# ADMIN USERS
# =========================
@app.route("/admin/users")
def admin_users():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    conn.close()

    return render_template("admin/manage_users.html", users=users)

# =========================
# DELETE USER
# =========================
@app.route("/admin/delete_user/<int:user_id>")
def delete_user(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()

    return redirect(url_for("admin_users"))

# =========================
# 🔥 NEW: ADMIN - USER PREDICTIONS (FIXED)
# =========================
@app.route("/admin/user_predictions/<int:user_id>")
def admin_user_predictions(user_id):
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("SELECT username FROM users WHERE id=?", (user_id,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return "User not found"

    username = user[0]

    cursor.execute("""
        SELECT * FROM predictions WHERE user_id=?
    """, (user_id,))
    predictions = cursor.fetchall()

    conn.close()

    return render_template(
        "admin/user_predictions.html",
        username=username,
        predictions=predictions
    )

# =========================
# ADMIN ALL PREDICTIONS
# =========================
@app.route("/admin/predictions")
def admin_predictions():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT predictions.*, users.username
        FROM predictions
        JOIN users ON predictions.user_id = users.id
    """)
    data = cursor.fetchall()
    conn.close()

    return render_template("admin/view_predictions.html", predictions=data)

# =========================
# RUN APP
# =========================
if __name__ == "__main__":
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    app.run(debug=True)