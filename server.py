"""Local-only service desk. Requires Python 3.10+ and no third-party packages."""
import argparse
from contextlib import closing
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sqlite3
import webbrowser

from backend.tickets import change, Conflict, new_ticket, respond

SITE = Path(__file__).parent / "web"
DEFAULT_DATA = Path(os.getenv("LOCALAPPDATA") or Path.home()) / "RelayIncidentDemo"
FILES = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
         "/style.css": ("style.css", "text/css"), "/mark.svg": ("mark.svg", "image/svg+xml")}


class LocalStore:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, data TEXT NOT NULL)")

    def get(self, key):
        with closing(sqlite3.connect(self.path)) as db:
            row = db.execute("SELECT data FROM tickets WHERE id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None

    def all(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [json.loads(row[0]) for row in db.execute("SELECT data FROM tickets")]

    def save(self, ticket, old=None):
        with closing(sqlite3.connect(self.path)) as db, db:
            if old:
                result = db.execute("UPDATE tickets SET data=? WHERE id=? AND data=?",
                                    (json.dumps(ticket), old["id"], json.dumps(old)))
            else:
                result = db.execute("INSERT OR IGNORE INTO tickets VALUES (?,?)",
                                    (ticket["id"], json.dumps(ticket)))
            if not result.rowcount:
                raise Conflict


def samples(store):
    """Fictional examples only, added once when creating a new demo database."""
    rows = [
        ("VPN connection keeps dropping", "Aisha Patel", "Network", 1, 0, 6,
         "The support team loses the VPN connection every few minutes."),
        ("Unable to sign in to payroll", "Rohan Mehta", "Access", 0, 1, 24,
         "The payroll portal returns to the sign-in page after I log in."),
        ("Suspicious email requesting credentials", "Sara Thomas", "Security", 0, 0, 48,
         "I received a message asking me to verify my password. I did not click the link."),
        ("Laptop screen flickers on startup", "Arjun Nair", "Hardware", 0, 2, 93,
         "The screen flickers for a few minutes after I start my laptop."),
        ("Shared drive unavailable", "Neha Shah", "Network", 2, 1, 145,
         "Employees across all departments cannot reach the shared drive."),
        ("Outlook freezes when opening attachments", "Karan Rao", "Software", 0, 0, 220,
         "Opening a PDF attachment causes Outlook to stop responding."),
        ("Printer offline on the second floor", "Maya Das", "Hardware", 1, 2, 310,
         "The second floor printer shows as offline for the accounts team."),
        ("Unable to update the desktop app", "Dev Singh", "Software", 1, 1, 450,
         "Three colleagues get the same error during the update."),
        ("New headset microphone not detected", "Priya Roy", "Hardware", 0, 2, 1510,
         "The laptop only offers the built-in microphone during calls."),
        ("Project folder permission denied", "Anil Verma", "Access", 0, 2, 1680,
         "I can open the team drive but cannot access the project folder."),
    ]
    from backend.tickets import IMPACTS, STATUSES
    start = datetime.now(timezone.utc)
    for i, (subject, name, cat, impact, status, minutes, desc) in enumerate(rows):
        created = start - timedelta(minutes=minutes)
        ticket = new_ticket(dict(subject=subject, requester=name, category=cat,
                                 impact=IMPACTS[impact], description=desc),
                            number=f"INC-{1010-i}", at=created.isoformat())
        for stage in range(1, status + 1):
            ticket = change(ticket, STATUSES[stage], (created + timedelta(minutes=stage*8)).isoformat())
        store.save(ticket)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Don't log arbitrary URLs or user input.

    def send(self, data, mime, code=200):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        host = f"127.0.0.1:{self.server.server_port}"
        origin = self.headers.get("Origin")
        return self.headers.get("Host") == host and origin in (None, "http://" + host)

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path not in FILES:
            return self.send_error(404)
        name, mime = FILES[self.path]
        self.send((SITE / name).read_bytes(), mime)

    def do_POST(self):
        if not self.allowed():
            return self.send_error(403)
        if self.path != "/tickets":
            return self.send_error(404)
        if self.headers.get_content_type() != "application/json":
            return self.send_error(415)
        try:
            size = int(self.headers["Content-Length"] or 0)
            if not 0 < size <= 16384:
                raise ValueError()
            event = json.loads(self.rfile.read(size))
        except (ValueError, RecursionError):
            logging.warning("invalid_body")
            result = {"error": "Invalid request.", "code": 400}
        else:
            result = self.server.process_event(event)
        self.send(json.dumps(result).encode(), "application/json", result.get("code", 200))


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--data", type=Path, default=DEFAULT_DATA)
    args.add_argument("--port", type=int, default=8765)
    args.add_argument("--empty", action="store_true", help="Skip examples for a new database.")
    args.add_argument("--open", action="store_true", help="Open the browser.")
    options = args.parse_args()
    options.data.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(options.data / "activity.log",
                                                      maxBytes=250000, backupCount=1)])
    path = options.data / "tickets.db"
    first = not path.exists()
    with ThreadingHTTPServer(("127.0.0.1", options.port), Handler) as server:
        store = LocalStore(path)
        server.process_event = lambda event: respond(event, store)
        if first and not options.empty:
            samples(store)
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Relay is running at {url}\nPress Ctrl+C to stop.", flush=True)
        if options.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
