"""Check that the published results are consistent. Free: no key and no API calls.

    python test_results.py

1. Every saved score still matches what the checker says today.
2. Every failed Tamil sentence has been labelled by a listener.
3. Every clip on the public pages exists.
4. ISSUES.md matches the saved results.
5. The Tamil wording matches the English lines on the page.
"""
import json
import re
import sys

import build_app
import cowork_test
import issues
from build_report import load_labels, load_results
from language_test import is_right, load_languages
from normaliser import judge
from runner import load_cases
from sarvam_api import ROOT
from text_tasks import judge_reply

sys.stdout.reconfigure(encoding="utf-8")

# file: which field holds the score of the whole clip
SCORED = {"flash": "result", "v3": "result", "human": "result", "repeat": "result", "workaround": "result",
          "settings-listen": "result", "settings-speak": "result", "settings-safe": "whole_result", "ordinary": "result", "ordinary-three": "result"}

problems = []
answers = {case["id"]: case["accepted_answers"] for case in load_cases()}

checked = 0
for name, field in SCORED.items():
    for row in load_results(name):
        accepted = row.get("accepted_answers") or ([re.sub(r"\D", "", row["number"])] if "number" in row else answers[row["case_id"]])
        now = judge(row.get("heard") or row["output"], accepted)
        checked += 1
        if now != row[field]:
            problems.append(f"{name} {row['id']}: saved as {row[field]}, the checker now says {now}")
languages = load_languages()
for name, field in (("languages", "result"), ("settings-safe-languages", "whole_result")):
    for row in load_results(name):
        now = "pass" if is_right(row["heard"], row["kind"], languages[row["language"]]["words"]) else "fail"
        checked += 1
        if now != row[field]:
            problems.append(f"{name} {row['id']}: saved as {row[field]}, the checker now says {now}")
for name in ("text_tasks", "text_tasks_main"):
    for row in load_results(name):
        checked += 1
        if judge_reply(row["reply"], row["answer"]) != row["result"]:
            problems.append(f"{name} {row['id']}: saved as {row['result']}, the checker now disagrees")
for (question, _, _, passed), row in zip(cowork_test.score(), load_results("cowork")):
    checked += 1
    if ("pass" if passed else "fail") != row["result"]:
        problems.append(f"cowork: the saved result is wrong for: {question}")
print(f"{checked} saved scores checked")

labels = load_labels()
order = build_app.blind_order()
if len(set(order)) != 40 or sum(name.startswith("safe|") for name in order) != 20:
    problems.append("The blind test should have 20 plain clips and 20 helper clips")
failures = [(model, row["id"]) for model in ("flash", "v3") for row in load_results(model) if row["result"] == "fail"]
problems += [f"No label for {model} {case}" for model, case in failures if (model, case) not in labels]
helper = load_results("settings-safe")
problems += [f"Helper clip {row['id']} is not marked right by ear, but the pages say all 20 are"
             for row in helper if labels.get(("safe", row["id"]), {}).get("label") != "right"]
print(f"{len(failures)} failures and {len(helper)} helper clips checked for a label")

clips = 0
for page in ("docs/index.html", "docs/app/index.html"):
    folder = (ROOT / page).parent
    data = (ROOT / page).read_text(encoding="utf-8")
    for clip in sorted(set(re.findall(r'"((?:app/)?audio/[^"]+\.mp3)"', data))):
        clips += 1
        if not (folder / clip).exists():
            problems.append(f"{page}: {clip} is missing")
print(f"{clips} clips on the public pages checked")

if (ROOT / "ISSUES.md").read_text(encoding="utf-8") != issues.markdown():
    problems.append("ISSUES.md is out of date. Run python issues.py")

page = (ROOT / "app_template.html").read_text(encoding="utf-8")
for code, saved in re.findall(r'"(\w+\.py)", "([\w-]+)", "[\w-]*"\],', page):
    if not (ROOT / code).exists() or not (ROOT / "results" / f"{saved}.jsonl").exists():
        problems.append(f"The product table links to a missing file: {code} or {saved}")

template = (ROOT / "app_template.html").read_text(encoding="utf-8")
labels_from_data = {f"{name}{end}" for name in ("Bulbul v4 Flash",) for end in (", as digits or signs", ", in words", ", take 2", " with the helper, run 1")}
for english, tamil in json.loads((ROOT / "tamil.json").read_text(encoding="utf-8")).items():
    if english not in template and english not in labels_from_data and english != "Tanglish":
        problems.append(f"tamil.json: this line is no longer on the page: {english}")
    if sorted(re.findall(r"{\d}", english)) != sorted(re.findall(r"{\d}", tamil)):
        problems.append(f"tamil.json: the gaps differ in: {english}")

print("\n".join(problems) or "All consistent")
sys.exit(bool(problems))
