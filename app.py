"""Run with py app.py, then visit the address printed in the terminal."""
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
import csv
import json
import os
import sqlite3
import subprocess
import webbrowser

from database import load_csv, read_query
from questions import builtin_sql, ollama_sql

ROOT = Path(__file__).resolve().parent
PORT = int(os.getenv("QUERYAI_PORT", "8765"))


class App(BaseHTTPRequestHandler):
    server_version = "QueryAI/1"
    def reply(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            return self.reply(200, {"app": "QueryAI"})
        files = {"/": ("index.html", "text/html"), "/sample.csv": ("sample.csv", "text/csv")}
        if self.path not in files:
            return self.reply(404, {"error": "Unknown page."})
        name, mime = files[self.path]
        self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if self.path != "/query":
            return self.reply(404, {"error": "Unknown endpoint."})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {"error": "Send application/json."})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 2_000_000:
                return self.reply(413, {"error": "Use a smaller CSV (under 1 MB)."})
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or not isinstance(body.get("csv"), str):
                raise ValueError("Send CSV text.")
            db, schema, count = load_csv(body["csv"])
            with closing(db):
                question = body.get("question", "")
                if not isinstance(question, str) or len(question) > 500:
                    raise ValueError("Use a question under 500 characters.")
                engine = ollama_sql if body.get("engine") == "ollama" else builtin_sql
                sql = engine(question, schema) if question.strip() else "SELECT * FROM sales LIMIT 8"
                result = read_query(db, sql)
                self.reply(200, dict(result, sql=sql, count=count, schema=schema))
        except (ValueError, csv.Error, sqlite3.Error, OSError, KeyError, TypeError) as error:
            self.reply(400, {"error": str(error)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run QueryAI on this computer.")
    parser.add_argument("--open-browser", action="store_true", help="Open the app in your browser")
    parser.add_argument("--app-window", action="store_true", help="Open a dedicated Windows app window")
    parser.add_argument("--desktop", action="store_true", help="Open queryai.localhost in a browser tab")
    parser.add_argument("--port", type=int, default=PORT, help="Use 0 for an available port")
    args = parser.parse_args()
    address = "http://queryai.localhost"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 80 if args.desktop else args.port), App)
    except OSError:
        if not args.desktop:
            raise
        with closing(HTTPConnection("127.0.0.1", 80, timeout=2)) as existing:
            try:
                existing.request("GET", "/health", headers={"Host": "queryai.localhost"})
                response = existing.getresponse()
                if response.status == 200 and response.getheader("Server", "").startswith("QueryAI/1 "):
                    webbrowser.open_new_tab(address)
                    parser.exit()
            except (OSError, HTTPException):
                pass
        parser.exit(1, "QueryAI could not use local port 80. Check if another app is using it.\n")
    with server:
        if not args.desktop:
            address = f"http://127.0.0.1:{server.server_port}"
        print(f"QueryAI is running at {address}", flush=True)
        if args.app_window:
            for folder in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                for executable in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
                    browser = Path(os.environ.get(folder, "")) / executable
                    if browser.is_absolute() and browser.is_file():
                        break
                else:
                    continue
                subprocess.Popen([str(browser), f"--app={address}"])
                break
            else:
                parser.exit(1, "The desktop launcher requires Chrome or Edge.\n")
        elif args.open_browser or args.desktop:
            webbrowser.open_new_tab(address)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
