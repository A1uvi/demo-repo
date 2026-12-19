---
name: verify-todo-consistency
description: "Check that overlapping or stale requests never lose a change or hit the wrong todo. Use when changing the todo table, the SQL in app.py, get_db, or the add, toggle, edit or delete routes."
---

# Verify todo consistency

**Property:** whatever order their database steps run in, requests sent from several tabs leave the list as if they had run one at a time, and each affects only the todo it names.

**Harm if broken:** a user loses a change, or a `Delete` clicked in an old tab removes a different todo.

## Run

```
.claude/skills/verify-todo-consistency/scripts/check.py --self-test
```

It takes a few seconds and needs only `venv/` with `requirements.txt`. It never touches the repo's `todo.db`. Leave out `--self-test` to check only the current code.

## How it works

No verifier runs on Python code that talks to SQLite, so this is an exhaustive bounded test of the real `app.py`, not a proof. It imports a copy of `app.py`, pauses each request before every `execute` and `commit`, and tries every order of those steps. SQLite's own locks stay in force. The final rows must match some one-at-a-time order, as described by `expected()` in `check.py`.

## Read the result

- **Exit 0, `HOLDS`:** the property holds within the scope below, and with `--self-test` every broken variant was caught.
- **Exit 1, `VIOLATION`:** the steps show which request ran which SQL, in order. `After` is what the database held and `Allowed` is what it could have held. If the steps are possible in the app and `Allowed` is what users should get, it is a bug in `app.py`. Report it and do not loosen the check. If `Allowed` is out of date because behavior changed on purpose, update `expected()`.
- **Exit 2:** the check no longer fits the code, or it missed a broken variant. Fix `check.py` before trusting it.

## Coverage

| Code in `app.py` | What the property relies on |
|---|---|
| `init_db` | `AUTOINCREMENT`, so an id is never reused and a stale tab cannot hit a newer todo |
| `get_db`, `close_db` | one connection per request |
| `add`, `toggle`, `edit` (POST), `delete` | one SQL write per request, committed, limited to `WHERE id = ?` |
| `edit` (POST), `submitted_priority` | an edit without a priority keeps the stored one inside that same write, not by reading it first |

Scope: every group of one to three requests from toggle 1, toggle 2, edit 2 without a priority, edit 2 to High, blank edit 2, delete 2, add at High and blank add, starting from two unfinished todos, one at the default priority and one at Low.

Not covered: four or more overlapping requests, longer histories, pages and GET requests, due-date handling, list order, invalid priorities, upgrading an older `todo.db`, two processes starting at once, crashes, and SQLite's 5-second lock timeout. SQL sent by a route other than `execute` on a connection or cursor is not traced.

**Sync commit:** `0f2776e06f593129d934e03e623eff8b0821d26c`

This is the last commit at which the check was confirmed to describe the code. See what changed since:

```
git diff 0f2776e06f593129d934e03e623eff8b0821d26c -- app.py
```

If the diff touches a function in the table, the check needs another look.

## Update it for an intended change

1. New write route or rule: add it to `OPS` and `expected()` in `scripts/check.py`. A new column also goes in `read_rows` and the rows in `check()`.
2. Changed SQL: update the matching entry in `VARIANTS`, so that it still breaks the new code.
3. Run with `--self-test`. It must hold and catch every variant.
4. Move the sync commit in both places above only after confirming that the table, `OPS` and `expected()` describe the code at that commit.
