# User Registration & Login

A Flask app that registers users, verifies their email with a one-time password (OTP), and manages login sessions with PostgreSQL.

## Features

- Registration with server-side email validation and duplicate checks
- Passwords hashed with bcrypt
- 6-digit email OTP that expires after 5 minutes, with a 30-second resend cooldown
- Login by email or username, only after the email is verified
- Session-based welcome page, JSON user endpoint and logout

## Tech stack

Python, Flask, PostgreSQL (psycopg2), bcrypt, SMTP, HTML/CSS/JavaScript

## Getting started

You need Python 3.9+, a running PostgreSQL server and an SMTP account.

```bash
git clone https://github.com/yashp1811/User-Registration-Login.git
cd User-Registration-Login
pip install -r requirements.txt

createdb registration
psql registration -f schema.sql

cp .env.example .env   # then fill in the values
python app.py
```

The app runs at <http://localhost:5000>.

## Configuration

All settings are read from environment variables or a local `.env` file, which is git-ignored.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Signs session cookies |
| `DATABASE_URL` | PostgreSQL connection string |
| `SMTP_HOST`, `SMTP_PORT` | Mail server (default: Outlook, port 587) |
| `SMTP_USER`, `SMTP_PASSWORD` | Mail account that sends the OTP |
| `FLASK_DEBUG` | Set to `1` for debug mode in development |

## Routes

| Route | Method | Description |
| --- | --- | --- |
| `/`, `/register` | GET, POST | Registration form and submission |
| `/verify_otp` | GET, POST | Enter and check the OTP |
| `/resend_otp` | POST | Send a new OTP |
| `/login` | GET, POST | Log in |
| `/welcome` | GET | Signed-in user's page |
| `/user_info` | GET | Signed-in user as JSON |
| `/logout` | POST | End the session |

## Limitations

This is a learning project. Before production use it would need CSRF protection, rate limiting on login and OTP attempts, and a production WSGI server.

## License

[MIT](LICENSE)
