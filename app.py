import os
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, g, redirect, render_template, request, url_for

DATABASE = Path(__file__).parent / "todo.db"

FILTERS = {
    "active": "is_complete = 0",
    "completed": "is_complete = 1",
    "overdue": "is_complete = 0 AND due_date < :today",
}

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
            """
            CREATE TABLE IF NOT EXISTS todo (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                is_complete INTEGER NOT NULL DEFAULT 0,
                due_date TEXT
            )
            """
        )
        columns = {row["name"] for row in db.execute("PRAGMA table_info(todo)")}
        if "due_date" not in columns:
            db.execute("ALTER TABLE todo ADD COLUMN due_date TEXT")


init_db()


def current_view():
    status = request.args.get("status")
    return {
        "q": request.args.get("q", "").strip() or None,
        "status": status if status in FILTERS else None,
    }


def render_todos(editing_id=None):
    view = current_view()
    today = date.today().isoformat()
    where = f"WHERE {FILTERS[view['status']]}" if view["status"] else ""
    todos = get_db().execute(
        f"SELECT * FROM todo {where} ORDER BY (due_date IS NULL), due_date, id",
        {"today": today},
    ).fetchall()
    if view["q"]:
        needle = view["q"].casefold()
        todos = [todo for todo in todos if needle in todo["title"].casefold()]
    return render_template(
        "index.html",
        todos=todos,
        today=today,
        editing_id=editing_id,
        view=view,
        filters=FILTERS,
    )


@app.route("/")
def index():
    return render_todos()


@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    due_date = request.form.get("due_date", "").strip() or None
    if title:
        db = get_db()
        db.execute(
            "INSERT INTO todo (title, due_date) VALUES (?, ?)", (title, due_date)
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
    return redirect(url_for("index", **current_view()))


@app.route("/edit/<int:todo_id>", methods=["GET", "POST"])
def edit(todo_id):
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            db = get_db()
            db.execute("UPDATE todo SET title = ? WHERE id = ?", (title, todo_id))
            db.commit()
        return redirect(url_for("index", **current_view()))

    return render_todos(editing_id=todo_id)


@app.route("/delete/<int:todo_id>", methods=["POST"])
def delete(todo_id):
    db = get_db()
    db.execute("DELETE FROM todo WHERE id = ?", (todo_id,))
    db.commit()
    return redirect(url_for("index", **current_view()))


if __name__ == "__main__":
    # Default to 5001: on macOS, AirPlay Receiver holds port 5000 and answers
    # with a confusing HTTP 403 whenever this app is not running.
    app.run(debug=True, port=int(os.environ.get("PORT", 5001)))
