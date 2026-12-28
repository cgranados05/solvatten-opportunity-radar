"""The app: a page on this computer that runs the four programs, without opening the code.

Start it with a double click on start_app.bat. Only this computer can open the page.
The app does not decide anything: a person checks every step before the next one."""
import json
import os
import re
import subprocess
import sys
import threading
import webbrowser
from datetime import date, datetime
from html import unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from google import genai

os.chdir(Path(__file__).parent)   # the programs look for their files in this folder

from create_cards import CARDS, CHECKS
from errors import explain
from research_agent import ANALYSIS, CHECKED, COLUMNS, DRAFT, REPORTS, read_csv, write_csv

PORT = 8020
ADDRESS = f"http://127.0.0.1:{PORT}"
# The key stays out of the project folder: nobody can share it by mistake.
KEY_FILE = Path.home() / ".opportunity_radar_key"
PROGRAMS = {"collect": "collect.py", "analyse": "analyze.py",
            "research": "research_agent.py", "cards": "create_cards.py"}
FILES = {"collect": REPORTS, "analyse": ANALYSIS, "research": DRAFT, "cards": CARDS}

job = {"step": "", "running": False, "ok": True, "log": ""}   # the program that is working now
lock = threading.Lock()                                       # only one program at a time


# --- The Gemini key ---

def load_key():
    """Use the key of this Windows user. If there is none, use the key saved by the app."""
    if not os.environ.get("GEMINI_API_KEY") and KEY_FILE.exists():
        os.environ["GEMINI_API_KEY"] = KEY_FILE.read_text(encoding="utf-8").strip()


def save_key(data):
    """Ask Google if the key works and save it. Return the problem."""
    new_key = data["key"].strip()
    if not re.fullmatch(r"[\w.-]{20,200}", new_key, re.ASCII):
        return "This does not look like a Gemini key. Copy it again."
    try:
        client = genai.Client(api_key=new_key, http_options={"timeout": 20000})
        client.models.list(config={"page_size": 1})   # this does not use the free requests
    except Exception as error:
        return f"The key could not be checked: {explain(error)}."
    KEY_FILE.write_text(new_key, encoding="utf-8")
    os.environ["GEMINI_API_KEY"] = new_key   # the four programs read it from here
    return ""


# --- Run the programs ---

def start(step, *options):
    """Start one program, if no other is working. Return True if it has started."""
    program = PROGRAMS[step]   # an unknown step stops here
    with lock:
        if job["running"]:
            return False
        job.update(step=step, running=True, ok=True, log="")
    threading.Thread(target=run, args=(program, *options), daemon=True).start()
    return True


def run(program, *options):
    """Run a program and keep everything it prints, to show it on the page."""
    try:
        process = subprocess.Popen([sys.executable, "-u", "-X", "utf8", program, *options],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   encoding="utf-8", errors="replace")
        for line in process.stdout:
            job["log"] += line
        job["ok"] = process.wait() == 0
    except OSError as error:
        job.update(ok=False, log=str(error))
    job["running"] = False


# --- Read and save the results ---

def key(row):
    return row["name"], row["country"]


def read_checked():
    return [row for row in read_csv(CHECKED) if row["checked_on"] != "TO CHECK"]


def read_drafts():
    """The descriptions of the agent that wait for a person."""
    known = {key(row) for row in read_checked()}
    return [row for row in read_csv(DRAFT)
            if row["checked_on"] == "CHECK AGAIN" or key(row) not in known]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def read_cards():
    """Return the basic data of every card."""
    cards = []
    for path in sorted(CARDS.glob("*.html")):
        page = path.read_text(encoding="utf-8")
        saved = re.search(r'(?s)<script type="application/json" id="saved">(.*?)</script>', page)
        if saved:   # cards of old versions do not have it
            saved = json.loads(saved[1])
            title = re.search(r"<title>(.*?)</title>", page)[1]
            cards.append({"file": path.name, "title": unescape(title), "subject": saved["draft"]["email_subject"],
                          "language": saved["language"], "to": saved["contact"]["email"],
                          "warnings": len(saved["problems"])})
    return cards


def read_state():
    """Everything the page needs to show. While a program works, its files can be incomplete."""
    state = {"job": job, "has_key": bool(os.environ.get("GEMINI_API_KEY")),
             "can_change_key": KEY_FILE.exists()}
    if not job["running"]:
        reports = read_json(ANALYSIS)
        wanted = {(r["organisation"], r["country"]) for r in reports if r["action"] == "contact"}
        state["results"] = {
            "collect": [{name: report[name] for name in ("title", "link", "date", "source", "found_in")}
                        for report in read_json(REPORTS)],
            "analyse": reports, "checked": read_checked(), "cards": read_cards(),
            "research": [row for row in read_drafts() if key(row) in wanted]}
        state["last_run"] = {step: f"{datetime.fromtimestamp(path.stat().st_mtime):%d %b, %H:%M}"
                             for step, path in FILES.items() if path.exists()}
        state["last_run"].setdefault("research", "")   # it can have nothing new to research
    return state


