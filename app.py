"""Sodhanai on your own PC: the same page as the public one, plus Run, saved labels and Share.

    python app.py      then open http://127.0.0.1:8130

It listens only on this computer. The API key stays in .env and is never sent to the page.
This process cannot spend credits by itself: only a test that you start from the Run page can.
"""
import csv
import json
import os
import re
import subprocess
import sys
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.environ["SODHANAI_OFFLINE"] = "1"  # makes every API call in this process stop before it is sent

import build_app
import language_test
import own_test
import product_tests
import runner
import settings_test
import text_tasks
import workaround_test
from sarvam_api import ROOT, ApiError, is_spoken
from token_factory import CHAT_MODEL, MAIN_MODEL, is_answered

PORT = 8130
NOTES = ROOT / "private" / "app_state.json"
OWN = ROOT / "private" / "own_sentences.txt"
LABELS = ("speech", "transcript", "checker", "unsure", "right")
POINTS = [("Building stage", 30), ("Live link", 10), ("Demo video", 10), ("Ten languages", 20), ("README", 5), ("Shipped", 50)]

# id: (name, what it does, script and options, rough cost of one new item in rupees)
TESTS = {
    "flash": ("Tamil sentences, v4 Flash", "150 sentences", ["runner.py", "--model", "flash"], 0.14),
    "v3": ("Tamil sentences, v3", "150 sentences", ["runner.py", "--model", "v3"], 0.17),
    "repeat": ("Digit repeats", "9 failed sentences, 5 fresh takes, 2 models", ["product_tests.py", "repeat"], 0.13),
    "workaround": ("Workaround", "Numbers as digits, spaced out and in words", ["workaround_test.py"], None),
    "verbatim": ("Saaras verbatim mode", "95 clips Saaras has heard", ["settings_test.py", "listen"], 0.06),
    "settings": ("Bulbul settings", "5 hard numbers, steadier and slower", ["settings_test.py", "speak"], 0.13),
    "safe": ("Safe numbers helper", "5 hard numbers in small groups", ["settings_test.py", "safe"], 0.25),
    "safe-languages": ("Helper in nine more languages", "2 numbers in each, in small groups", ["settings_test.py", "safe-languages"], 0.25),
    "languages": ("Ten languages", "6 values in each language", ["language_test.py"], 0.12),
    "questions": ("Sarvam 105B, conversational", "30 questions with one exact answer", ["text_tasks.py"], 0.01),
    "questions-main": ("Sarvam 105B, main model", "The same 30 questions, and it thinks first", ["text_tasks.py", "--main"], 0.05),
    "prism": ("Sarvam Prism", "200 transcripts to judge", ["product_tests.py", "prism"], 0.001),
    "dubbing": ("Dubbing API", "6 clips into English", ["product_tests.py", "dubbing"], 3.5),
    "document-ai": ("Document AI", "10 printed pages", ["product_tests.py", "document-ai"], 0.5),
    "dictate": ("Dictate", "55 clips Saaras has heard", ["product_tests.py", "dictate"], 0.06),
    "sarvam-translate": ("Sarvam Translate", "100 sentences into English", ["product_tests.py", "sarvam-translate"], 0.08),
    "mayura": ("Mayura", "100 sentences into English", ["product_tests.py", "mayura"], 0.08),
    "transliterate": ("Transliteration", "11 Tanglish lines, then spoken", ["product_tests.py", "transliterate"], 0.22),
    "language-id": ("Language Identification", "25 Tanglish lines", ["product_tests.py", "language-id"], 0.02),
}
NO_TRIAL = {"questions", "questions-main"}

lock = threading.Lock()
job = {}       # the test that is running, or the last one
own = {}       # your own sentences, after you asked for the cost
need_clips = set()  # tests that cannot run until the Tamil sentences have
counted = {}   # test id -> number of new items, until something runs


