"""Make the four steps work at the same time.

Every step is a thread: a worker that does its job while the others do theirs. A step does
not wait until the step before ends: it starts when there is a group of results ready."""
import sys
import threading
import time

import analyze
import collect
import create_cards
import research_agent
from errors import explain

# What every step waits for: 10 reports, 2 organisations and 2 descriptions.
# Only the last group can be smaller.
GROUPS = {"analyse": analyze.BATCH_SIZE, "research": 2, "cards": 2}
# How to find what is waiting and what to do with it.
WORK = {"analyse": (analyze.pending, analyze.score),
        "research": (research_agent.pending, research_agent.describe),
        "cards": (create_cards.pending, create_cards.create)}
MAX_FAILURES = 2   # after this number of failures in a row, the step stops

jobs = {step: {"running": False, "waiting": False, "ok": True, "log": ""}
        for step in ("collect", "analyse", "research", "cards")}


class Output:
    """Send what every step prints to its own place on the page."""

    def write(self, text):
        job = jobs.get(threading.current_thread().name)
        if job:
            job["log"] += text
        else:
            sys.__stdout__.write(text)

    def flush(self):
        sys.__stdout__.flush()


def is_working():
    return any(job["running"] for job in jobs.values())


def start_all():
    """Start the four steps. Each one follows the step before."""
    analyze.used_up.clear()
    start("collect", collect.main)
    start("analyse", work_in_groups, "analyse", "collect")
    start("research", work_in_groups, "research", "analyse")
    start("cards", work_in_groups, "cards", "research")


def start(step, task, *details):
    """Start one step in its own thread."""
    jobs[step].update(running=True, waiting=False, ok=True, log="")
    threading.Thread(target=run, args=(jobs[step], task, *details), name=step, daemon=True).start()


def run(job, task, *details):
    """Do the work of a step. A problem stops this step, but not the others."""
    try:
        if task(*details) is False:
            job["ok"] = False
    except SystemExit as reason:
        print(reason)
        job["ok"] = False
    except Exception as error:
        print(f"Stopped: {explain(error)}.")
        job["ok"] = False
    job.update(running=False, waiting=False)


def work_in_groups(step, before):
    """Work until the step before has ended and nothing is waiting. Return False if something failed."""
    find, do = WORK[step]
    tried, failures, complete = [], 0, True
    while True:
        last = not jobs[before]["running"]   # look at this first: later results are not lost
        waiting = [item for item in find() if item not in tried]
        if len(waiting) < GROUPS[step] and not (last and waiting):
            if last:
                return complete
            jobs[step]["waiting"] = True
            time.sleep(0.5)
            continue
        jobs[step]["waiting"] = False
        group = waiting[:GROUPS[step]]
        tried += group
        # Step 2 sends the whole group to Gemini in one call. The others go one by one.
        for item in [group] if step == "analyse" else group:
            failures = 0 if do(item) else failures + 1
            complete = complete and failures == 0
            if failures == MAX_FAILURES:
                return False
