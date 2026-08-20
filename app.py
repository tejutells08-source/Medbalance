import os
import sqlite3
from datetime import date
from functools import wraps

from flask import Flask, g, render_template_string, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash

# ============================================================
# MEDBALANCE - SINGLE FILE DEMO
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "medbalance.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "medbalance-demo-secret-change-this-before-public-deployment"
)

# ---------------------- DATABASE -----------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")

    db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            monthly_budget REAL NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            course TEXT NOT NULL,
            topic TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Not started',
            exam_date TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            day TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            category TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            note TEXT,
            expense_date TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS sleep (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            sleep_date TEXT NOT NULL,
            hours REAL NOT NULL,
            stress INTEGER NOT NULL,
            energy INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)

    db.commit()
    db.close()


# ---------------------- AUTH -----------------------------

def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def current_user():
    if "user_id" not in session:
        return None

    return get_db().execute(
        "SELECT * FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()


# ---------------------- PAGE SYSTEM -----------------------------

BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>{{ title }} | MedBalance</title>

    <style>
        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            font-family: Arial, Helvetica, sans-serif;
            background: #f4f7fb;
            color: #172033;
            line-height: 1.5;
        }

        nav {
            background: #173b63;
            padding: 14px 5%;
            display: flex;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
        }

        nav a {
            color: white;
            text-decoration: none;
            font-weight: 600;
            font-size: 14px;
        }

        nav .brand {
            font-size: 21px;
            margin-right: auto;
        }

        main {
            width: min(1100px, 92%);
            margin: 30px auto;
        }

        h1 {
            color: #173b63;
        }

        .hero h1 {
            color: white;
            font-size: clamp(34px, 6vw, 58px);
            line-height: 1.05;
            margin-top: 10px;
        }

        h2 {
            color: #173b63;
        }

        .hero {
            background: #173b63;
            color: white;
            padding: 55px 8%;
            border-radius: 22px;
            margin-bottom: 25px;
        }

        .hero p {
            max-width: 750px;
            font-size: 18px;
            color: #e8eef5;
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 18px;
            margin: 20px 0;
        }

        .grid-two {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 18px;
            margin: 20px 0;
        }

        .card,
        .stat,
        .auth-card {
            background: white;
            border: 1px solid #e1e6ed;
            border-radius: 15px;
            padding: 21px;
            box-shadow: 0 4px 18px rgba(20, 35, 55, 0.04);
        }

        .stat strong {
            display: block;
            font-size: 30px;
            color: #173b63;
            margin-top: 5px;
        }

        .muted {
            color: #697688;
        }

        .button,
        button {
            display: inline-block;
            background: #173b63;
            color: white;
            border: none;
            border-radius: 9px;
            padding: 11px 17px;
            font-weight: bold;
            cursor: pointer;
            text-decoration: none;
        }

        .button.secondary {
            background: white;
            color: #173b63;
        }

        .danger {
            background: #a62828;
        }

        label {
            display: block;
            font-weight: bold;
            margin: 12px 0;
        }

        input,
        select {
            width: 100%;
            padding: 11px;
            margin-top: 5px;
            border: 1px solid #ccd3dd;
            border-radius: 8px;
            font: inherit;
            background: white;
        }

        .form-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
        }

        .auth-card {
            max-width: 500px;
            margin: 50px auto;
        }

        .flash {
            background: #eaf6ee;
            color: #175f35;
            border-radius: 9px;
            padding: 12px 15px;
            margin-bottom: 14px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th,
        td {
            text-align: left;
            padding: 11px;
            border-bottom: 1px solid #e8ebef;
        }

        th {
            color: #687588;
            font-size: 13px;
        }

        .table-wrap {
            overflow-x: auto;
        }

        .tag {
            display: inline-block;
            background: #edf2f7;
            color: #44546a;
            padding: 4px 9px;
            border-radius: 20px;
            font-size: 12px;
        }

        .progress {
            height: 10px;
            background: #e5e9ef;
            border-radius: 20px;
            overflow: hidden;
            margin: 14px 0;
        }

        .progress span {
            display: block;
            height: 100%;
            background: #52779d;
        }

        .big-number {
            font-size: 42px;
            font-weight: bold;
            color: #173b63;
        }

        .notice {
            background: #fff5d9;
            padding: 15px;
            border-radius: 10px;
            margin-top: 20px;
        }

        .delete-form {
            display: inline;
        }

        .delete-button {
            background: transparent;
            color: #a62828;
            padding: 0;
        }

        @media (max-width: 800px) {
            .grid,
            .grid-two,
            .form-grid {
                grid-template-columns: 1fr;
            }

            nav .brand {
                width: 100%;
            }
        }
    </style>
</head>

<body>

<nav>
    <a class="brand" href="{{ url_for('index') }}">MedBalance</a>

    {% if session.get("user_id") %}
        <a href="{{ url_for('dashboard') }}">Dashboard</a>
        <a href="{{ url_for('academics') }}">Academics</a>
        <a href="{{ url_for('schedule') }}">Time</a>
        <a href="{{ url_for('expenses') }}">Money</a>
        <a href="{{ url_for('sleep_tracker') }}">Sleep</a>
        <a href="{{ url_for('logout') }}">Logout</a>
    {% endif %}
</nav>

<main>

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="flash">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    {{ content | safe }}

</main>

</body>
</html>
"""


def render_page(title, content, **context):
    inner = render_template_string(content, **context)

    return render_template_string(
        BASE_HTML,
        title=title,
        content=inner
    )


# ---------------------- HOME -----------------------------

@app.route("/")
def index():

    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return render_page(
        "Home",
        """
        <section class="hero">

            <p>MEDICAL STUDENT MANAGEMENT DEMO</p>

            <h1>
                MedBalance
            </h1>

            <p>
                A platform designed to help medical students manage
                academics, time, money and sleep in one place.
            </p>

            <p>
                <a class="button" href="{{ url_for('register') }}">
                    Create demo account
                </a>

                <a class="button secondary" href="{{ url_for('login') }}">
                    Log in
                </a>
            </p>

        </section>

        <div class="grid">

            <div class="card">
                <h2>📚 Academics</h2>
                <p>
                    Track courses, topics, difficult areas and examination dates.
                </p>
            </div>

            <div class="card">
                <h2>⏰ Time</h2>
                <p>
                    Track lectures, study periods, work and extracurricular commitments.
                </p>
            </div>

            <div class="card">
                <h2>💰 Money</h2>
                <p>
                    Record food, transport, data and other expenses.
                </p>
            </div>

            <div class="card">
                <h2>😴 Sleep</h2>
                <p>
                    Monitor sleep, stress and energy patterns.
                </p>
            </div>

            <div class="card">
                <h2>📊 Student Load</h2>
                <p>
                    See a simple prototype workload indicator.
                </p>
            </div>

            <div class="card">
                <h2>🇳🇬 Nigerian Students</h2>
                <p>
                    Designed around the competing demands faced by medical students.
                </p>
            </div>

        </div>

        <div class="notice">
            <strong>Demo:</strong>
            This is a prototype and does not predict examination failure
            or diagnose burnout.
        </div>
        """
    )


# ---------------------- REGISTER -----------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        budget_text = request.form.get("budget", "0")

        try:
            budget = float(budget_text or 0)
        except ValueError:
            budget = -1

        if not name or not email or len(password) < 6:
            flash(
                "Enter your name and email, and use a password of at least 6 characters."
            )
            return redirect(url_for("register"))

        if budget < 0:
            flash("Monthly budget cannot be negative.")
            return redirect(url_for("register"))

        try:

            hashed_password = generate_password_hash(password)

            get_db().execute(
                """
                INSERT INTO users
                (name, email, password, monthly_budget)
                VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    email,
                    hashed_password,
                    budget
                )
            )

            get_db().commit()

        except sqlite3.IntegrityError:

            flash("That email is already registered.")
            return redirect(url_for("register"))

        flash("Account created successfully. Please log in.")

        return redirect(url_for("login"))

    return render_page(
        "Register",
        """
        <div class="auth-card">

            <h1>Create Account</h1>

            <p class="muted">
                This is a demo account. Do not enter sensitive information.
            </p>

            <form method="post">

                <label>
                    Name
                    <input
                        name="name"
                        required
                        placeholder="Your name"
                    >
                </label>

                <label>
                    Email
                    <input
                        type="email"
                        name="email"
                        required
                        placeholder="you@example.com"
                    >
                </label>

                <label>
                    Password
                    <input
                        type="password"
                        name="password"
                        minlength="6"
                        required
                    >
                </label>

                <label>
                    Monthly Budget (₦)
                    <input
                        type="number"
                        name="budget"
                        min="0"
                        step="0.01"
                        value="0"
                    >
                </label>

                <button type="submit">
                    Create Account
                </button>

            </form>

        </div>
        """
    )


