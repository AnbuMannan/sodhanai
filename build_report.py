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

from language_test import VALUES
from sarvam_api import ROOT

# Only public models. Beta results must never be added here.
MODELS = {"flash": "Bulbul v4 Flash", "v3": "Bulbul v3"}
CATEGORIES = {"money": "Money", "datetime": "Dates and times", "digits": "Digits",
              "places": "Place names", "tanglish": "Tanglish", "kural": "Thirukkural"}

# What each human recording shows, written after comparing it with the Bulbul clips
HUMAN_NOTES = {
    "digits-09": "Saaras dropped two zeros. All ten were read.",
    "digits-23": "Saaras got it right, so the extra sevens came from Bulbul v4 Flash.",
    "money-14": "Saaras wrote ₹10,05,50,000, the same mistake as on both Bulbul models.",
    "money-24": "Saaras wrote முக்கால், so Bulbul is the one skipping the ¾ sign.",
    "tanglish-06-mixed": "Saaras changed casual சாப்டியா to formal சாப்பிட்டியா.",
}


# The other Sarvam products: what was tested, what went well, and which misses to show
PRODUCTS = [
    {"file": "document-ai", "name": "Document AI (Parse)",
     "test": "Read the same sentences from 10 printed pages, 5 clean and 5 blurred on purpose.",
     "good": "Every long number was read correctly, even on the blurred page.",
     "unit": "lines read exactly", "show": ["money-23-clean", "money-24-blurred", "kural-0616-clean"]},
    {"file": "sarvam-translate", "name": "Sarvam Translate",
     "test": "Tamil to English: does every amount, date, number and place survive? Only these facts are scored, not the rest of the meaning.",
     "good": "All 25 digit sentences kept every digit.",
     "unit": "sentences kept every fact", "show": ["money-09", "datetime-20", "places-11"]},
    {"file": "mayura", "name": "Mayura",
     "test": "The same 100 sentences and the same scoring.",
     "good": "It kept amounts that Sarvam Translate got wrong, such as ₹12.5 லட்சம்.",
     "unit": "sentences kept every fact", "show": ["money-18", "digits-09", "places-13"]},
    {"file": "transliterate", "name": "Transliteration",
     "test": "Turn Tanglish in English letters into Tamil script, then let Bulbul v4 Flash speak it.",
     "good": "Without this step, only 4 of the 11 lines passed. One clip per line, so this is a hint, not proof.",
     "unit": "lines passed", "show": ["tanglish-06-roman", "tanglish-11-roman"]},
    {"file": "language-id", "name": "Language Identification",
     "test": "Is Tanglish recognised as Tamil, in English letters and in mixed script?",
     "good": "It named Tamil every time.",
     "unit": "lines recognised", "show": []},
    {"file": "dictate", "name": "Dictate",
     "test": "The 5 human clips and 50 Bulbul digit clips that Saaras had already heard.",
     "good": "Its raw transcript was the same as Saaras's on all 55 clips, so it repeats the same mistakes.",
     "unit": "clips right", "show": ["v3-digits-08"]},
    {"file": "prism", "name": "Sarvam Prism",
     "test": "Can it replace our checker? It compared the original and the transcript for 200 money, date, digit and place clips.",
     "good": "It caught 12 of the 19 wrong transcripts and accepted 173 of the 181 good ones. We asked one question wording, so a better one may score higher.",
     "unit": "clips judged right", "show": ["v3-digits-09", "flash-digits-08", "flash-datetime-17"]},
    {"file": "dubbing", "name": "Content Studio (Dubbing API)",
     "test": "Dub six Tamil clips into English with a stock voice. Does the number, amount or date survive? Saaras wrote down the English audio.",
     "good": "The subtitles had four of six right. For 1111 2222 3333 4444 and 7777777 the subtitle was right, but Saaras heard one extra digit in the voice. Nobody has checked these by ear.",
     "unit": "values right", "show": ["v3-ta-IN-reference", "v3-ta-IN-account", "v3-ta-IN-registration"]},
]


LANGUAGE_CLIPS = ["v3-hi-IN-reference", "flash-bn-IN-account", "v3-od-IN-account", "v3-kn-IN-profit"]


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


def summarise_product(product, out):
    """Count the passes and pick the misses to show, straight from the saved results."""
    rows = load_results(product["file"])
    if product["file"] == "document-ai":
        rows = [{**line, "id": f"{line['id']}-{page['id'].split('-')[1]}"} for page in rows for line in page["lines"]]
    by_id = {row["id"]: row for row in rows}
    misses = [by_id[name] for name in product["show"]]
    assert all(row["result"] == "fail" for row in misses)
    shown = []
    for row in misses:
        shown.append({"input": row["input"], "output": row["output"]})
        if product["file"] == "dubbing":  # the only product here that makes audio of its own
            shown[-1].update(subtitle=row["subtitle"], audio=f"audio/dubbing-{row['id']}.mp3")
            save_mp3(ROOT / row["audio"], out / shown[-1]["audio"])
    return {**product, "passed": sum(row["result"] == "pass" for row in rows), "total": len(rows),
            "misses": shown}


