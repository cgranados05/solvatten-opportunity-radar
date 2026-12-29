"""Step 1: collect recent water reports from ReliefWeb and save them to data/reports.json."""
import re
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.parse import quote

import feedparser
import requests

from errors import explain
from files import read_json, write_json

DAYS = 14          # how far back we look
MAX_CHARS = 4000   # how much text we keep from each report
OUTPUT = Path("data/reports.json")

# Order matters: current countries first, then priority markets, then the rest.
COUNTRIES = [
    "Mozambique", "Uganda", "Kenya", "Zambia", "Madagascar", "Morocco",
    "Peru", "Bolivia (Plurinational State of)", "Ecuador", "Colombia",
    "Paraguay", "Venezuela (Bolivarian Republic of)", "Brazil", "Argentina",
    "Chile", "Uruguay", "Guyana", "Suriname", "Haiti", "Guatemala", 
    "Honduras","El Salvador",
]
FEED = "https://reliefweb.int/updates/rss.xml?search="
TOPIC = 'theme.name:"Water Sanitation Hygiene"'


def clean(html):
    """Remove HTML tags and extra spaces."""
    text = unescape(re.sub(r"<[^>]+>", " ", html))
    return re.sub(r"\s+", " ", text).strip()


def collect_country(country, since):
    """Return the recent reports of one country."""
    url = FEED + quote(f'country.name:"{country}" AND {TOPIC}')
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    reports = []
    for entry in feedparser.parse(response.content).entries:
        date = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
        if date >= since:
            reports.append({
                "title": entry.title,
                "link": entry.link,
                "pdf": entry.enclosures[0].href if entry.enclosures else "",
                "date": date.date().isoformat(),
                "source": entry.get("author", "unknown"),
                "found_in": [country],
                "text": clean(entry.get("summary", ""))[:MAX_CHARS],
            })
    return reports


def main():
    since = datetime.now(timezone.utc) - timedelta(days=DAYS)
    # The link is the key, so each report is kept only once. We keep the recent ones that we had.
    reports = {report["link"]: report for report in read_json(OUTPUT)
               if report["date"] >= since.date().isoformat()}
    failed = []
    for country in COUNTRIES:
        try:
            found = collect_country(country, since)
        except requests.RequestException as error:
            print(f"{country}: could not be read ({explain(error)})")
            failed.append(country)
            continue
        print(f"{country}: {len(found)} reports")
        for report in found:
            known = reports.setdefault(report["link"], report)
            if country not in known["found_in"]:
                known["found_in"].append(country)
        write_json(OUTPUT, list(reports.values()))   # step 2 can already use these
        time.sleep(0.5)  # be polite with the website

    if len(failed) == len(COUNTRIES):
        raise SystemExit("No country could be read. Check your internet connection.")

    print(f"\nDone: {len(reports)} different reports.")


if __name__ == "__main__":
    main()
