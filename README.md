# Flask Todo App

A minimal full-stack todo app: Flask + Jinja2 templates + SQLite.

## Run

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5001. Todos persist in `todo.db` (created automatically, gitignored).

### Port

The app listens on **5001** by default. Override it with the `PORT` environment variable:

```
PORT=8000 python app.py
```

Port 5000 is deliberately avoided: on macOS, AirPlay Receiver binds `*:5000`, and it
answers with `HTTP 403 — You don't have authorization to view this page` whenever this
app is not running. Use `http://127.0.0.1:...` rather than `localhost`, since `localhost`
can resolve to IPv6 `::1`, where AirPlay listens but this app does not.
