"""Build the static report from saved results. Makes no API calls. Needs ffmpeg.

    python build_report.py            -> docs/index.html (the public page)
    python build_report.py --label    -> private/label/index.html (adds buttons for labelling by ear)
"""
import csv
import difflib
import json
import subprocess
import sys
from collections import Counter

from sarvam_api import ROOT

# Only public models. Beta results must never be added here.
MODELS = {"flash": "Bulbul v4 Flash", "v3": "Bulbul v3"}
CATEGORIES = {"money": "Money", "datetime": "Dates and times", "digits": "Digits",
              "places": "Place names", "tanglish": "Tanglish", "kural": "Thirukkural"}


def load_results(name):
    lines = (ROOT / "results" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line]


def load_labels():
    with open(ROOT / "labels.csv", encoding="utf-8-sig", newline="") as file:
        return {(row["model"], row["case_id"]): row for row in csv.DictReader(file)}


def mark_changes(expected, heard):
    """Split heard text into [word, changed] pairs so the page can underline differences."""
    old = [word.strip(".,?") for word in expected.split()]
    words = heard.split()
    changed = [True] * len(words)
    matcher = difflib.SequenceMatcher(None, old, [word.strip(".,?") for word in words], autojunk=False)
    for block in matcher.get_matching_blocks():
        for i in range(block.b, block.b + block.size):
            changed[i] = False
    return [[word, flag] for word, flag in zip(words, changed)]


def save_mp3(wav, mp3):
    if not mp3.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-b:a", "64k", str(mp3)], check=True)


def main():
    labelling = "--label" in sys.argv
    out = ROOT / ("private/label" if labelling else "docs")
    (out / "audio").mkdir(parents=True, exist_ok=True)
    labels = load_labels()
    results = {model: load_results(model) for model in MODELS}

    failures = []
    for model, rows in results.items():
        for row in rows:
            if row["result"] != "fail":
                continue
            name = f"audio/{model}-{row['id']}.mp3"
            save_mp3(ROOT / row["audio"], out / name)
            label = labels.get((model, row["id"]), {})
            failures.append({
                "model": model, "id": row["id"], "category": row["category"], "audio": name,
                "expected": row["spoken_text"], "heard": mark_changes(row["spoken_text"], row["heard"]),
                "label": label.get("label", ""), "note": label.get("note", "")})

    # Lead with clips that have a note, then speech errors, digits first
    failures.sort(key=lambda f: (not f["note"], f["label"] != "speech", f["category"] != "digits"))

    scores = []
    for key, name in [*CATEGORIES.items(), ("", "Total")]:
        counts = {m: Counter(r["result"] for r in rows if key in ("", r["category"])) for m, rows in results.items()}
        scores.append([name, {m: [c["pass"], c["alike"], c["fail"]] for m, c in counts.items()}])

    tasks = load_results("text_tasks")
    text = {"total": len(tasks), "passed": sum(t["result"] == "pass" for t in tasks),
            "misses": [{k: t[k] for k in ("message", "question", "answer", "reply")}
                       for t in tasks if t["result"] != "pass"]}

    data = json.dumps({"models": MODELS, "categories": CATEGORIES, "scores": scores,
                       "failures": failures, "text": text, "labelling": labelling}, ensure_ascii=False)
    page = (ROOT / "report_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(page.replace("__DATA__", data.replace("</", "<\\/")), encoding="utf-8")
    print(f"{out / 'index.html'}: {len(failures)} failures, {sum(bool(f['label']) for f in failures)} labelled by ear")


if __name__ == "__main__":
    main()
