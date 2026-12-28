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

import blind_test
import build_app
import cowork_test
import ear_set
import helper_cost
import helper_speed
import issues
import own_test
import recheck
from build_report import load_labels, load_results
from language_test import is_right, load_languages
from normaliser import judge
from runner import load_cases
from sarvam_api import ROOT
from text_tasks import judge_reply

sys.stdout.reconfigure(encoding="utf-8")

# file: which field holds the score of the whole clip
SCORED = {"flash": "result", "v3": "result", "human": "result", "repeat": "result", "workaround": "result",
          "settings-listen": "result", "settings-speak": "result", "settings-safe": "whole_result", "ordinary": "result", "ordinary-v3": "result", "ordinary-three": "result", "ordinary-three-v3": "result", "ordinary-three-helper": "result"}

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
quick = build_app.quick_order()
if len(quick) != 10 or sum(name.startswith("safe|") for name in quick) != 5:
    problems.append("The short blind test should have 5 plain clips and 5 helper clips")
for clips in (order, quick):  # answers copied from the app must read back, and a missing one must be refused
    lines = [f"blind {order.index(name) + 1}: wrong, nine zeros" for name in clips]
    if [row["clip"] for row in blind_test.read_answers("\n".join(lines), order, quick, "listener 9")] != clips:
        problems.append("Blind test: copied answers do not read back")
    try:
        blind_test.read_answers("\n".join(lines[1:]), order, quick, "listener 9")
        problems.append("Blind test: accepted answers with a clip missing")
    except ValueError:
        pass
if set(quick) & {name for names in build_app.game_clips(build_app.all_clips()) for name in names}:
    problems.append("The game gives away clips from the short blind test")
cost = helper_cost.summary()
written = {"flash": ("0.05", "0.13", "0.15", "9.4"), "v3": ("0.08", "0.14", "0.19", "9.0")}  # in README.md and RESULTS.md
for model, numbers in written.items():
    now = tuple(f"{cost[model][k]:.2f}" for k in ("plain_rupees", "plain_checked_rupees", "rupees")) + (f"{cost[model]['calls']:.1f}",)
    if now != numbers:
        problems.append(f"Helper cost on {model}: the pages say {numbers}, the counts say {now}")
times = {way: (f"{s['seconds']:.1f}", f"{s['slowest']:.1f}") for way, s in helper_speed.summary().items()}
if times != {"plain": ("3.1", "5.8"), "one": ("7.5", "12.2"), "together": ("3.0", "4.0")}:
    problems.append(f"Helper times: README.md and RESULTS.md are out of date, the results say {times}")
blind = load_results("blind")
for listener in {row["listener"] for row in blind}:
    if [row["clip"] for row in blind if row["listener"] == listener] not in (order, quick):
        problems.append(f"Blind test: the clips of {listener} do not match the test")
first = [row for row in blind if row["listener"] == "listener 1"]
if (blind_test.count(first, False), blind_test.count(first, True)) != ((14, 20), (20, 20)):
    problems.append("Blind test: the README, RESULTS.md and report say 14 of 20 plain and 20 of 20 with the helper")
top = (ROOT / "README.md").read_text(encoding="utf-8")
for listener in {row["listener"] for row in blind}:
    theirs = [row for row in blind if row["listener"] == listener]
    line = "| {} | {} | {} of {} | {} of {} |".format(listener.capitalize(), len(theirs), *blind_test.count(theirs, False), *blind_test.count(theirs, True))
    if line not in top:
        problems.append(f"The README's listener table needs this row: {line}")
for check, row in zip(recheck.build_checks(), load_results("recheck"), strict=True):
    if (check["issue"], check["on"]) != (row["issue"], row["on"]) or row["now"] != f"{sum(map(check['right'], row['answers']))} of {len(row['answers'])}":
        problems.append(f"Re-check of {row['issue']} on {row['on']}: the saved count is wrong")
if any(row["verdict"] == "Looks fixed" for row in load_results("recheck")):
    problems.append("A bug report looks fixed, but the pages say none do")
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

flash = [json.loads(line) for line in (ROOT / "results/flash.jsonl").read_text(encoding="utf-8").splitlines()]
passed = [sum(row["category"] == name and row["result"] == "pass" for row in flash) for name in ("datetime", "places", "money")]
if passed != [24, 24, 23]:
    problems.append(f"The report's summary says 24, 24 and 23 of 25 passed on v4 Flash, but the results say {passed}")
ordinary = [[json.loads(line)["result"] for line in (ROOT / f"results/{name}.jsonl").read_text(encoding="utf-8").splitlines()] for name in ("ordinary", "ordinary-v3")]
if ordinary != [["pass"] * 20] * 2 or build_app.long_number_pattern() != {"ordinary": [60, 62], "three": [18, 20], "repeated": [41, 110]}:
    problems.append("RESULTS.md and safe_numbers.py say 20 of 20 on both models, then 60 of 62, 18 of 20 and 41 of 110")
