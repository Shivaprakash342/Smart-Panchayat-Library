import os, sqlite3
from datetime import date, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret-key-before-deployment")
DB_PATH = os.path.join(os.path.dirname(__file__), "library.db")

def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, register_no TEXT UNIQUE NOT NULL,
        mobile TEXT NOT NULL, address TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        book_id TEXT UNIQUE NOT NULL, name TEXT NOT NULL, author TEXT NOT NULL,
        total_qty INTEGER NOT NULL CHECK(total_qty >= 0),
        available_qty INTEGER NOT NULL CHECK(available_qty >= 0)
    );
    CREATE TABLE IF NOT EXISTS issues (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(id),
        book_id INTEGER NOT NULL REFERENCES books(id),
        issue_date TEXT NOT NULL, due_date TEXT NOT NULL,
        return_date TEXT
    );
    """)
    username = os.environ.get("LIBRARY_ADMIN_USER", "admin")
    password = os.environ.get("LIBRARY_ADMIN_PASSWORD", "ChangeMe123!")
    existing = conn.execute("SELECT id FROM admins WHERE username=?", (username,)).fetchone()
    if not existing:
        conn.execute("INSERT INTO admins(username,password_hash) VALUES(?,?)",
                     (username, generate_password_hash(password)))
    conn.commit()
    conn.close()
    init_db()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please sign in as the administrator.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/")
def home():
    total_books = db().execute("SELECT COALESCE(SUM(total_qty),0) n FROM books").fetchone()["n"]
    available = db().execute("SELECT COALESCE(SUM(available_qty),0) n FROM books").fetchone()["n"]
    return render_template("home.html", total_books=total_books, available=available)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        reg = request.form.get("register_no","").strip()
        mobile = request.form.get("mobile","").strip()
        address = request.form.get("address","").strip()
        if not all([name, reg, mobile, address]):
            flash("Please complete every field.", "danger")
        else:
            try:
                db().execute("INSERT INTO students(name,register_no,mobile,address) VALUES(?,?,?,?)",
                             (name, reg, mobile, address))
                db().commit()
                flash("Student registered successfully.", "success")
                return redirect(url_for("register"))
            except sqlite3.IntegrityError:
                flash("That register number is already registered.", "danger")
    return render_template("register.html")

@app.route("/books")
def books():
    rows = db().execute("SELECT * FROM books ORDER BY name").fetchall()
    return render_template("books.html", books=rows)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        row = db().execute("SELECT * FROM admins WHERE username=?", (username,)).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            session.clear()
            session["admin_id"] = row["id"]
            session["admin_username"] = row["username"]
            return redirect(url_for("dashboard"))
        flash("Incorrect username or password.", "danger")
    return render_template("login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def dashboard():
    conn = db()
    stats = {
        "students": conn.execute("SELECT COUNT(*) n FROM students").fetchone()["n"],
        "titles": conn.execute("SELECT COUNT(*) n FROM books").fetchone()["n"],
        "total": conn.execute("SELECT COALESCE(SUM(total_qty),0) n FROM books").fetchone()["n"],
        "issued": conn.execute("SELECT COUNT(*) n FROM issues WHERE return_date IS NULL").fetchone()["n"],
        "available": conn.execute("SELECT COALESCE(SUM(available_qty),0) n FROM books").fetchone()["n"]
    }
    recent = conn.execute("""
      SELECT i.id, s.name student, s.register_no, b.name book, i.issue_date, i.due_date
      FROM issues i JOIN students s ON s.id=i.student_id JOIN books b ON b.id=i.book_id
      WHERE i.return_date IS NULL ORDER BY i.id DESC LIMIT 8
    """).fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent)

@app.route("/admin/students")
@admin_required
def students():
    rows = db().execute("SELECT * FROM students ORDER BY name").fetchall()
    return render_template("students.html", students=rows)

@app.route("/admin/books/add", methods=["GET", "POST"])
@admin_required
def add_book():
    if request.method == "POST":
        bid=request.form.get("book_id","").strip()
        name=request.form.get("name","").strip()
        author=request.form.get("author","").strip()
        try:
            qty=int(request.form.get("quantity","0"))
            if not bid or not name or not author or qty < 0: raise ValueError()
            db().execute("INSERT INTO books(book_id,name,author,total_qty,available_qty) VALUES(?,?,?,?,?)",
                         (bid,name,author,qty,qty))
            db().commit()
            flash("Book added to the collection.", "success")
            return redirect(url_for("manage_books"))
        except ValueError:
            flash("Enter valid book details and a non-negative quantity.", "danger")
        except sqlite3.IntegrityError:
            flash("That Book ID already exists.", "danger")
    return render_template("add_book.html")

@app.route("/admin/books")
@admin_required
def manage_books():
    rows=db().execute("SELECT * FROM books ORDER BY name").fetchall()
    return render_template("manage_books.html", books=rows)

@app.route("/admin/books/<int:book_pk>/delete", methods=["POST"])
@admin_required
def delete_book(book_pk):
    active=db().execute("SELECT COUNT(*) n FROM issues WHERE book_id=? AND return_date IS NULL",(book_pk,)).fetchone()["n"]
    history=db().execute("SELECT COUNT(*) n FROM issues WHERE book_id=?",(book_pk,)).fetchone()["n"]
    if active or history:
        flash("This book has issue records and cannot be deleted. Keep it for the library history.", "danger")
    else:
        db().execute("DELETE FROM books WHERE id=?",(book_pk,))
        db().commit()
        flash("Book deleted.", "success")
    return redirect(url_for("manage_books"))

@app.route("/admin/issue", methods=["GET", "POST"])
@admin_required
def issue_book():
    conn=db()
    if request.method == "POST":
        try:
            student_id=int(request.form["student_id"])
            book_pk=int(request.form["book_id"])
            due=request.form["due_date"]
            date.fromisoformat(due)
            book=conn.execute("SELECT * FROM books WHERE id=?",(book_pk,)).fetchone()
            student=conn.execute("SELECT id FROM students WHERE id=?",(student_id,)).fetchone()
            if not student or not book or book["available_qty"] < 1:
                raise ValueError()
            conn.execute("INSERT INTO issues(student_id,book_id,issue_date,due_date) VALUES(?,?,?,?)",
                         (student_id,book_pk,date.today().isoformat(),due))
            conn.execute("UPDATE books SET available_qty=available_qty-1 WHERE id=?",(book_pk,))
            conn.commit()
            flash("Book issued successfully.", "success")
            return redirect(url_for("issue_book"))
        except (ValueError, KeyError):
            flash("Check the student, book availability and due date.", "danger")
    student_rows=conn.execute("SELECT * FROM students ORDER BY name").fetchall()
    book_rows=conn.execute("SELECT * FROM books WHERE available_qty>0 ORDER BY name").fetchall()
    active=conn.execute("""
      SELECT i.id,s.name student,s.register_no,b.name book,i.issue_date,i.due_date
      FROM issues i JOIN students s ON s.id=i.student_id JOIN books b ON b.id=i.book_id
      WHERE i.return_date IS NULL ORDER BY i.due_date
    """).fetchall()
    return render_template("issue.html", students=student_rows, books=book_rows, issues=active,
                           default_due=(date.today()+timedelta(days=14)).isoformat())

@app.route("/admin/return/<int:issue_pk>", methods=["POST"])
@admin_required
def return_book(issue_pk):
    conn=db()
    row=conn.execute("SELECT book_id FROM issues WHERE id=? AND return_date IS NULL",(issue_pk,)).fetchone()
    if row:
        conn.execute("UPDATE issues SET return_date=? WHERE id=?",(date.today().isoformat(),issue_pk))
        conn.execute("UPDATE books SET available_qty=available_qty+1 WHERE id=?",(row["book_id"],))
        conn.commit()
        flash("Book returned successfully.", "success")
    else:
        flash("This issue is already closed or was not found.", "danger")
    return redirect(url_for("issue_book"))

@app.route("/admin/history")
@admin_required
def history():
    rows=db().execute("""
      SELECT s.name student,s.register_no,b.name book,i.issue_date,i.due_date,i.return_date
      FROM issues i JOIN students s ON s.id=i.student_id JOIN books b ON b.id=i.book_id
      ORDER BY i.id DESC
    """).fetchall()
    return render_template("history.html", rows=rows)

if __name__ == "__main__":
    app.run(debug=False)