def count_new(test):
    """How many items are not saved yet. Reads the cache only."""
    if test in ("flash", "v3"):
        return sum(not is_spoken(c["spoken_text"], test, c["category"] in runner.PREPROCESS) for c in runner.load_cases())
    if test == "workaround":
        return len(workaround_test.new_items(workaround_test.all_items()))
    if test == "languages":
        return sum(language_test.run(item)["result"] == "error" for item in language_test.all_items())
    if test in ("questions", "questions-main"):
        lines = (ROOT / "text_tasks.jsonl").read_text(encoding="utf-8").splitlines()
        model = MAIN_MODEL if test == "questions-main" else CHAT_MODEL
        return sum(not is_answered(text_tasks.make_prompt(json.loads(line)), model) for line in lines if line)
    in_settings = {"verbatim": "listen", "settings": "speak", "safe": "safe", "safe-languages": "safe-languages"}
    load_items, run = settings_test.TESTS[in_settings[test]] if test in in_settings else product_tests.TESTS[test]
    need_clips.discard(test)
    missing = 0
    for item in load_items():
        try:
            run(item)
        except FileNotFoundError:  # these tests reuse clips that an earlier test makes
            missing += 1
            need_clips.add(test)
        except ApiError:
            missing += 1
    return missing


def describe_tests():
    rows = []
    for test, (name, about, _, price) in TESTS.items():
        if test not in counted:
            counted[test] = count_new(test)
        new = counted[test]
        cost = workaround_test.cost_of(workaround_test.new_items(workaround_test.all_items())) if price is None else new * price
        rows.append({"id": test, "name": name, "about": about, "new": new, "cost": round(cost, 2), "can_try": test not in NO_TRIAL})
    return rows


def load_notes():
    if NOTES.exists():
        return json.loads(NOTES.read_text(encoding="utf-8"))
    return {"posted": [], "checked": []}


def load_posts(posted):
    """Drafts from private/posts*.md: a ## day, then **1. Name** and a text block."""
    days = {}
    for path in sorted((ROOT / "private").glob("posts*.md")):
        for day, body in re.findall(r"^## (.+?)\n(.*?)(?=^## |\Z)", path.read_text(encoding="utf-8"), re.M | re.S):
            for name, text in re.findall(r"\*\*(.+?)\*\*[^\n]*\n+```text\n(.*?)\n```", body, re.S):
                days.setdefault(day, []).append({"id": f"{day} {name}", "name": name, "text": text, "done": f"{day} {name}" in posted})
    return days


def job_view():
    return {k: job[k] for k in ("name", "log", "running", "code")} if job else None


def state():
    notes = load_notes()
    return {"own_done": (build_app.PREVIEW / "own" / "index.html").exists(), "key": bool(os.environ.get("SARVAM_API_KEY")), "tests": describe_tests(), "job": job_view(), "posts": load_posts(notes["posted"]),
            "checklist": [{"name": name, "points": points, "done": i in notes["checked"]} for i, (name, points) in enumerate(POINTS)]}


def save_label(body):
    clip = build_app.all_clips().get(f"{body.get('model')}|{body.get('id')}")
    if not clip or body.get("label") not in LABELS:
        raise ValueError("Unknown clip or label")
    path = ROOT / "labels.csv"
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        fields, rows = reader.fieldnames, list(reader)
    key = (body["model"], body["id"])
    row = next((r for r in rows if (r["model"], r["case_id"]) == key), None)
    if row is None:
        row = {"model": key[0], "case_id": key[1], "expected": clip["e"], "heard": clip["h"]}
        rows.append(row)
    row.update(label=body["label"], note=str(body.get("note", ""))[:300], checked_by="Anbalagan, by ear")
    temporary = path.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)
    return {"saved": True}


