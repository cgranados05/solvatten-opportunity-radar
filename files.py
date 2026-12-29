"""Read and save the files of the project.

The four steps work at the same time: with the lock, only one of them can use a file."""
import csv
import json
import threading

lock = threading.RLock()


def read_json(path):
    with lock:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def write_json(path, data):
    with lock:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def read_csv(path):
    if not path.exists():
        return []
    with lock, path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, columns, rows):
    with lock, path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, columns, extrasaction="ignore", restval="")
        writer.writeheader()
        writer.writerows(rows)
