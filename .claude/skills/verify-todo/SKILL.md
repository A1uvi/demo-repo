---
name: verify-todo
description: "Drive the real Flask todo app the way a user does and capture proof. Use after changing app.py, templates/ or static/, or when asked to check that adding, editing, completing, deleting, searching, filtering or due dates work in the running app."
---

# Verify the todo app

The app is a server-rendered web page at `/`, backed by SQLite. It has no JavaScript: every action is a link or an HTML form, so `curl` sends what the browser sends. Run everything from the repo root.

## Launch

```
.claude/skills/verify-todo/scripts/todo_instance.py start
```

It copies the working tree's app to a scratch folder, runs `app.py` there on a free port with an empty database, and waits until `/` serves the todo page. It prints `RUN`, `URL`, `DB` and `EVIDENCE`. Shell variables may not survive between tool calls, so set them again from that output in each call.

The copy keeps `todo.db` in the repo untouched, and several instances can run at once. The instance does not see later edits: after changing code, stop it and start a new one.

It needs `venv/`. If that is missing: `python3 -m venv venv && venv/bin/pip install -r requirements.txt`.

## Doctor

```
.claude/skills/verify-todo/scripts/todo_instance.py doctor "$RUN"
```

Read-only. It exits non-zero if the process is gone, the port does not serve this app, or the code differs from the repo. Run it first when anything looks off.

## Drive

Open [features/README.md](features/README.md), then follow the file for the feature. The form routes are `POST /add`, `POST /toggle/<id>`, `POST /edit/<id>` and `POST /delete/<id>`. The edit form opens at `GET /edit/<id>`. The list takes `?q=<text>` and `?status=active|completed|overdue`. Each POST answers `302`: add to `/`, the others to `/` with the same `q` and `status` as their action URL.

Read ids from the form actions in the page, as the browser does. Do not call the Flask functions or write to the database to set up or perform an action.

## Evidence

Save it in `$EVIDENCE`. For each action keep:

- the request and its status line: `curl -si ... | tee "$EVIDENCE/<feature>-request.txt"`
- the page afterwards: `curl -s "$URL/" > "$EVIDENCE/<feature>-after.html"`
- the stored rows: `sqlite3 -readonly "$DB" 'SELECT * FROM todo' > "$EVIDENCE/<feature>-rows.txt"`
- for a visual change, a screenshot: `.claude/skills/verify-todo/scripts/todo_instance.py shot "$RUN" <name> [/path]`

A `302` alone proves nothing: the routes also redirect when they change nothing. Check the page and the rows. `server.log` is in the same folder and holds any traceback.

## Cleanup

```
.claude/skills/verify-todo/scripts/todo_instance.py stop "$RUN"
```

It stops only the server it started and deletes the scratch app and database. Evidence stays in `$EVIDENCE`, under the system temp folder, so copy out anything that must last. Run it after failed attempts too.
