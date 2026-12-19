#!/usr/bin/env python3
"""Exhaustively interleave small groups of requests against the real app.py.

check.py                 check the working tree
check.py --self-test     also prove the check fails on every broken variant

Exit 0: holds. 1: counterexample found. 2: the check itself needs attention.
See ../SKILL.md for the property and its limits.
"""
import contextlib
import importlib.util
import itertools
import logging
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PYTHON = REPO / "venv/bin/python"

# Each request a tab can send. Todos 1 and 2 exist; 2 has the highest id.
OPS = {
    "toggle 1": ("/toggle/1", {}),
    "toggle 2": ("/toggle/2", {}),
    "edit 2 to 'E'": ("/edit/2", {"title": "E"}),
    "edit 2 to 'H' at High": ("/edit/2", {"title": "H", "priority": "1"}),
    "edit 2 to blank": ("/edit/2", {"title": "  ", "priority": "1"}),
    "delete 2": ("/delete/2", {}),
    "add 'C' at High": ("/add", {"title": "C", "priority": "1"}),
    "add blank": ("/add", {"title": "  "}),
}
WRITES = {name for name in OPS if "blank" not in name}


def expected(name, state):
    """What one request should do.

    state = (next id, {id: (title, done, due, priority)}).
    """
    next_id, todos = state
    todos = dict(todos)
    if name.startswith("toggle"):
        key = int(name[-1])
        if key in todos:
            title, done, *rest = todos[key]
            todos[key] = (title, 1 - done, *rest)
    elif name == "edit 2 to 'E'" and 2 in todos:
        todos[2] = ("E", *todos[2][1:])
    elif name == "edit 2 to 'H' at High" and 2 in todos:
        todos[2] = ("H", *todos[2][1:3], 1)
    elif name == "delete 2":
        todos.pop(2, None)
    elif name == "add 'C' at High":
        todos[next_id] = ("C", 0, None, 1)
        next_id += 1
    return next_id, todos


class CheckBroken(Exception):
    """The check no longer fits the code."""


class Request(threading.Thread):
    """One request that pauses before every database step."""

    def __init__(self, client, name):
        super().__init__(daemon=True)
        self.client, self.op = client, name
        self.go, self.paused = threading.Semaphore(0), threading.Semaphore(0)
        self.done = self.blocked = False
        self.next_step = "start"
        self.steps = 0
        self.status = None
        self.error = None

    def pause(self, step, blocked=False):
        self.next_step, self.blocked = step, blocked
        self.paused.release()
        self.go.acquire()

    def run(self):
        self.go.acquire()
        try:
            path, form = OPS[self.op]
            self.status = self.client.post(path, data=form).status_code
        except Exception as error:
            self.error = error
        self.done = True
        self.paused.release()

    def advance(self):
        self.go.release()
        if not self.paused.acquire(timeout=10):
            raise CheckBroken(f"'{self.op}' hung outside a traced database step")


def traced(step, call):
    """Let the scheduler choose when a database step runs; wait out locks."""
    request = threading.current_thread()
    if not isinstance(request, Request):
        return call()
    request.steps += 1
    request.pause(step)
    while True:
        try:
            return call()
        except sqlite3.OperationalError as error:
            if "locked" not in str(error):
                raise
            request.pause(step, blocked=True)


class Cursor(sqlite3.Cursor):
    def execute(self, sql, *args):
        run = super().execute
        return traced(" ".join(sql.split()), lambda: run(sql, *args))


class Connection(sqlite3.Connection):
    def cursor(self, factory=Cursor):
        return super().cursor(factory)

    def execute(self, sql, *args):
        return self.cursor().execute(sql, *args)

    def commit(self):
        traced("COMMIT", super().commit)

    def __exit__(self, kind, *rest):
        self.rollback() if kind else self.commit()
        return False


