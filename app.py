"""The app: a page on this computer that runs the four steps, without opening the code.

Start it with a double click on start_app.bat. Only this computer can open the page.
The app never sends anything: a person checks every card before using its email."""
import csv
import io
import json
import os
import re
import sys
import threading
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from google import genai

os.chdir(Path(__file__).parent)   # the programs look for their files in this folder

import files
import pipeline
from create_cards import CARDS, CHECKS, card_path, create, fix_card
from errors import explain
from files import read_csv, read_json, write_csv, write_json
from research_agent import (ANALYSIS, CHECKED, COLUMNS, DRAFT, REPORTS, describe, name_of,
                            read_contacts, read_described, read_wanted, ready)

PORT = 8020
ADDRESS = f"http://127.0.0.1:{PORT}"
# The key stays out of the project folder: nobody can share it by mistake.
KEY_FILE = Path.home() / ".opportunity_radar_key"
FILES = {"collect": REPORTS, "analyse": ANALYSIS, "research": DRAFT, "cards": CARDS}

turn = threading.Lock()   # one change at a time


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
    os.environ["GEMINI_API_KEY"] = new_key   # the four steps read it from here
    return ""


# --- Read the results ---

def read_organisations():
    """The organisations of step 3, with a mark if they need a person."""
    drafts = {name_of(row): row for row in read_csv(DRAFT)}
    described = read_described()
    organisations = []
    for organisation in read_wanted():
        row = described.get(organisation)
        again = organisation in drafts and drafts[organisation]["checked_on"] == "CHECK AGAIN"
        if row:
            row = drafts[organisation] if again else row
            organisations.append({**row, "needs_person": again or not ready(row)})
    return organisations


def read_cards():
    """The basic data of the cards. If a person removes an organisation, its card is not shown."""
    cards = []
    for organisation in read_wanted():
        path = card_path(organisation)
        page = path.read_text(encoding="utf-8") if path.exists() else ""
        saved = re.search(r'(?s)<script type="application/json" id="saved">(.*?)</script>', page)
        if saved:   # cards of old versions do not have it
            saved = json.loads(saved[1])
            cards.append({"file": path.name, "name": organisation[0], "country": organisation[1],
                          "subject": saved["draft"]["email_subject"], "language": saved["language"],
                          "to": saved["contact"]["email"], "contact_page": saved["contact"]["page"],
                          "warnings": len(saved["problems"])})
    return cards


def read_state():
    """Everything the page needs to show."""
    working = pipeline.is_working()   # look at this first: the page asks again while it is true
    return {
        "working": working, "jobs": pipeline.jobs, "groups": pipeline.GROUPS,
        "has_key": bool(os.environ.get("GEMINI_API_KEY")), "can_change_key": KEY_FILE.exists(),
        "wanted": len(read_wanted()),
        "results": {
            "collect": [{name: report[name] for name in ("title", "link", "date", "source", "found_in")}
                        for report in read_json(REPORTS)],
            "analyse": read_json(ANALYSIS), "research": read_organisations(), "cards": read_cards()},
        "last_run": {step: f"{datetime.fromtimestamp(path.stat().st_mtime):%d %b, %H:%M}"
                     for step, path in FILES.items() if path.exists()}}


# --- The CSV to download ---

