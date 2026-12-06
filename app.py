"""Flask application with environment-based configuration and hashed passwords."""
import os
import hmac
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask_mysqldb import MySQL, MySQLdb
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
secret = os.environ.get("FLASK_SECRET_KEY")
if not secret:
    raise RuntimeError("FLASK_SECRET_KEY must be set to a new, random value.")
app.secret_key = secret
app.config.update(
    MYSQL_HOST=os.environ.get("MYSQL_HOST", "localhost"),
    MYSQL_USER=os.environ.get("MYSQL_USER", ""),
    MYSQL_PASSWORD=os.environ.get("MYSQL_PASSWORD", ""),
    MYSQL_DB=os.environ.get("MYSQL_DB", "flaskApp"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("FLASK_COOKIE_SECURE", "true").lower() == "true",
)
if not app.config["MYSQL_USER"] or not app.config["MYSQL_PASSWORD"]:
    raise RuntimeError("MYSQL_USER and MYSQL_PASSWORD must be set in the environment.")
mysql = MySQL(app)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/club1")
def club1():
    return render_template("club1.html")


@app.route("/club2")
def club2():
    return render_template("club2.html")


@app.route("/club3")
def club3():
    return render_template("club3.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


def create_user(email, password):
    email = (email or "").strip().lower()
    if not email or not password or len(password) < 12:
        abort(400, description="Enter an email and a password of at least 12 characters.")
    hashed = generate_password_hash(password)
    cursor = mysql.connection.cursor()
    try:
        cursor.execute("INSERT INTO user(email,password) VALUES(%s,%s)", (email, hashed))
        mysql.connection.commit()
    finally:
        cursor.close()
    return email


@app.route("/formOutput", methods=["POST"])
def formOutput():
    password = request.form.get("psw", "")
    if password != request.form.get("psw-repeat", ""):
        abort(400, description="Passwords do not match.")
    email = create_user(request.form.get("email"), password)
    return render_template("formOutput.html", email=email)


@app.route("/new", methods=["GET", "POST"])
def new_user():
    if request.method == "POST":
        create_user(request.form.get("one"), request.form.get("two"))
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("emailid") or "").strip().lower()
        password = request.form.get("password") or ""
        cursor = mysql.connection.cursor(MySQLdb.cursors.DictCursor)
        try:
            cursor.execute("SELECT * FROM user WHERE email = %s", (email,))
            account = cursor.fetchone()
            stored = str(account.get("password") or "") if account else ""
            is_hash = stored.startswith(("scrypt:", "pbkdf2:"))
            verified = check_password_hash(stored, password) if is_hash else (
                bool(stored) and hmac.compare_digest(stored, password)
            )
            if not verified:
                abort(401, description="Invalid email or password.")
            if not is_hash:
                # Upgrade a legacy plaintext value immediately after a successful login.
                cursor.execute(
                    "UPDATE user SET password = %s WHERE email = %s AND password = %s",
                    (generate_password_hash(password), email, stored),
                )
                mysql.connection.commit()
            session.clear()
            session["loginsuccess"] = True
        finally:
            cursor.close()
        return redirect(url_for("loginlandingpage"))
    return render_template("login.html")


@app.route("/new/loginlandingpage")
def loginlandingpage():
    if not session.get("loginsuccess"):
        return redirect(url_for("login"))
    return render_template("loginlandingpage.html")


@app.route("/new/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.route("/user")
def user():
    # The old endpoint exposed database user records, including password values.
    abort(404)


if __name__ == "__main__":
    app.run(debug=False)
