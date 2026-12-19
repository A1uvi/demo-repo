import os
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, url_for

DATABASE = Path(__file__).parent / "todo.db"

PRIORITIES = {1: "High", 2: "Medium", 3: "Low"}
DEFAULT_PRIORITY = 2

app = Flask(__name__)


def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.row_factory = sqlite3.Row
        db.execute(
            f"""
            CREATE TABLE IF NOT EXISTS todo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                is_complete INTEGER NOT NULL DEFAULT 0,
                due_date TEXT,
                priority INTEGER NOT NULL DEFAULT {DEFAULT_PRIORITY}
            )
            """
        )
        columns = {row["name"] for row in db.execute("PRAGMA table_info(todo)")}
        if "due_date" not in columns:
            db.execute("ALTER TABLE todo ADD COLUMN due_date TEXT")
        if "priority" not in columns:
            db.execute(
                "ALTER TABLE todo ADD COLUMN "
                f"priority INTEGER NOT NULL DEFAULT {DEFAULT_PRIORITY}"
            )


init_db()


def submitted_priority():
    level = request.form.get("priority", type=int)
    return level if level in PRIORITIES else None


def render_todos(editing_id=None):
    todos = get_db().execute(
        "SELECT * FROM todo ORDER BY (due_date IS NULL), due_date, priority, id"
    ).fetchall()
    return render_template(
        "index.html",
        todos=todos,
        today=date.today().isoformat(),
        editing_id=editing_id,
        priorities=PRIORITIES,
        default_priority=DEFAULT_PRIORITY,
    )


@app.route("/")
def index():
    return render_todos()


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    due_date = request.form.get("due_date", "").strip() or None
    priority = submitted_priority() or DEFAULT_PRIORITY
    if title:
        db = get_db()
        db.execute(
            "INSERT INTO todo (title, due_date, priority) VALUES (?, ?, ?)",
            (title, due_date, priority),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/toggle/<int:todo_id>", methods=["POST"])
def toggle(todo_id):
    db = get_db()
    db.execute(
        "UPDATE todo SET is_complete = 1 - is_complete WHERE id = ?", (todo_id,)
    )
    db.commit()
    return redirect(url_for("index"))


@app.route("/edit/<int:todo_id>", methods=["GET", "POST"])
def edit(todo_id):
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db = get_db()
            db.execute(
                "UPDATE todo SET title = ?, priority = COALESCE(?, priority) WHERE id = ?",
                (title, submitted_priority(), todo_id),
            )
            db.commit()
        return redirect(url_for("index"))

    return render_todos(editing_id=todo_id)


@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    db = get_db()
    db.execute("DELETE FROM todo WHERE id = ?", (todo_id,))
    db.commit()
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Default to 5001: on macOS, AirPlay Receiver holds port 5000 and answers
    # with a confusing HTTP 403 whenever this app is not running.
    app.run(debug=True, port=int(os.environ.get("PORT", 5001)))