marked = {row["clip"]: row["voice"] for row in ear_set.rows()}
for number in ("08", "23"):  # the before and after buttons on The fix page
    if (marked.get(f"repeat-flash-digits-{number}-take2"), marked.get(f"safe-flash-digits-{number}-safe-run1")) != ("wrong", "right"):
        problems.append(f"The fix page plays digits-{number} as wrong before and right after, but the labels differ")
share = (ROOT / "docs/play/index.html").read_text(encoding="utf-8")  # the link people share: its picture, and the page it opens
if "../app/#play" not in share or (ROOT / "docs/play/preview.png").read_bytes()[16:24] != bytes.fromhex("000004b000000276"):
    problems.append("docs/play/ must open the game and have a 1200 by 630 picture")
problems += [f"docs/app/audio/digit-{name}.mp3 is missing. Run python digit_sounds.py" for name in [*"0123456789", "intro"]
             if not (ROOT / f"docs/app/audio/digit-{name}.mp3").exists()]
for page in ("call", "messages", "secret", "judge", "check", "guess", "fix", "pick", "ear"):
    if f"../app/#{page}" not in (ROOT / "docs" / page / "index.html").read_text(encoding="utf-8") or (ROOT / "docs" / page / "preview.png").read_bytes()[16:24] != bytes.fromhex("000004b000000276"):
        problems.append(f"docs/{page}/ must open its page and have a 1200 by 630 picture")
causes = [sum(row["label"] == cause for key, row in labels.items() if key[0] in ("flash", "v3")) for cause in ("speech", "transcript", "unsure")]
if causes != [37, 14, 16]:
    problems.append(f"The README says 37 failures came from the voice, 14 from Saaras and 16 unsure, but the labels say {causes}")
verdicts = [labels[key]["label"] for key in (("flash", "digits-23"), ("v3", "digits-09"), ("safe", "flash-digits-23-safe-run1")) if key in labels]
if verdicts != ["speech", "transcript", "right"]:  # the Judge page tells visitors who slipped
    problems.append(f"The Judge page's three verdicts differ from the labels: {verdicts}")
table = ear_set.rows()
game = build_app.game_clips(build_app.all_clips())  # the Play page needs five different numbers, some that Saaras got right and some it did not
if len(game) < 5 or len({build_app.all_clips()[key]["r"] for keys in game for key in keys}) != 2:
    problems.append("The Play page needs at least five numbers, with both right and wrong Saaras answers")
reminders = load_results("reminder")
problems += [f"reminder {row['id']} {row['way']}: scored {row['result']}" for row in reminders if row["result"] != own_test.compare(row["text"], row["heard"])]
by_ear = {way: sum(labels[("reminder", f"{row['id']}-{way}")]["label"] == "right" for row in reminders if row["way"] == way) for way in ("plain", "helper")}
if by_ear != {"plain": 2, "helper": 3}:
    problems.append(f"The pages say the reminders were right by ear in 2 of 3 plain and 3 of 3 helper clips, but the labels say {by_ear}")
for model in ("v4-flash", "v3"):  # both pages say this about 1000 0000 0001
    heard = [row["voice"] for row in table if row["bulbul"] == model and row["source"] == "Bulbul" and "digits-09" in row["clip"]]
    if sorted(heard) != ["right", "right", "wrong"]:
        problems.append(f"The pages say 1000 0000 0001 was right in 2 of 3 recordings by ear, but {model} has {heard}")
folder = ROOT / "ear_set"
if (folder / "clips.csv").read_text(encoding="utf-8-sig") != ear_set.as_csv(table) or (folder / "README.md").read_text(encoding="utf-8") != ear_set.guide(table):
    problems.append("ear_set is out of date. Run python ear_set.py")
problems += [f"ear_set: {row['clip']} has no sound" for row in table if not (ROOT / "docs/app" / row["audio"].removeprefix(ear_set.SITE)).exists()]
if [ear_set.count(table), ear_set.count(table, voice="right"), ear_set.count(table, voice="right", saaras="wrong")] != [122, 60, 30]:
    problems.append("ear_set: the README and the app say 122 clips, 60 with a right voice, 30 of them wrong in Saaras")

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

for english, tamil in json.loads((ROOT / "tamil_pages.json").read_text(encoding="utf-8")).items():
    gaps, links = [[set(re.findall(rule, line)) for line in (english, tamil)] for rule in (r"{\d+}", r"\[\d+\]")]
    if gaps[0] != gaps[1] or links[0] != links[1]:
        problems.append(f"tamil_pages.json: a number or a link is lost in: {english}")

print("\n".join(problems) or "All consistent")
sys.exit(bool(problems))