def review(data):
    """Remove a report that a person does not agree with, or put it back. Return the problem.

    The next steps only use the reports with the action "contact"."""
    before, after = ("contact", "removed") if data["remove"] else ("removed", "contact")
    reports = read_json(ANALYSIS)
    for report in reports:
        if (report["link"], report["action"]) == (data["link"], before):
            report["action"] = after
            ANALYSIS.write_text(json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf-8")
            return ""
    return "This report has changed. Press F5 to see the last version."


def close_draft(row):
    """The person has decided: this description does not wait any more."""
    drafts = read_csv(DRAFT)
    for draft in drafts:
        if key(draft) == key(row):
            draft["checked_on"] = "TO CHECK"
    write_csv(DRAFT, drafts)
    return ""


def approve(row):
    """Save one organisation, corrected by a person, in organisations.csv. Return the problem."""
    if key(row) not in {key(draft) for draft in read_drafts()}:
        return "This organisation is not waiting for a check."
    row = {column: " ".join(str(row.get(column, "")).split()) for column in COLUMNS}
    row["checked_on"] = date.today().isoformat()
    for column, text in row.items():
        if not text or text.startswith("NOT "):
            return f'Complete the box "{column.replace("_", " ")}" first.'
    if not re.match(r"https?://", row["website"]):
        return "The website must start with https://"
    # The new description takes the place of the old one, if there is one.
    write_csv(CHECKED, [old for old in read_csv(CHECKED) if key(old) != key(row)] + [row])
    return close_draft(row)


# --- The web page ---

class Page(BaseHTTPRequestHandler):
    def reply(self, content, kind="application/json", status=200):
        body = (json.dumps(content) if kind == "application/json" else content).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def is_ours(self):
        """Other websites open in the browser must not be able to use the app."""
        origin = self.headers.get("Origin", ADDRESS if self.command == "GET" else "")
        return f"http://{self.headers.get('Host')}" == ADDRESS == origin

    def do_GET(self):
        path = self.path.split("?")[0]
        card = re.fullmatch(r"/cards/([a-z0-9-]+\.html)", path)
        if not self.is_ours():
            self.reply({"error": "Not allowed."}, status=403)
        elif path == "/":
            self.reply(Path("app.html").read_text(encoding="utf-8"), "text/html")
        elif path == "/state":
            self.reply(read_state())
        elif card and (CARDS / card[1]).exists():
            self.reply((CARDS / card[1]).read_text(encoding="utf-8"), "text/html")
        else:
            self.reply({"error": "This page does not exist."}, status=404)

    def do_POST(self):
        try:
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if not self.is_ours():
                return self.reply({"error": "Not allowed."}, status=403)
            problem = self.act(json.loads(body))
        except PermissionError:
            problem = "organisations.csv is open in another program. Close it and try again."
        except (ValueError, KeyError, TypeError, AttributeError):
            problem = "The app did not understand this."
        self.reply({"error": problem}, status=400 if problem else 200)

    def act(self, data):
        """Do what the page asks. Return the problem, or an empty text."""
        busy = "Another step is working. Wait until it ends."
        if self.path == "/run":
            return "" if start(data["step"]) else busy
        changes = {"/review": review, "/approve": approve, "/keep": close_draft,
                   "/key": save_key}
        if self.path in changes:
            with lock:   # one change at a time, and never while a program works
                return busy if job["running"] else changes[self.path](data)
        if self.path == "/again" and key(data) in {key(row) for row in read_checked()}:
            return "" if start("research", "--again", *key(data)) else busy
        if self.path == "/fix" and re.fullmatch(r"[a-z0-9-]+", data["card"]):
            checks = " ".join(c for c in data["checks"] if c == "warnings" or c in CHECKS)
            started = start("cards", "--fix", data["card"], f"--checks={checks}",
                            f"--comment={data['comment']}")
            return "" if started else busy
        return "The app did not understand this."

    def log_message(self, *args):
        pass   # keep the black window clean


class Server(ThreadingHTTPServer):
    allow_reuse_address = False   # if the app is already open, do not open it twice


def main():
    load_key()
    try:
        server = Server(("127.0.0.1", PORT), Page)
    except OSError:
        print("The app is already open.")
        webbrowser.open(ADDRESS)
        return
    print(f"The app is open in your browser: {ADDRESS}\nClose this window to stop it.")
    webbrowser.open(ADDRESS)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