def load_app(folder, source):
    """Import the given app.py source from its own folder, with traced SQLite."""
    folder.mkdir()
    (folder / "app.py").write_text(source)
    for name in ("templates", "static"):
        shutil.copytree(REPO / name, folder / name)
    spec = importlib.util.spec_from_file_location(folder.name, folder / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    shim = types.ModuleType("sqlite3")
    shim.__dict__.update(vars(sqlite3))
    shim.connect = lambda path, **options: sqlite3.connect(
        path, **{**options, "factory": Connection, "timeout": 0}
    )
    module.sqlite3 = shim
    return module


def read_rows(database):
    with contextlib.closing(sqlite3.connect(database)) as db:
        query = "SELECT id, title, is_complete, due_date, priority FROM todo"
        return {row[0]: row[1:] for row in db.execute(query)}


def run_once(app, names, prefix):
    """Run one interleaving: follow prefix, then always take the first choice."""
    requests = [Request(app.test_client(), name) for name in names]
    for request in requests:
        request.start()
    choices, taken, trace, spans = [], [], [], {}
    for index, request in enumerate(requests):
        # Code before the first database step touches no shared state.
        request.advance()
        if request.done:
            spans[index] = (-1, -1)
    while not all(request.done for request in requests):
        ready = [i for i, r in enumerate(requests) if not r.done and not r.blocked]
        if not ready:
            raise CheckBroken(f"all requests blocked on locks: {trace}")
        point = len(taken)
        pick = prefix[point] if point < len(prefix) else ready[0]
        choices.append(ready)
        taken.append(pick)
        request, step = requests[pick], requests[pick].next_step
        request.advance()
        first, _ = spans.get(pick, (point, point))
        spans[pick] = (first, point)
        note = " (waits for a lock)" if request.blocked else ""
        trace.append(f"request {pick + 1} [{request.op}]: {step}{note}")
        if not request.blocked:
            for other in requests:
                other.blocked = False
    return choices, taken, trace, spans, requests


def allowed_outcomes(names, spans, start):
    """Final rows for every one-at-a-time order that respects real time."""
    outcomes = []
    for order in itertools.permutations(range(len(names))):
        if any(
            spans[later][1] < spans[earlier][0]
            for earlier, later in itertools.combinations(order, 2)
        ):
            continue
        state = start
        for index in order:
            state = expected(names[index], state)
        outcomes.append(state[1])
    return outcomes


def check(source, folder):
    """Return (interleavings run, first counterexample or None)."""
    module = load_app(folder, source)
    app, database = module.app, module.DATABASE
    client = app.test_client()
    for form in (
        {"title": "A"},
        {"title": "B", "due_date": "2099-01-31", "priority": "3"},
    ):
        client.post("/add", data=form)
    start_rows = {1: ("A", 0, None, 2), 2: ("B", 0, "2099-01-31", 3)}
    if read_rows(database) != start_rows:
        raise CheckBroken(f"seeding through /add gave {read_rows(database)}")
    seed = database.read_bytes()
    groups = itertools.chain.from_iterable(
        itertools.combinations_with_replacement(OPS, size) for size in (1, 2, 3)
    )
    count = 0
    for names in groups:
        prefix = []
        while prefix is not None:
            for leftover in folder.glob("todo.db-*"):
                leftover.unlink()
            database.write_bytes(seed)
            choices, taken, trace, spans, requests = run_once(app, names, prefix)
            count += 1
            rows = read_rows(database)
            for request in requests:
                if request.op in WRITES and not request.steps and request.status == 302:
                    raise CheckBroken(f"no traced database step in '{request.op}'")
            bad = [r for r in requests if r.status != 302]
            allowed = allowed_outcomes(names, spans, (3, start_rows))
            if bad or rows not in allowed:
                return count, describe(names, trace, start_rows, rows, allowed, bad)
            # Depth-first: advance the last point that has an untried choice.
            prefix = None
            for point in reversed(range(len(taken))):
                later = [c for c in choices[point] if c > taken[point]]
                if later:
                    prefix = taken[:point] + later[:1]
                    break
    return count, None


def describe(names, trace, before, rows, allowed, bad):
    unique = [o for i, o in enumerate(allowed) if o not in allowed[:i]]
    lines = [f"Requests: {', '.join(names)}", f"Before:   {before}", "Steps:"]
    lines += [f"  {number}. {step}" for number, step in enumerate(trace, 1)]
    lines += [f"Failed:   '{r.op}' gave {r.status or repr(r.error)}" for r in bad]
    lines += [f"After:    {rows}"]
    lines += [f"Allowed:  {outcome}" for outcome in unique]
    return "\n".join(lines)


# Each variant breaks one thing the property depends on.
VARIANTS = {
    "ids can be reused": ("PRIMARY KEY AUTOINCREMENT", "PRIMARY KEY"),
    "toggle reads, then writes": (
        '''    db.execute(
        "UPDATE todo SET is_complete = 1 - is_complete WHERE id = ?", (todo_id,)
    )
''',
        '''    row = db.execute(
        "SELECT is_complete FROM todo WHERE id = ?", (todo_id,)
    ).fetchone()
    if row:
        db.execute(
            "UPDATE todo SET is_complete = ? WHERE id = ?", (1 - row[0], todo_id)
        )
''',
    ),
    "delete hits other rows": (
        "DELETE FROM todo WHERE id = ?",
        "DELETE FROM todo WHERE id >= ?",
    ),
    "edit never commits": (
        '''(title, submitted_priority(), todo_id),
            )
            db.commit()
''',
        '''(title, submitted_priority(), todo_id),
            )
''',
    ),
    "edit without a priority resets it": (
        "COALESCE(?, priority)",
        "COALESCE(?, 2)",
    ),
    "edit reads the priority, then writes it back": (
        '''            db.execute(
                "UPDATE todo SET title = ?, priority = COALESCE(?, priority) WHERE id = ?",
                (title, submitted_priority(), todo_id),
            )
''',
        '''            row = db.execute(
                "SELECT priority FROM todo WHERE id = ?", (todo_id,)
            ).fetchone()
            if row:
                db.execute(
                    "UPDATE todo SET title = ?, priority = ? WHERE id = ?",
                    (title, submitted_priority() or row[0], todo_id),
                )
''',
    ),
}


def main():
    if sys.argv[1:] not in ([], ["--self-test"]):
        print(__doc__)
        return 2
    logging.disable(logging.CRITICAL)
    source = (REPO / "app.py").read_text()
    status = 0
    with tempfile.TemporaryDirectory(prefix="todo-consistency-") as scratch:
        scratch = Path(scratch)
        began = time.time()
        count, problem = check(source, scratch / "current")
        elapsed = time.time() - began
        if problem:
            print(f"VIOLATION after {count} interleavings\n{problem}")
            status = 1
        else:
            print(f"HOLDS in all {count} interleavings ({elapsed:.0f}s)")
        if sys.argv[1:]:
            for number, (name, (old, new)) in enumerate(VARIANTS.items()):
                if source.count(old) != 1:
                    raise CheckBroken(f"variant '{name}' no longer matches app.py")
                broken = source.replace(old, new)
                _, problem = check(broken, scratch / f"variant{number}")
                print(f"\nVariant '{name}': {'caught' if problem else 'MISSED'}")
                if problem:
                    print(problem)
                else:
                    status = 2
    return status


if __name__ == "__main__":
    if not PYTHON.exists():
        print("No venv. Run: python3 -m venv venv && venv/bin/pip install -r requirements.txt")
        sys.exit(2)
    if Path(sys.prefix).resolve() != (REPO / "venv").resolve():
        os.execv(PYTHON, [str(PYTHON), __file__, *sys.argv[1:]])
    try:
        sys.exit(main())
    except CheckBroken as error:
        print(f"CHECK NEEDS ATTENTION: {error}")
        sys.exit(2)
