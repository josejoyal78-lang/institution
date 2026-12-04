from db import get_db_connection
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from werkzeug.security import check_password_hash
from functools import wraps
from db import get_db_connection

app = Flask(__name__)

app.secret_key = "change-this-to-a-long-random-secret"


# ----------------------------------
# DATABASE HELPER
# ----------------------------------

def query_db(sql, values=(), fetchone=False):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(sql, values)

        if fetchone:
            return cursor.fetchone()

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# ----------------------------------
# LOGIN REQUIRED DECORATOR
# ----------------------------------

def login_required(route):

    @wraps(route)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please login first")
            return redirect(url_for("login"))

        return route(*args, **kwargs)

    return wrapper


# ----------------------------------
# ADMIN REQUIRED DECORATOR
# ----------------------------------

def admin_required(route):

    @wraps(route)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            flash("Admin permission required")
            return redirect(url_for("dashboard"))

        return route(*args, **kwargs)

    return wrapper


# ----------------------------------
# HOME
# ----------------------------------

@app.route("/")
def home():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# ----------------------------------
# LOGIN
# ----------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        user = query_db(
            "SELECT * FROM users WHERE username = %s",
            (username,),
            fetchone=True
        )

        if user and check_password_hash(
            user["password"], password
        ):

            session.clear()
            session["user_id"] = user["user_id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            return redirect(url_for("dashboard"))

        flash("Invalid username or password")

    return render_template("login.html")


# ----------------------------------
# LOGOUT
# ----------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ----------------------------------
# DASHBOARD
# ----------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    stats = query_db("""
        SELECT
            COUNT(*) AS total_students,
            AVG(marks) AS average_marks,
            MAX(marks) AS highest_marks,
            MIN(marks) AS lowest_marks
        FROM students
    """, fetchone=True)

    departments = query_db("""
        SELECT
            department,
            COUNT(*) AS total
        FROM students
        GROUP BY department
        ORDER BY total DESC
    """)

    return render_template(
        "dashboard.html",
        stats=stats,
        departments=departments
    )


# ----------------------------------
# VIEW STUDENTS WITH SEARCH
# AND PAGINATION
# ----------------------------------

@app.route("/students")
@login_required
def students():

    search = request.args.get("search", "").strip()

    page = request.args.get("page", 1, type=int)
    page = max(1, page)

    limit = 5
    offset = (page - 1) * limit

    search_value = f"%{search}%"

    total = query_db("""
        SELECT COUNT(*) AS total
        FROM students
        WHERE name LIKE %s
           OR department LIKE %s
           OR city LIKE %s
    """, (search_value, search_value, search_value),
       fetchone=True)

    total_students = total["total"]

    total_pages = max(
        1, (total_students + limit - 1) // limit
    )

    page = min(page, total_pages)
    offset = (page - 1) * limit

    student_list = query_db("""
        SELECT
            student_id,
            name,
            age,
            email,
            department,
            marks,
            city
        FROM students
        WHERE name LIKE %s
           OR department LIKE %s
           OR city LIKE %s
        ORDER BY student_id DESC
        LIMIT %s OFFSET %s
    """, (
        search_value,
        search_value,
        search_value,
        limit,
        offset
    ))

    return render_template(
        "students.html",
        students=student_list,
        search=search,
        page=page,
        total_pages=total_pages
    )


# ----------------------------------
# ADD STUDENT
# ----------------------------------

@app.route("/add_student", methods=["GET", "POST"])
@login_required
@admin_required
def add_student():

    if request.method == "POST":

        name = request.form["name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        email = request.form["email"].strip()
        city = request.form["city"].strip()
        department = request.form["department"].strip()
        marks = request.form["marks"]

        if not name or not email or not department:
            flash("Please complete all required fields")
            return redirect(url_for("add_student"))

        if not 0 <= float(marks) <= 100:
            flash("Marks must be between 0 and 100")
            return redirect(url_for("add_student"))

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO students
                (name, age, gender, email, city, department, marks)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                name, age, gender, email,
                city, department, marks
            ))

            conn.commit()

            flash("Student added successfully!")
            return redirect(url_for("students"))

        except Exception as e:
            conn.rollback()
            flash("Unable to add student. Check duplicate email or input.")

        finally:
            cursor.close()
            conn.close()

    return render_template("student_form.html", student=None)


# ----------------------------------
# EDIT STUDENT
# ----------------------------------

@app.route("/edit_student/<int:id>", methods=["GET", "POST"])
@login_required
@admin_required
def edit_student(id):

    student = query_db("""
        SELECT * FROM students
        WHERE student_id = %s
    """, (id,), fetchone=True)

    if not student:
        flash("Student not found")
        return redirect(url_for("students"))

    if request.method == "POST":

        name = request.form["name"].strip()
        age = request.form["age"]
        gender = request.form["gender"]
        email = request.form["email"].strip()
        city = request.form["city"].strip()
        department = request.form["department"].strip()
        marks = request.form["marks"]

        if not name or not email or not department:
            flash("Please complete all required fields")
            return redirect(url_for("edit_student", id=id))

        if not 0 <= float(marks) <= 100:
            flash("Marks must be between 0 and 100")
            return redirect(url_for("edit_student", id=id))

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                UPDATE students
                SET name=%s,
                    age=%s,
                    gender=%s,
                    email=%s,
                    city=%s,
                    department=%s,
                    marks=%s
                WHERE student_id=%s
            """, (
                name, age, gender, email,
                city, department, marks, id
            ))

            conn.commit()

            flash("Student updated successfully!")
            return redirect(url_for("students"))

        except Exception:
            conn.rollback()
            flash("Unable to update student. Check the email.")

        finally:
            cursor.close()
            conn.close()

    return render_template(
        "student_form.html",
        student=student
    )


# ----------------------------------
# DELETE STUDENT
# ----------------------------------

@app.route("/delete_student/<int:id>", methods=["POST"])
@login_required
@admin_required
def delete_student(id):

    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            DELETE FROM students
            WHERE student_id = %s
        """, (id,))

        conn.commit()
        flash("Student deleted successfully!")

    except Exception:
        conn.rollback()
        flash("Unable to delete student.")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("students"))


# ----------------------------------
# STUDENT COURSE REPORT
# ----------------------------------

@app.route("/reports")
@login_required
def reports():

    data = query_db("""
        SELECT
            s.name,
            s.department,
            c.course_name,
            c.fee,
            sc.enrollment_date
        FROM student_courses sc
        INNER JOIN students s
            ON sc.student_id = s.student_id
        INNER JOIN courses c
            ON sc.course_id = c.course_id
        ORDER BY sc.enrollment_date DESC
    """)

    return render_template(
        "students.html",
        students=data,
        search="",
        page=1,
        total_pages=1,
        report=True
    )


if __name__ == "__main__":
    app.run(debug=True)