def save_tick(body):
    notes = load_notes()
    ticked = notes["posted" if body.get("kind") == "post" else "checked"]
    if body.get("done") and body.get("id") not in ticked:
        ticked.append(body.get("id"))
    elif not body.get("done") and body.get("id") in ticked:
        ticked.remove(body.get("id"))
    NOTES.write_text(json.dumps(notes, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"saved": True}


def follow(process):
    for line in process.stdout:
        job["log"] = (job["log"] + line)[-20000:]
    job["code"] = process.wait()
    counted.clear()
    job["running"] = False


def start_test(body):
    if body.get("test") not in TESTS or body.get("how") not in ("try", "go"):
        raise ValueError("Unknown test")
    if job.get("running"):
        raise ValueError("Another test is still running")
    if body["test"] in need_clips:
        raise ValueError("This test reuses clips. Run the Tamil sentences on v4 Flash and v3, and the digit repeats, first")
    name, _, command, _ = TESTS[body["test"]]
    if body["how"] == "go":
        command = [*command, "--go"]
    elif command[0] == "runner.py":
        command = [*command, "--limit", "5"]
    elif command[0] in ("language_test.py", "workaround_test.py", "settings_test.py"):
        command = [*command, "--try"]  # product_tests.py tries a few items when --go is missing
    return launch(name, command)


def plan_own(body):
    """Keep the sentences typed on the Run page and say what they would cost. Sends nothing."""
    if job.get("running"):
        raise ValueError("Another test is still running")
    model, language = body.get("model"), body.get("language")
    if model not in ("flash", "v3") or language not in language_test.load_languages():
        raise ValueError("Choose a model and a language")
    text = str(body.get("text", ""))
    helper = bool(body.get("helper"))
    cost = own_test.plan(own_test.read_sentences(text), model, language, helper)
    OWN.parent.mkdir(parents=True, exist_ok=True)
    OWN.write_text(text, encoding="utf-8")
    own.clear()
    own.update(cost, command=["own_test.py", str(OWN), "--model", model, "--language", language, "--out", str(build_app.PREVIEW / "own"),
                            *(["--helper"] if helper else [])])
    return cost


def start_own(_):
    if job.get("running"):
        raise ValueError("Another test is still running")
    if not own:
        raise ValueError("Ask for the cost first")
    return launch("Your own sentences", [*own["command"], "--go"])


def launch(name, command):
    environment = {k: v for k, v in os.environ.items() if k != "SODHANAI_OFFLINE"}
    process = subprocess.Popen([sys.executable, "-u", *command], cwd=ROOT, env={**environment, "PYTHONUTF8": "1"},
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    job.clear()
    job.update(name=name, log="", running=True, code=None, process=process)
    threading.Thread(target=follow, args=(process,), daemon=True).start()
    return job_view()


def stop_test(_):
    if job.get("running"):
        job["process"].terminate()
    return {"stopped": True}


def export(_):
    return {"path": build_app.build(build_app.PREVIEW).relative_to(ROOT).as_posix()}


GET = {"/api/state": state, "/api/job": job_view, "/api/data": lambda: build_app.page_data(build_app.PREVIEW)}
POST = {"/api/label": save_label, "/api/tick": save_tick, "/api/run": start_test, "/api/own-plan": plan_own, "/api/own-run": start_own, "/api/stop": stop_test, "/api/export": export}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(build_app.PREVIEW), **kwargs)  # only this folder is served

    def is_ours(self):
        """Refuse other websites that try to reach this app through your browser."""
        address = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in address and (not origin or origin.removeprefix("http://") in address)

    def reply(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def answer(self, action, *args):
        try:
            with lock:
                data = action(*args)
        except ValueError as error:
            return self.reply({"error": str(error)}, 400)
        self.reply(data)

    def do_GET(self):
        if not self.is_ours():
            return self.reply({"error": "Not allowed"}, 403)
        if self.path == "/api/job":  # answered at once, so the log keeps moving
            return self.reply(job_view())
        if self.path in GET:
            return self.answer(GET[self.path])
        super().do_GET()

    def do_HEAD(self):
        return super().do_HEAD() if self.is_ours() else self.reply({"error": "Not allowed"}, 403)

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if not self.is_ours() or self.headers.get("X-Sodhanai") != "1" or self.path not in POST or size > 200_000:
            return self.reply({"error": "Not allowed"}, 403)
        try:
            body = json.loads(self.rfile.read(size))
        except ValueError:
            return self.reply({"error": "Bad request"}, 400)
        self.answer(POST[self.path], body)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("Preparing the page...")
    build_app.build(build_app.PREVIEW)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)

    def count_early():  # so the Run page is ready sooner
        with lock:
            describe_tests()
    threading.Thread(target=count_early, daemon=True).start()
    print(f"Sodhanai is open at http://127.0.0.1:{PORT}  (Ctrl+C stops it)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        stop_test(None)
