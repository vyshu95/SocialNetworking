from flask import Flask, render_template, request, redirect, url_for, session, send_from_directory
import pyodbc
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = "yoursecretkey"

# Upload folder
UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# DB connection
conn_str = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=socialdb;"
    "UID=sa;"
    "PWD=YourPassword"
)

def get_db_connection():
    return pyodbc.connect(conn_str)

# --- LOGIN PAGE ---
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, designation FROM users WHERE username=? AND password=?", (username, password))
        user = cursor.fetchone()
        conn.close()
        if user:
            session["user_id"] = user[0]
            designation = user[1].lower()
            if "admintech-network engineer" in designation:
                session["role"] = "Admin"
            elif "tech - software developer" in designation:
                session["role"] = "Tech"
            else:
                session["role"] = "User"
            return redirect(url_for("home"))
    return render_template("login.html")

# --- HOME PAGE ---
@app.route("/home")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, filename, visibility FROM images WHERE visibility='public'")
    images = cursor.fetchall()
    conn.close()
    return render_template("home.html", role=session["role"], images=images)

# --- UPLOAD IMAGE ---
@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        file = request.files["image"]
        visibility = request.form["visibility"]
        if file:
            filename = datetime.now().strftime("%Y%m%d%H%M%S") + "_" + file.filename
            filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            file.save(filepath)
            conn = get_db_connection()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO images (user_id, filename, visibility) VALUES (?, ?, ?)",
                (session["user_id"], filename, visibility)
            )
            conn.commit()
            conn.close()
            return redirect(url_for("home"))
    return render_template("upload.html")

# --- CHAT SYSTEM ---
@app.route("/chat", methods=["GET", "POST"])
def chat():
    if "user_id" not in session:
        return redirect(url_for("login"))
    conn = get_db_connection()
    cursor = conn.cursor()
    if request.method == "POST":
        recipient = request.form["recipient"]
        message = request.form["message"]
        cursor.execute("INSERT INTO messages (sender_id, recipient_id, message) VALUES (?, ?, ?)",
                       (session["user_id"], recipient, message))
        conn.commit()
    cursor.execute("""
        SELECT m.message, u.username
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.recipient_id=?
        ORDER BY m.id DESC
    """, (session["user_id"],))
    messages = cursor.fetchall()
    cursor.execute("SELECT id, username FROM users WHERE id != ?", (session["user_id"],))
    users = cursor.fetchall()
    conn.close()
    return render_template("chat.html", messages=messages, users=users)

if __name__ == "__main__":
    app.run(debug=True)
