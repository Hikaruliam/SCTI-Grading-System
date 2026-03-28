from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secretkey123"

# ================= DATABASE =================
def init_db():
    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    # Users (ONLY ONE - FIXED)
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT,
            role TEXT,
            student_id INTEGER
        )
    """)

    # Students
    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            section TEXT
        )
    """)

    # Subjects
    c.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT
        )
    """)

    # Grades
    c.execute("""
        CREATE TABLE IF NOT EXISTS grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            subject_id INTEGER,
            score REAL
        )
    """)

    # Default admin
    c.execute("SELECT * FROM users WHERE username='admin'")
    if not c.fetchone():
        c.execute(
            "INSERT INTO users (username, password, role, student_id) VALUES (?, ?, ?, ?)",
            ("admin", "1234", "admin", None)
        )

    conn.commit()
    conn.close()

init_db()

# ================= LOGIN =================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()
        c.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, password)
        )
        user = c.fetchone()
        conn.close()

        if user:
            # ✅ SET SESSION
            session["user"] = username
            session["role"] = user[3]
            session["student_id"] = user[4]

            # ✅ ROLE REDIRECT
            if user[3] == "admin":
                return redirect("/dashboard")
            else:
                return redirect("/student_dashboard")
        else:
            return "Invalid username or password"

    return render_template("login.html")

# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        name = request.form["name"]
        section = request.form["section"]

        conn = sqlite3.connect("database.db")
        c = conn.cursor()

        # Create student
        c.execute(
            "INSERT INTO students (name, section) VALUES (?, ?)",
            (name, section)
        )
        student_id = c.lastrowid

        # Create account
        c.execute(
            "INSERT INTO users (username, password, role, student_id) VALUES (?, ?, ?, ?)",
            (username, password, "student", student_id)
        )

        conn.commit()
        conn.close()

        return redirect("/")

    return render_template("register.html")

# ================= ADMIN DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM students")
    student_count = c.fetchone()[0]

    conn.close()

    return render_template(
        "dashboard.html",
        user=session["user"],
        student_count=student_count
    )

# ================= STUDENTS =================
@app.route("/students", methods=["GET", "POST"])
def students():
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        section = request.form["section"]

        c.execute(
            "INSERT INTO students (name, section) VALUES (?, ?)",
            (name, section)
        )
        conn.commit()
        conn.close()
        return redirect("/students")

    c.execute("SELECT * FROM students")
    students = c.fetchall()
    conn.close()

    return render_template("students.html", students=students)

@app.route("/delete_student/<int:id>")
def delete_student(id):
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM students WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/students")

# ================= SUBJECTS =================
@app.route("/subjects", methods=["GET", "POST"])
def subjects():
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        c.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        return redirect("/subjects")

    c.execute("SELECT * FROM subjects")
    subjects = c.fetchall()
    conn.close()

    return render_template("subjects.html", subjects=subjects)

@app.route("/delete_subject/<int:id>")
def delete_subject(id):
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()
    c.execute("DELETE FROM subjects WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/subjects")

# ================= GRADES =================
@app.route("/grades", methods=["GET", "POST"])
def grades():
    if "user" not in session or session["role"] != "admin":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    if request.method == "POST":
        student_id = request.form["student_id"]
        subject_id = request.form["subject_id"]
        score = request.form["score"]

        c.execute(
            "INSERT INTO grades (student_id, subject_id, score) VALUES (?, ?, ?)",
            (student_id, subject_id, score)
        )
        conn.commit()
        conn.close()
        return redirect("/grades")

    c.execute("SELECT * FROM students")
    students = c.fetchall()

    c.execute("SELECT * FROM subjects")
    subjects = c.fetchall()

    c.execute("""
        SELECT students.name, subjects.name, grades.score
        FROM grades
        JOIN students ON grades.student_id = students.id
        JOIN subjects ON grades.subject_id = subjects.id
    """)
    grades = c.fetchall()

    conn.close()

    return render_template(
        "grades.html",
        students=students,
        subjects=subjects,
        grades=grades
    )

# ================= STUDENT DASHBOARD =================
@app.route("/student_dashboard")
def student_dashboard():
    if "user" not in session or session["role"] != "student":
        return redirect("/")

    conn = sqlite3.connect("database.db")
    c = conn.cursor()

    student_id = session["student_id"]

    c.execute("SELECT name, section FROM students WHERE id=?", (student_id,))
    student = c.fetchone()

    c.execute("""
        SELECT subjects.name, grades.score
        FROM grades
        JOIN subjects ON grades.subject_id = subjects.id
        WHERE grades.student_id=?
    """, (student_id,))
    grades = c.fetchall()

    c.execute("SELECT AVG(score) FROM grades WHERE student_id=?", (student_id,))
    average = c.fetchone()[0]

    conn.close()

    return render_template(
        "student_dashboard.html",
        student=student,
        grades=grades,
        average=average
    )

# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ================= RUN =================
if __name__ == "__main__":
    app.run()