def list_separator():
    """Excel only opens the file well with the separator of this Windows: a comma or a semicolon."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\International") as settings:
            return winreg.QueryValueEx(settings, "sList")[0][:1] or ","
    except (ImportError, OSError):
        return ","


def make_csv():
    """One line for every organisation: who they are, how to contact them and why."""
    cards = {name_of(card): card for card in read_cards()}
    reports = {}
    for report in read_contacts():   # the best score is first
        reports.setdefault((report["organisation"], report["country"]), report)
    described = read_described()
    lines = [["Organisation", "Country", "Contact email", "Contact page", "Type", "What they do",
              "Where they work", "Website", "Proof", "Checked by a person", "Score", "Why", "Report",
              "Report link"]]
    for organisation, report in reports.items():
        if organisation in described:
            row, card = described[organisation], cards.get(organisation, {})
            checked = "no" if row["checked_on"] == "TO CHECK" else row["checked_on"]
            lines.append([*organisation, card.get("to", ""), card.get("contact_page", ""), row["type"],
                          row["what_they_do"], row["where_they_work"], row["website"], row["proof"],
                          checked, str(report["score"]), report["reason"], report["title"], report["link"]])
    file = io.StringIO(newline="")
    # Excel can read a text that starts with these symbols as a formula: the quote stops it.
    csv.writer(file, delimiter=list_separator()).writerows(
        [f"'{text}" if text.startswith(("=", "+", "-", "@")) else text for text in line]
        for line in lines)
    return "\ufeff" + file.getvalue()   # the first symbol tells Excel that there are accents


# --- What a person can change ---

def review(data):
    """Remove a report that a person does not agree with, or put it back. Return the problem.

    The next steps only use the reports with the action "contact"."""
    before, after = ("contact", "removed") if data["remove"] else ("removed", "contact")
    with files.lock:   # step 2 can be saving new reports
        reports = read_json(ANALYSIS)
        for report in reports:
            if (report["link"], report["action"]) == (data["link"], before):
                report["action"] = after
                write_json(ANALYSIS, reports)
                return ""
    return "This report has changed. Press F5 to see the last version."


def close_draft(row):
    """The person has decided: this description does not wait any more."""
    drafts = read_csv(DRAFT)
    for draft in drafts:
        if name_of(draft) == name_of(row):
            draft["checked_on"] = "TO CHECK"
    write_csv(DRAFT, COLUMNS, drafts)
    return ""


def approve(data):
    """Save the description of an organisation, corrected by a person. Return the problem."""
    organisation = name_of(data)
    old = read_described().get(organisation)
    if not old or organisation not in read_wanted():
        return "This organisation is not in the list."
    row = {column: " ".join(str(data.get(column, "")).split()) for column in COLUMNS}
    row["checked_on"] = date.today().isoformat()
    for column, text in row.items():
        if not text or text.startswith("NOT "):
            return f'Complete the box "{column.replace("_", " ")}" first.'
    if not re.match(r"https?://", row["website"]):
        return "The website must start with https://"
    # The new description takes the place of the old one, if there is one.
    others = [other for other in read_csv(CHECKED) if name_of(other) != organisation]
    write_csv(CHECKED, COLUMNS, [*others, row])
    close_draft(row)
    update_card(organisation, old, row)
    return ""


def update_card(organisation, old, new):
    """The card must use the new description. A new website also needs a new contact."""
    path = card_path(organisation)
    if new["website"] != old["website"]:
        path.unlink(missing_ok=True)
    if not path.exists():
        pipeline.start("cards", create, organisation)
    elif any(new[column] != old[column] for column in ("type", "what_they_do", "where_they_work")):
        pipeline.start("cards", fix_card, path.stem, [], "The description of the organisation has "
                       "changed: use the new one.")


# --- The web page ---

class Page(BaseHTTPRequestHandler):
    def reply(self, content, kind="application/json", status=200, download=""):
        body = (json.dumps(content) if kind == "application/json" else content).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if download:
            self.send_header("Content-Disposition", f'attachment; filename="{download}"')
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
        elif path == "/download":
            self.reply(make_csv(), "text/csv", download=f"opportunity_radar_{date.today()}.csv")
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
        with turn:
            if self.path == "/review":   # also while the steps work: the next ones skip it
                return review(data)
            if pipeline.is_working():
                return "The app is working. Wait until it ends."
            if self.path == "/run":
                pipeline.start_all()
                return ""
            changes = {"/approve": approve, "/keep": close_draft, "/key": save_key}
            if self.path in changes:
                return changes[self.path](data)
            if self.path == "/again" and name_of(data) in read_described():
                pipeline.start("research", describe, name_of(data))
                return ""
            if self.path == "/fix" and re.fullmatch(r"[a-z0-9-]+", data["card"]):
                checks = [check for check in data["checks"] if check == "warnings" or check in CHECKS]
                pipeline.start("cards", fix_card, data["card"], checks, str(data["comment"]))
                return ""
        return "The app did not understand this."

    def log_message(self, *args):
        pass   # keep the black window clean


class Server(ThreadingHTTPServer):
    allow_reuse_address = False   # if the app is already open, do not open it twice


def main():
    load_key()
    sys.stdout = pipeline.Output()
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