def summarise_repeats():
    """For each digit sentence: how many of the five fresh takes passed, per model."""
    table = {}
    for row in load_results("repeat"):
        passed = table.setdefault(row["case_id"], {"sentence": row["input"], **{m: [0, 0] for m in MODELS}})[row["model"]]
        passed[0] += row["result"] == "pass"
        passed[1] += 1
    return list(table.values())


def summarise_fix():
    """The numbers tried with safe_numbers.py: takes that passed as plain Bulbul, and with the helper."""
    table = {}
    for row in load_results("settings-safe"):
        entry = table.setdefault(row["case_id"], {**{m: [[0, 0], [0, 0]] for m in MODELS}})
        entry["number"] = row["text"].rstrip(".").split("எண் ")[-1]
        entry[row["model"]][1][0] += row["whole_result"] == "pass"
        entry[row["model"]][1][1] += 1
    for row in load_results("repeat"):
        if row["case_id"] in table:
            table[row["case_id"]][row["model"]][0][0] += row["result"] == "pass"
            table[row["case_id"]][row["model"]][0][1] += 1
    return list(table.values())


def summarise_workaround():
    """For each fact and way of writing it: how many of the three takes passed, per model."""
    table = {}
    for row in load_results("workaround"):
        cell = table.setdefault(row["fact"], {}).setdefault(row["way"], {m: [0, 0] for m in MODELS})[row["model"]]
        cell[0] += row["result"] == "pass"
        cell[1] += 1
    return list(table.items())


def summarise_voice_agent():
    """Passes for each case, and the conversations that failed."""
    rows = load_results("voice-agent")
    cases = {}
    for row in rows:
        cell = cases.setdefault(row["case"], [0, 0])
        cell[0] += row["result"] == "pass"
        cell[1] += 1
    speakers = {"assistant": "Agent", "user": "Caller"}
    misses = [{"case": r["case"], "turns": [[speakers[t["role"]], t["content"]] for t in r["transcript"] if t["content"] != "[USER_ENDS]"]}
              for r in rows if r["result"] != "pass"]
    return {"passed": sum(r["result"] == "pass" for r in rows), "total": len(rows), "cases": list(cases.items()), "misses": misses}


def summarise_languages(out):
    """Passes per value and per language, plus a few clips to play."""
    rows = load_results("languages")
    names = {code: entry["name"] for code, entry in
             json.loads((ROOT / "languages.json").read_text(encoding="utf-8")).items()}

    def count(field, key):
        cells = {}
        for model in MODELS:
            chosen = [r["result"] == "pass" for r in rows if r["model"] == model and r[field] == key]
            cells[model] = [sum(chosen), len(chosen)]
        return cells

    clips = []
    for row in rows:
        if row["id"] in LANGUAGE_CLIPS:
            name = f"audio/language-{row['id']}.mp3"
            save_mp3(ROOT / row["audio"], out / name)
            clips.append({"title": f"{names[row['language']]}, {MODELS[row['model']]}", "audio": name, "lang": row["language"].replace("od-", "or-"),
                          "expected": row["text"], "heard": mark_changes(row["text"], row["heard"])})
    return {"values": [[value, count("kind", kind)] for kind, value in VALUES.items()],
            "languages": [[name, count("language", code)] for code, name in names.items()], "clips": clips}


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

    human = []
    for row in load_results("human"):
        name = f"audio/human-{row['id']}.mp3"
        save_mp3(ROOT / row["audio"], out / name)
        human.append({"model": "human", "id": row["id"], "category": row["category"], "audio": name,
                      "expected": row["spoken_text"], "heard": mark_changes(row["spoken_text"], row["heard"]),
                      "label": "", "note": HUMAN_NOTES[row["id"]]})

    scores = []
    for key, name in [*CATEGORIES.items(), ("", "Total")]:
        counts = {m: Counter(r["result"] for r in rows if key in ("", r["category"])) for m, rows in results.items()}
        scores.append([name, {m: [c["pass"], c["alike"], c["fail"]] for m, c in counts.items()}])

    tasks = load_results("text_tasks")
    text = {"total": len(tasks), "passed": sum(t["result"] == "pass" for t in tasks),
            "misses": [{k: t[k] for k in ("message", "question", "answer", "reply")}
                       for t in tasks if t["result"] != "pass"]}

    data = json.dumps({"models": MODELS, "categories": CATEGORIES, "scores": scores,
                       "failures": failures, "human": human, "text": text,
                       "products": [summarise_product(p, out) for p in PRODUCTS], "repeats": summarise_repeats(), "languages": summarise_languages(out),
                       "workaround": summarise_workaround(), "fix": summarise_fix(), "agent": summarise_voice_agent(),
                       "labelling": labelling}, ensure_ascii=False)
    page = (ROOT / "report_template.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(page.replace("__DATA__", data.replace("</", "<\\/")), encoding="utf-8")
    print(f"{out / 'index.html'}: {len(failures)} failures, {sum(bool(f['label']) for f in failures)} labelled by ear")


if __name__ == "__main__":
    main()