# ---------------------- LOGIN -----------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        found = get_db().execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if found and check_password_hash(found["password"], password):

            session.clear()
            session["user_id"] = found["id"]

            return redirect(url_for("dashboard"))

        flash("Incorrect email or password.")

    return render_page(
        "Login",
        """
        <div class="auth-card">

            <h1>Log In</h1>

            <form method="post">

                <label>
                    Email
                    <input
                        type="email"
                        name="email"
                        required
                    >
                </label>

                <label>
                    Password
                    <input
                        type="password"
                        name="password"
                        required
                    >
                </label>

                <button type="submit">
                    Log In
                </button>

            </form>

            <p class="muted">
                Don't have an account?
                <a href="{{ url_for('register') }}">
                    Create one
                </a>
            </p>

        </div>
        """
    )


# ---------------------- LOGOUT -----------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("index"))


# ---------------------- DASHBOARD -----------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    user = current_user()
    user_id = session["user_id"]

    db = get_db()

    total_topics = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM topics
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()["count"]

    understood = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM topics
        WHERE user_id = ?
        AND status = 'Understood'
        """,
        (user_id,)
    ).fetchone()["count"]

    difficult = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM topics
        WHERE user_id = ?
        AND status = 'Not understood'
        """,
        (user_id,)
    ).fetchone()["count"]

    partial = db.execute(
        """
        SELECT COUNT(*) AS count
        FROM topics
        WHERE user_id = ?
        AND status = 'Partially understood'
        """,
        (user_id,)
    ).fetchone()["count"]

    progress = (
        round((understood / total_topics) * 100)
        if total_topics
        else 0
    )

    monthly_spending = db.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = ?
        AND expense_date >= date('now', 'start of month')
        """,
        (user_id,)
    ).fetchone()["total"]

    average_sleep = db.execute(
        """
        SELECT AVG(hours) AS average
        FROM sleep
        WHERE user_id = ?
        AND sleep_date >= date('now', '-6 days')
        """,
        (user_id,)
    ).fetchone()["average"]

    today = date.today().strftime("%A")

    today_schedule = db.execute(
        """
        SELECT *
        FROM schedule
        WHERE user_id = ?
        AND day = ?
        ORDER BY start_time
        """,
        (user_id, today)
    ).fetchall()

    score = 0

    score += min(
        35,
        difficult * 5 + partial * 2
    )

    if average_sleep and average_sleep < 6:
        score += 25

    if (
        user["monthly_budget"] > 0
        and monthly_spending > user["monthly_budget"] * 0.8
    ):
        score += 15

    if len(today_schedule) >= 5:
        score += 15

    score = min(score, 100)

    if score >= 70:
        load = "High"
    elif score >= 40:
        load = "Moderate"
    else:
        load = "Low"

    return render_page(
        "Dashboard",
        """
        <h1>Dashboard</h1>

        <p class="muted">
            Welcome, {{ user["name"] }}.
        </p>

        <div class="grid">

            <div class="stat">
                Academic Progress
                <strong>{{ progress }}%</strong>
                <small>{{ total_topics }} topics tracked</small>
            </div>

            <div class="stat">
                7-Day Sleep Average
                <strong>
                    {% if average_sleep %}
                        {{ "%.1f"|format(average_sleep) }}h
                    {% else %}
                        —
                    {% endif %}
                </strong>
            </div>

            <div class="stat">
                Monthly Spending
                <strong>
                    ₦{{ "%.2f"|format(monthly_spending) }}
                </strong>
                <small>
                    Budget:
                    ₦{{ "%.2f"|format(user["monthly_budget"]) }}
                </small>
            </div>

            <div class="stat">
                Student Load
                <strong>{{ load }}</strong>
                <small>{{ score }}/100 demo score</small>
            </div>

        </div>

        <div class="grid-two">

            <div class="card">

                <h2>Academic Snapshot</h2>

                <div class="progress">
                    <span style="width: {{ progress }}%;"></span>
                </div>

                <p>
                    <strong>{{ difficult }}</strong>
                    topics marked "Not understood".
                </p>

                <p>
                    <strong>{{ partial }}</strong>
                    topics marked "Partially understood".
                </p>

                <a href="{{ url_for('academics') }}">
                    Manage academics →
                </a>

            </div>

            <div class="card">

                <h2>Today's Schedule</h2>

                {% if today_schedule %}

                    <ul>

                    {% for item in today_schedule %}

                        <li>
                            <strong>
                                {{ item["start_time"] }}
                                –
                                {{ item["end_time"] }}
                            </strong>

                            —
                            {{ item["title"] }}

                            <span class="tag">
                                {{ item["category"] }}
                            </span>
                        </li>

                    {% endfor %}

                    </ul>

                {% else %}

                    <p class="muted">
                        No activities entered for today.
                    </p>

                {% endif %}

                <a href="{{ url_for('schedule') }}">
                    Manage time →
                </a>

            </div>

        </div>

        <div class="notice">

            <strong>Important:</strong>

            The Student Load score is only a software prototype.
            It does not predict examination failure and it does not
            diagnose burnout or any medical condition.

        </div>
        """,
        user=user,
        progress=progress,
        total_topics=total_topics,
        difficult=difficult,
        partial=partial,
        monthly_spending=monthly_spending,
        average_sleep=average_sleep,
        today_schedule=today_schedule,
        score=score,
        load=load
    )


# ---------------------- ACADEMICS -----------------------------

@app.route("/academics", methods=["GET", "POST"])
@login_required
def academics():

    user_id = session["user_id"]
    db = get_db()

    if request.method == "POST":

        course = request.form.get("course", "").strip()
        topic = request.form.get("topic", "").strip()
        status = request.form.get("status", "Not started")
        exam_date = request.form.get("exam_date") or None

        if not course or not topic:
            flash("Course and topic are required.")
            return redirect(url_for("academics"))

        db.execute(
            """
            INSERT INTO topics
            (user_id, course, topic, status, exam_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                course,
                topic,
                status,
                exam_date
            )
        )

        db.commit()

        flash("Topic added.")

        return redirect(url_for("academics"))

    topics = db.execute(
        """
        SELECT *
        FROM topics
        WHERE user_id = ?
        ORDER BY course, topic
        """,
        (user_id,)
    ).fetchall()

    return render_page(
        "Academics",
        """
        <h1>Academic Tracker</h1>

        <div class="card">

            <form method="post" class="form-grid">

                <label>
                    Course
                    <input
                        name="course"
                        placeholder="e.g. Physiology"
                        required
                    >
                </label>

                <label>
                    Topic
                    <input
                        name="topic"
                        placeholder="e.g. Cardiovascular Physiology"
                        required
                    >
                </label>

                <label>
                    Status

                    <select name="status">

                        <option>Not started</option>
                        <option>Partially understood</option>
                        <option>Understood</option>
                        <option>Not understood</option>

                    </select>

                </label>

                <label>
                    Exam Date
                    <input
                        type="date"
                        name="exam_date"
                    >
                </label>

                <button type="submit">
                    Add Topic
                </button>

            </form>

        </div>

        <div class="card">

            <h2>Your Topics</h2>

            <div class="table-wrap">

                <table>

                    <tr>
                        <th>Course</th>
                        <th>Topic</th>
                        <th>Status</th>
                        <th>Exam Date</th>
                        <th>Action</th>
                    </tr>

                    {% for topic in topics %}

                    <tr>

                        <td>
                            {{ topic["course"] }}
                        </td>

                        <td>
                            {{ topic["topic"] }}
                        </td>

                        <td>
                            <span class="tag">
                                {{ topic["status"] }}
                            </span>
                        </td>

                        <td>
                            {{ topic["exam_date"] or "—" }}
                        </td>

                        <td>

                            <form
                                class="delete-form"
                                method="post"
                                action="{{ url_for('delete_topic', topic_id=topic['id']) }}"
                            >

                                <button
                                    class="delete-button"
                                    type="submit"
                                >
                                    Delete
                                </button>

                            </form>

                        </td>

                    </tr>

                    {% else %}

                    <tr>
                        <td colspan="5">
                            No topics added yet.
                        </td>
                    </tr>

                    {% endfor %}

                </table>

            </div>

        </div>
        """,
        topics=topics
    )


