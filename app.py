"""User registration and login with email OTP verification."""
import os
import re
import secrets
import smtplib
import string
from datetime import datetime, timedelta
from email.mime.text import MIMEText

import bcrypt
import psycopg2
from dotenv import load_dotenv
from flask import (Flask, jsonify, redirect, render_template, request, session,
                   url_for)

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

OTP_VALIDITY = timedelta(minutes=5)
OTP_RESEND_COOLDOWN = timedelta(seconds=30)
EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def query(sql, params=(), fetch=False):
    """Run one statement in its own connection and optionally return one row."""
    conn = psycopg2.connect(os.environ["DATABASE_URL"])
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if fetch else None
    finally:
        conn.close()


def generate_otp():
    return "".join(secrets.choice(string.digits) for _ in range(6))


def send_otp(email, otp):
    sender = os.environ["SMTP_USER"]
    msg = MIMEText(f"Your OTP for registration is: {otp}", "plain")
    msg["From"] = sender
    msg["To"] = email
    msg["Subject"] = "Your OTP for Registration"

    host = os.environ.get("SMTP_HOST", "smtp.office365.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(sender, os.environ["SMTP_PASSWORD"])
        server.send_message(msg)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("index.html")

    email = request.form["email"].strip().lower()
    username = request.form["username"].strip()
    password = request.form["password"]

    if password != request.form["confirm-password"]:
        return "Passwords do not match", 400
    if not EMAIL_PATTERN.match(email):
        return "Invalid email format", 400
    if query("SELECT 1 FROM users WHERE email = %s OR username = %s",
             (email, username), fetch=True):
        return "User with same email or username already exists", 400

    password_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    otp = generate_otp()
    query("INSERT INTO users (email, username, password_hash, otp, otp_created_at) "
          "VALUES (%s, %s, %s, %s, %s)",
          (email, username, password_hash, otp, datetime.now()))

    session["pending_email"] = email
    send_otp(email, otp)
    return redirect(url_for("verify_otp"))


@app.route("/verify_otp", methods=["GET", "POST"])
def verify_otp():
    email = session.get("pending_email")
    if not email:
        return redirect(url_for("register"))
    if request.method == "GET":
        return render_template("otp_verification.html")

    row = query("SELECT otp, otp_created_at, email_verified FROM users WHERE email = %s",
                (email,), fetch=True)
    if not row:
        return "User not registered", 400
    stored_otp, created_at, verified = row
    if verified:
        return "Email already verified", 400
    if datetime.now() - created_at > OTP_VALIDITY:
        return "OTP expired, please request a new one", 400
    if not secrets.compare_digest(request.form["otp"].strip().encode(), stored_otp.encode()):
        return "Invalid OTP", 400

    query("UPDATE users SET email_verified = TRUE, otp = NULL WHERE email = %s", (email,))
    session.pop("pending_email")
    return redirect(url_for("login"))


@app.route("/resend_otp", methods=["POST"])
def resend_otp():
    email = session.get("pending_email")
    if not email:
        return jsonify(error="Email not found in session"), 400

    row = query("SELECT otp_created_at FROM users WHERE email = %s AND NOT email_verified",
                (email,), fetch=True)
    if not row:
        return jsonify(error="No registration waiting for verification"), 400
    if datetime.now() - row[0] < OTP_RESEND_COOLDOWN:
        return jsonify(error="Please wait before requesting a new OTP"), 429

    otp = generate_otp()
    query("UPDATE users SET otp = %s, otp_created_at = %s WHERE email = %s",
          (otp, datetime.now(), email))
    send_otp(email, otp)
    return jsonify(message="OTP resent successfully")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    identifier = request.form["email"].strip()
    row = query("SELECT id, password_hash, email_verified FROM users "
                "WHERE email = %s OR username = %s",
                (identifier.lower(), identifier), fetch=True)
    if not row or not bcrypt.checkpw(request.form["password"].encode(), row[1].encode()):
        return "Invalid credentials", 400
    if not row[2]:
        return "Please verify your email before logging in", 403

    session["user_id"] = row[0]
    return redirect(url_for("welcome"))


def current_user():
    if "user_id" not in session:
        return None
    row = query("SELECT username, email FROM users WHERE id = %s",
                (session["user_id"],), fetch=True)
    return {"username": row[0], "email": row[1]} if row else None


@app.route("/welcome")
def welcome():
    user = current_user()
    if not user:
        return redirect(url_for("login"))
    return render_template("welcome.html", **user)


@app.route("/user_info")
def user_info():
    user = current_user()
    if not user:
        return jsonify(message="User not logged in"), 401
    return jsonify(user)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
