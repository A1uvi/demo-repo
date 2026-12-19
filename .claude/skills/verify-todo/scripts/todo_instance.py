#!/usr/bin/env python3
"""Run a disposable copy of the todo app. See ../SKILL.md.

start             copy the working tree's app to scratch, run it on a free port
doctor  RUN       read-only: is this instance ours, current and healthy?
shot    RUN NAME [PATH]   screenshot a page (default /) to evidence/NAME.png
stop    RUN       stop the server, delete scratch state, keep evidence
"""
import filecmp
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
PYTHON = REPO / "venv/bin/python"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def get(url):
    with urllib.request.urlopen(url, timeout=2) as response:
        return response.status, response.read().decode()


def healthy(url):
    try:
        status, body = get(url)
        return status == 200 and "<title>Todo App</title>" in body
    except OSError:
        return False


def alive(pgid):
    try:
        os.killpg(pgid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def kill_group(pgid):
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pgid, sig)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.5)


def start():
    if not PYTHON.exists():
        sys.exit("No venv. Run: python3 -m venv venv && venv/bin/pip install -r requirements.txt")
    run = Path(tempfile.mkdtemp(prefix="verify-todo-"))
    (run / "evidence").mkdir()
    # app.py keeps todo.db beside itself, so a copy gets its own database.
    shutil.copytree(
        REPO, run / "app",
        ignore=shutil.ignore_patterns(".*", "venv", "__pycache__", "todo.db*"),
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with open(run / "evidence/server.log", "w") as log:
        server = subprocess.Popen(
            [PYTHON, "app.py"], cwd=run / "app", stdout=log, stderr=log,
            env={**os.environ, "PORT": str(port)}, start_new_session=True,
        )
    url = f"http://127.0.0.1:{port}"
    state = {"url": url, "pgid": server.pid, "db": str(run / "app/todo.db")}
    (run / "state.json").write_text(json.dumps(state))
    deadline = time.time() + 20
    while time.time() < deadline and server.poll() is None:
        if healthy(url):
            print(f"RUN={run}\nURL={url}\nDB={state['db']}\nEVIDENCE={run}/evidence")
            return
        time.sleep(0.2)
    kill_group(server.pid)
    shutil.rmtree(run / "app")
    (run / "state.json").unlink()
    sys.exit(f"App did not become ready. Log: {run}/evidence/server.log")


def load(run):
    path = run / "state.json"
    if not path.exists():
        sys.exit(f"{run} is not a running verify-todo instance")
    return json.loads(path.read_text())


def doctor(run):
    state = load(run)
    checks = {
        "process group alive": alive(state["pgid"]),
        "serves the todo app": healthy(state["url"]),
        "has its own database": Path(state["db"]).exists(),
        "same app.py as the repo": filecmp.cmp(REPO / "app.py", run / "app/app.py", False),
    }
    for folder in ("templates", "static"):
        files = [p.relative_to(REPO) for p in (REPO / folder).rglob("*") if p.is_file()]
        _, mismatch, errors = filecmp.cmpfiles(REPO, run / "app", files, shallow=False)
        checks[f"same {folder}/ as the repo"] = not (mismatch or errors)
    for name, ok in checks.items():
        print("ok  " if ok else "FAIL", name)
    sys.exit(0 if all(checks.values()) else 1)


def shot(run, name, path="/"):
    state = load(run)
    if not Path(CHROME).exists():
        sys.exit("Chrome not installed; keep the saved HTML as evidence instead")
    out = run / "evidence" / f"{name}.png"
    profile = run / "chrome"
    chrome = subprocess.Popen(
        [CHROME, "--headless", "--disable-gpu", "--no-first-run",
         f"--user-data-dir={profile}", "--window-size=800,700",
         f"--screenshot={out}", state["url"] + path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
    )
    try:
        chrome.wait(30)
    except subprocess.TimeoutExpired:
        pass  # Chrome can linger after writing the file.
    finally:
        kill_group(chrome.pid)
    if not out.exists():
        sys.exit("Chrome wrote no screenshot")
    print(out)


def stop(run):
    state = load(run)
    kill_group(state["pgid"])
    shutil.rmtree(run / "app")
    shutil.rmtree(run / "chrome", ignore_errors=True)
    (run / "state.json").unlink()
    print(f"Stopped. Evidence kept in {run}/evidence")


if __name__ == "__main__":
    command, *args = sys.argv[1:] or ["help"]
    if command == "start" and not args:
        start()
    elif command in ("doctor", "stop") and len(args) == 1:
        {"doctor": doctor, "stop": stop}[command](Path(args[0]))
    elif command == "shot" and len(args) in (2, 3):
        shot(Path(args[0]), *args[1:])
    else:
        sys.exit(__doc__)