@app.post("/academics/delete/<int:topic_id>")
@login_required
def delete_topic(topic_id):

    get_db().execute(
        """
        DELETE FROM topics
        WHERE id = ?
        AND user_id = ?
        """,
        (
            topic_id,
            session["user_id"]
        )
    )

    get_db().commit()

    flash("Topic deleted.")

    return redirect(url_for("academics"))


# ---------------------- TIME -----------------------------

@app.route("/schedule", methods=["GET", "POST"])
@login_required
def schedule():

    user_id = session["user_id"]
    db = get_db()

    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        day = request.form.get("day", "Monday")
        start_time = request.form.get("start_time", "")
        end_time = request.form.get("end_time", "")
        category = request.form.get("category", "Study")

        if not title or not start_time or not end_time:
            flash("Activity, start time and end time are required.")
            return redirect(url_for("schedule"))

        db.execute(
            """
            INSERT INTO schedule
            (user_id, title, day, start_time, end_time, category)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                title,
                day,
                start_time,
                end_time,
                category
            )
        )

        db.commit()

        flash("Activity added.")

        return redirect(url_for("schedule"))

    schedule_items = db.execute(
        """
        SELECT *
        FROM schedule
        WHERE user_id = ?
        ORDER BY
            CASE day
                WHEN 'Monday' THEN 1
                WHEN 'Tuesday' THEN 2
                WHEN 'Wednesday' THEN 3
                WHEN 'Thursday' THEN 4
                WHEN 'Friday' THEN 5
                WHEN 'Saturday' THEN 6
                WHEN 'Sunday' THEN 7
            END,
            start_time
        """,
        (user_id,)
    ).fetchall()

    return render_page(
        "Time",
        """
        <h1>Time Management</h1>

        <div class="card">

            <form method="post" class="form-grid">

                <label>
                    Activity
                    <input
                        name="title"
                        placeholder="e.g. Anatomy Lecture"
                        required
                    >
                </label>

                <label>
                    Day

                    <select name="day">

                        {% for day in days %}
                            <option>{{ day }}</option>
                        {% endfor %}

                    </select>

                </label>

                <label>
                    Start Time
                    <input
                        type="time"
                        name="start_time"
                        required
                    >
                </label>

                <label>
                    End Time
                    <input
                        type="time"
                        name="end_time"
                        required
                    >
                </label>

                <label>
                    Category

                    <select name="category">

                        <option>Study</option>
                        <option>Class</option>
                        <option>Work</option>
                        <option>Association</option>
                        <option>Personal</option>
                        <option>Other</option>

                    </select>

                </label>

                <button type="submit">
                    Add Activity
                </button>

            </form>

        </div>

        <div class="card">

            <h2>Weekly Schedule</h2>

            <div class="table-wrap">

                <table>

                    <tr>
                        <th>Day</th>
                        <th>Time</th>
                        <th>Activity</th>
                        <th>Category</th>
                        <th>Action</th>
                    </tr>

                    {% for item in schedule_items %}

                    <tr>

                        <td>{{ item["day"] }}</td>

                        <td>
                            {{ item["start_time"] }}
                            –
                            {{ item["end_time"] }}
                        </td>

                        <td>{{ item["title"] }}</td>

                        <td>
                            <span class="tag">
                                {{ item["category"] }}
                            </span>
                        </td>

                        <td>

                            <form
                                class="delete-form"
                                method="post"
                                action="{{ url_for('delete_schedule', item_id=item['id']) }}"
                            >

                                <button
                                    class="delete-button"
                                    type="submit"
                                >
                                    Delete
                                </button>

                            </form>

                        </td>

                    </tr>

                    {% else %}

                    <tr>
                        <td colspan="5">
                            No activities added yet.
                        </td>
                    </tr>

                    {% endfor %}

                </table>

            </div>

        </div>
        """,
        days=days,
        schedule_items=schedule_items
    )


@app.post("/schedule/delete/<int:item_id>")
@login_required
def delete_schedule(item_id):

    get_db().execute(
        """
        DELETE FROM schedule
        WHERE id = ?
        AND user_id = ?
        """,
        (
            item_id,
            session["user_id"]
        )
    )

    get_db().commit()

    flash("Activity deleted.")

    return redirect(url_for("schedule"))


# ---------------------- MONEY -----------------------------

@app.route("/expenses", methods=["GET", "POST"])
@login_required
def expenses():

    user_id = session["user_id"]
    db = get_db()

    if request.method == "POST":

        category = request.form.get("category", "Other")
        note = request.form.get("note", "").strip()
        expense_date = (
            request.form.get("expense_date")
            or date.today().isoformat()
        )

        try:
            amount = float(request.form.get("amount", "0"))
        except ValueError:
            amount = 0

        if amount <= 0:
            flash("Enter an amount greater than zero.")
            return redirect(url_for("expenses"))

        db.execute(
            """
            INSERT INTO expenses
            (user_id, category, amount, note, expense_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                category,
                amount,
                note,
                expense_date
            )
        )

        db.commit()

        flash("Expense recorded.")

        return redirect(url_for("expenses"))

    expenses_list = db.execute(
        """
        SELECT *
        FROM expenses
        WHERE user_id = ?
        ORDER BY expense_date DESC, id DESC
        """,
        (user_id,)
    ).fetchall()

    monthly_total = db.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM expenses
        WHERE user_id = ?
        AND expense_date >= date('now', 'start of month')
        """,
        (user_id,)
    ).fetchone()["total"]

    return render_page(
        "Money",
        """
        <h1>Money Tracker</h1>

        <div class="grid-two">

            <div class="card">

                <h2>Add Expense</h2>

                <form method="post">

                    <label>
                        Category

                        <select name="category">

                            <option>Food</option>
                            <option>Transport</option>
                            <option>Data</option>
                            <option>Academic</option>
                            <option>Association</option>
                            <option>Health</option>
                            <option>Other</option>

                        </select>

                    </label>

                    <label>
                        Amount (₦)

                        <input
                            type="number"
                            name="amount"
                            min="0.01"
                            step="0.01"
                            required
                        >

                    </label>

                    <label>
                        Date

                        <input
                            type="date"
                            name="expense_date"
                        >

                    </label>

                    <label>
                        Note

                        <input
                            name="note"
                            placeholder="Optional"
                        >

                    </label>

                    <button type="submit">
                        Record Expense
                    </button>

                </form>

            </div>

            <div class="card">

                <h2>This Month</h2>

                <p class="big-number">
                    ₦{{ "%.2f"|format(monthly_total) }}
                </p>

                <p class="muted">
                    Monthly budget:
                    ₦{{ "%.2f"|format(current_user()["monthly_budget"]) }}
                </p>

            </div>

        </div>

        <div class="card">

            <h2>Expenses</h2>

            <div class="table-wrap">

                <table>

                    <tr>
                        <th>Date</th>
                        <th>Category</th>
                        <th>Note</th>
                        <th>Amount</th>
                        <th>Action</th>
                    </tr>

                    {% for expense in expenses_list %}

                    <tr>

                        <td>{{ expense["expense_date"] }}</td>

                        <td>{{ expense["category"] }}</td>

                        <td>{{ expense["note"] or "—" }}</td>

                        <td>
                            ₦{{ "%.2f"|format(expense["amount"]) }}
                        </td>

                        <td>

                            <form
                                class="delete-form"
                                method="post"
                                action="{{ url_for('delete_expense', expense_id=expense['id']) }}"
                            >

                                <button
                                    class="delete-button"
                                    type="submit"
                                >
                                    Delete
                                </button>

                            </form>

                        </td>

                    </tr>

                    {% else %}

                    <tr>
                        <td colspan="5">
                            No expenses recorded yet.
                        </td>
                    </tr>

                    {% endfor %}

                </table>

            </div>

        </div>
        """,
        expenses_list=expenses_list,
        monthly_total=monthly_total
    )


@app.post("/expenses/delete/<int:expense_id>")
@login_required
def delete_expense(expense_id):

    get_db().execute(
        """
        DELETE FROM expenses
        WHERE id = ?
        AND user_id = ?
        """,
        (
            expense_id,
            session["user_id"]
        )
    )

    get_db().commit()

    flash("Expense deleted.")

    return redirect(url_for("expenses"))


# ---------------------- SLEEP -----------------------------

@app.route("/sleep", methods=["GET", "POST"])
@login_required
def sleep_tracker():

    user_id = session["user_id"]
    db = get_db()

    if request.method == "POST":

        sleep_date = (
            request.form.get("sleep_date")
            or date.today().isoformat()
        )

        try:
            hours = float(request.form.get("hours", "0"))
            stress = int(request.form.get("stress", "3"))
            energy = int(request.form.get("energy", "3"))
        except ValueError:
            flash("Enter valid sleep information.")
            return redirect(url_for("sleep_tracker"))

        if not 0 <= hours <= 24:
            flash("Sleep hours must be between 0 and 24.")
            return redirect(url_for("sleep_tracker"))

        if not 1 <= stress <= 5 or not 1 <= energy <= 5:
            flash("Stress and energy must be between 1 and 5.")
            return redirect(url_for("sleep_tracker"))

        db.execute(
            """
            INSERT INTO sleep
            (user_id, sleep_date, hours, stress, energy)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                sleep_date,
                hours,
                stress,
                energy
            )
        )

        db.commit()

        flash("Sleep record saved.")

        return redirect(url_for("sleep_tracker"))

    records = db.execute(
        """
        SELECT *
        FROM sleep
        WHERE user_id = ?
        ORDER BY sleep_date DESC, id DESC
        LIMIT 30
        """,
        (user_id,)
    ).fetchall()

    average = db.execute(
        """
        SELECT AVG(hours) AS average
        FROM sleep
        WHERE user_id = ?
        AND sleep_date >= date('now', '-6 days')
        """,
        (user_id,)
    ).fetchone()["average"]

    return render_page(
        "Sleep",
        """
        <h1>Sleep & Recovery</h1>

        <div class="grid-two">

            <div class="card">

                <h2>Record Sleep</h2>

                <form method="post">

                    <label>
                        Date
                        <input
                            type="date"
                            name="sleep_date"
                        >
                    </label>

                    <label>
                        Hours Slept

                        <input
                            type="number"
                            name="hours"
                            min="0"
                            max="24"
                            step="0.1"
                            required
                        >
                    </label>

                    <label>
                        Stress (1–5)

                        <input
                            type="number"
                            name="stress"
                            min="1"
                            max="5"
                            value="3"
                            required
                        >
                    </label>

                    <label>
                        Energy (1–5)

                        <input
                            type="number"
                            name="energy"
                            min="1"
                            max="5"
                            value="3"
                            required
                        >
                    </label>

                    <button type="submit">
                        Save Record
                    </button>

                </form>

            </div>

            <div class="card">

                <h2>7-Day Average</h2>

                <p class="big-number">

                    {% if average %}
                        {{ "%.1f"|format(average) }}h
                    {% else %}
                        —
                    {% endif %}

                </p>

                <p class="muted">
                    This is a tracking feature, not a medical assessment.
                </p>

            </div>

        </div>

        <div class="card">

            <h2>Recent Records</h2>

            <div class="table-wrap">

                <table>

                    <tr>
                        <th>Date</th>
                        <th>Sleep</th>
                        <th>Stress</th>
                        <th>Energy</th>
                    </tr>

                    {% for record in records %}

                    <tr>

                        <td>{{ record["sleep_date"] }}</td>
                        <td>{{ record["hours"] }}h</td>
                        <td>{{ record["stress"] }}/5</td>
                        <td>{{ record["energy"] }}/5</td>

                    </tr>

                    {% else %}

                    <tr>
                        <td colspan="4">
                            No sleep records yet.
                        </td>
                    </tr>

                    {% endfor %}

                </table>

            </div>

        </div>
        """,
        records=records,
        average=average
    )


# ---------------------- HEALTH CHECK -----------------------------

@app.route("/health")
def health():

    return {
        "status": "ok",
        "application": "MedBalance"
    }


# ---------------------- ERROR HANDLERS -----------------------------

@app.errorhandler(404)
def page_not_found(error):

    return render_page(
        "404",
        """
        <div class="auth-card">

            <h1>404</h1>

            <p>
                The page you requested could not be found.
            </p>

            <a class="button" href="{{ url_for('index') }}">
                Go Home
            </a>

        </div>
        """
    ), 404


# ---------------------- START APPLICATION -----------------------------

with app.app_context():
    init_db()


if __name__ == "__main__":

    print()
    print("=" * 55)
    print("              MEDBALANCE")
    print("=" * 55)
    print()
    print("Server starting...")
    print()
    print("Open this address in your browser:")
    print("http://127.0.0.1:5000")
    print()
    print("Press CTRL+C in Command Prompt to stop the server.")
    print()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
