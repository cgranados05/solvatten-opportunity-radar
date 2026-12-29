"""Turn a technical error into a few words for people. The details go to data/errors.log."""
import re
from datetime import datetime
from pathlib import Path

LOG = Path("data/errors.log")
REASONS = {
    "per day": "no free uses left today",
    "api key|api_key|\\b401\\b": "the key is not valid",
    "\\b503\\b|high demand|busy": "busy",
    "\\b429\\b": "too many requests at once",
    "timed out|timeout": "too slow",
    "\\b404\\b": "not found",
    "\\b403\\b": "access denied",
    "connection|resolve": "no connection",
    "permission": "a file is open in another program: close it",
}


def explain(error):
    """Save the details of an error and return a short reason."""
    details = f"{type(error).__name__}: {error}"
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as file:
        file.write(f"{datetime.now():%Y-%m-%d %H:%M} {details}\n")
    return next((reason for words, reason in REASONS.items()
                 if re.search(words, details, re.IGNORECASE)), "unknown problem, see data/errors.log")
