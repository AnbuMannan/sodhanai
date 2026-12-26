"""Test your own sentences: Bulbul speaks them, Saaras writes them down, and you get a page with the sound and the result.

    python own_test.py my_sentences.txt                       shows the cost
    python own_test.py my_sentences.txt --go                  runs it and saves private/own/index.html
    python own_test.py my_sentences.txt --helper --go         also tries our helper on the ones that change
    python own_test.py my_sentences.txt --language hi-IN --model v3 --go

One sentence per line. To say exactly what must come back, add it after a | sign:

    உங்கள் கணக்கு எண் 1111 2222.
    பேருந்து தூத்துக்குடி போகும். | தூத்துக்குடி
"""
import argparse
import html
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_report import mark_changes
from language_test import load_languages
from normaliser import ascii_digits, judge, normalise
from safe_numbers import LONG_NUMBER, TRIES, digit_groups, rewrite, speak_safely, voice_for
from sarvam_api import (ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, ApiError, is_spoken, speak, transcribe)

MOST = 100              # sentences in one run
LONGEST = 500           # characters in one sentence
LETTERS_PER_SECOND = 9  # for the estimate only
WORKERS = 4
VERDICTS = {"pass": "Right", "alike": "Sounds alike", "fail": "Changed", "check": "Check yourself", "error": "Did not run"}
MORNING = ("am", "காலை", "இரவு")          # அதிகாலை contains காலை
EVENING = ("pm", "மதியம்", "மாலை", "இரவு", "பிற்பகல்")


# ---------- Scoring ----------

def times(text):
    """Write clock times one way: 6 மணி 45 நிமிடம், 6.75 மணி and 18:45 all become 6:45."""
    text = re.sub(r"(\d+) மணி (\d+) நிமிட\S*", lambda m: f"{m[1]}:{int(m[2]):02}", text)
    text = re.sub(r"(\d+)\.(25|5|75)(?= மணி)", lambda m: f"{m[1]}:{ {'25': '15', '5': '30', '75': '45'}[m[2]]}", text)
    return re.sub(r"\b(1[3-9]|2[0-3]):(\d\d)", lambda m: f"{int(m[1]) - 12}:{m[2]}", text)


def facts(text):
    """The numbers in a Tamil sentence, as one string of digits, plus codes such as 4.10.2 with their dots."""
    text = re.sub(r"(லட்ச|கோடி|ஆயிர)(த்துக்கு|த்திற்கு|த்தில்|க்கு|யில்)", lambda m: {"லட்ச": "லட்சம்", "கோடி": "கோடி", "ஆயிர": "ஆயிரம்"}[m[1]], text)
    text = times(normalise(text))
    codes = [re.sub(" ", "", code) for code in re.findall(r"\d[\d ]*(?:\.\d[\d ]*){2,}", text)]
    return re.sub(r"\D", "", text), codes


def compare(given, heard, expected="", language="ta-IN"):
    """pass, alike or fail. "check" means we cannot tell for this language or sentence."""
    if language != "ta-IN":
        wanted, got = (re.sub(r"\D", "", ascii_digits(t)) for t in (expected or given, heard))
        return "pass" if wanted and wanted == got else "check"
    if expected:
        return judge(heard, [expected])
    if not facts(given)[0]:
        return judge(heard, [given])
    said, words = given.lower(), heard.lower()
    for sign, parts in (("am", MORNING), ("pm", EVENING)):
        if re.search(rf"\d ?{sign}\b", said) and not any(part in words for part in parts):
            return "fail"
    if facts(given) != facts(heard):
        return "fail"
    letters = set(re.findall(r"\b[A-Z]{2,}\b", given)) - {"AM", "PM"}
    return "check" if letters else "pass"  # Saaras writes TN as டிஎன், so we cannot compare those letters


# ---------- Running ----------

def read_sentences(text):
    """Returns [(sentence, what must come back)]."""
    rows = []
    for line in text.lstrip("\ufeff").splitlines():
        sentence, _, expected = (part.strip() for part in line.partition("|"))
        if sentence:
            rows.append((sentence, expected))
    if not rows:
        raise ValueError("There are no sentences yet")
    if len(rows) > MOST:
        raise ValueError(f"Please use {MOST} sentences or fewer in one run")
    if any(len(sentence) > LONGEST for sentence, _ in rows):
        raise ValueError(f"Please keep each sentence under {LONGEST} characters")
    return rows


def can_help(text, language):
    """Our helper changes long numbers in every language, and signs such as ¾ and AM in Tamil."""
    return bool(LONG_NUMBER.search(text)) or (language == "ta-IN" and rewrite(text) != text)


def clip_cost(text, model):
    return (len(text) * TTS_PRICE_PER_1000_CHARS[model] / 1000
            + max(3, len(text) / LETTERS_PER_SECOND) * STT_PRICE_PER_MINUTE / 60)


def helper_cost(text, model):
    """The most it can cost: every group recorded four times, then one check of the whole clip."""
    groups = [g for number in LONG_NUMBER.findall(text) for g in digit_groups(number)]
    return clip_cost(text, model) + len(groups) * TRIES * clip_cost("1 1 1 1", model)


def plan(rows, model, language="ta-IN", helper=False):
    """How many clips are new, and what they cost. Saved clips are free. The helper runs only on sentences that change."""
    new = [s for s, _ in rows if not is_spoken(s, model, True)]
    extra = sum(helper_cost(s, model) for s, _ in rows if helper and can_help(s, language))
    return {"count": len(rows), "new": len(new), "cost": round(sum(clip_cost(s, model) for s in new), 2), "helper": round(extra, 2)}


def help_with(given, expected, model, language):
    """Record the sentence again with safe_numbers.py. Returns its clip, what came back and the score."""
    try:
        audio, groups = speak_safely(given, model, language=language, workers=1)
        heard = transcribe(audio, model, language=language)
    except ApiError as error:
        return {"heard": str(error), "audio": None, "result": "error", "wrong": []}
    return {"heard": heard, "audio": audio, "result": compare(given, heard, expected, language), "groups": len(groups),
            "wrong": [g["group"] for g in groups if not g["ok"]]}


def run(rows, model, language, helper=False):
    def one(row):
        given, expected = row
        try:
            audio = speak(given, model, preprocess=True, language=language, speaker=voice_for(model, language))
            heard = transcribe(audio, model, language=language)
        except ApiError as error:
            return {"given": given, "expected": expected, "heard": str(error), "audio": None, "result": "error"}
        result = {"given": given, "expected": expected, "heard": heard, "audio": audio,
                  "result": compare(given, heard, expected, language)}
        if helper and result["result"] in ("fail", "check") and can_help(given, language):
            result["helped"] = help_with(given, expected, model, language)
        return result

    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(one, rows))


def save_page(results, model, language, folder):
    """One folder that works without the internet: index.html and the clips."""
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("clip*.wav"):
        old.unlink()
    cards, code = [], language.replace("od-", "or-")  # Sarvam says od, web pages say or
    for number, r in enumerate(results, 1):
        sound = ""
        if r["audio"]:
            shutil.copyfile(r["audio"], folder / f"clip{number}.wav")
            sound = f'<audio controls preload="none" src="clip{number}.wav" aria-label="Sentence {number}"></audio>'
        heard = " ".join(f"<mark>{html.escape(word)}</mark>" if changed and r["result"] != "pass" else html.escape(word)
                         for word, changed in mark_changes(r["given"], r["heard"])) if r["audio"] else html.escape(r["heard"])
        wanted = f'<dt>Must have</dt><dd lang="{code}">{html.escape(r["expected"])}</dd>' if r["expected"] else ""
        again = ""
        if "helped" in r:
            h = r["helped"]
            parts = "" if not h.get("groups") else (f" Checked in {h['groups']} short pieces, all right." if not h["wrong"]
                                                    else f" These pieces are still wrong: {', '.join(h['wrong'])}.")
            if h["audio"]:
                shutil.copyfile(h["audio"], folder / f"clip{number}-helper.wav")
            again = (f'<section class="{h["result"]}"><h3>With our helper: {VERDICTS[h["result"]].lower()}</h3><p>{parts.strip()}</p><dl><dt>Heard</dt>'
                     f'<dd lang="{code}">{html.escape(h["heard"])}</dd></dl>'
                     + (f'<audio controls preload="none" src="clip{number}-helper.wav" aria-label="Sentence {number} with our helper"></audio>' if h["audio"] else "")
                     + "</section>")
        cards.append(f'<li class="{r["result"]}"><h2>{number}. {VERDICTS[r["result"]]}</h2><dl><dt>Given</dt>'
                     f'<dd lang="{code}">{html.escape(r["given"])}</dd>{wanted}<dt>Heard</dt><dd lang="{code}">{heard}</dd></dl>{sound}{again}</li>')
    counts = ", ".join(f"{sum(r['result'] == key for r in results)} {name.lower()}" for key, name in VERDICTS.items()
                       if any(r["result"] == key for r in results))
    name = {"flash": "Bulbul v4 Flash", "v3": "Bulbul v3"}[model]
    page = PAGE.replace("__TITLE__", f"{len(results)} {'sentence' if len(results) == 1 else 'sentences'}: {counts}").replace(
        "__ABOUT__", f"{name}, {load_languages()[language]['name']}, written down by Saaras v4").replace("__CARDS__", "\n".join(cards))
    path = folder / "index.html"
    path.write_text(page, encoding="utf-8")
    return path


def summary(results):
    """A short table in Markdown, for a GitHub check."""
    def cell(text):
        return " ".join(html.escape(text).replace("|", "&#124;").split())

    right = sum(r["result"] in ("pass", "alike") for r in results)
    lines = [f"### Sodhanai: {right} of {len(results)} came back right", "", "| Result | Given | Heard |", "|---|---|---|"]
    lines += [f"| {VERDICTS[r['result']]} | {cell(r['given'])} | {cell(r['heard'])} |" for r in results]
    return "\n".join(lines + ["", "Bulbul or Saaras can be the one that is wrong, so listen to the clips before you decide.", ""])


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Your sentences - Sodhanai</title><style>
body{font:17px/1.5 "Anek Tamil","Nirmala UI","Noto Sans",system-ui,sans-serif;color:#17191f;max-width:820px;margin:auto;padding:24px 16px}
h1{font-size:30px;line-height:1.2;margin:0}h2{font-size:18px;margin:0}ol{list-style:none;padding:0}p{color:#5b606b}
li{border:1px solid #d6d9df;border-left:8px solid #1d5b3f;border-radius:10px;padding:14px 16px;margin:12px 0}
.fail,.error{border-left-color:#b3201a}.alike,.check{border-left-color:#b97f00}
dl{display:grid;grid-template-columns:90px minmax(0,1fr);gap:4px 10px;margin:8px 0}dt{color:#5b606b}dd{margin:0;font-size:19px;overflow-wrap:anywhere}
section{border-left:5px solid #1d5b3f;background:#f2f3f5;border-radius:8px;padding:10px 14px;margin-top:12px}h3{font-size:17px;margin:0}section p{margin:2px 0}
section.fail,section.error{border-left-color:#b3201a}section.check,section.alike{border-left-color:#b97f00}
mark{background:#fdeae8;color:#b3201a;text-decoration:underline}audio{width:100%;height:40px}
</style></head><body><main><h1>__TITLE__</h1><p>__ABOUT__</p>
<p><b>Right</b> means every number came back the same, or the whole sentence if it has no numbers. Other words may still differ, and
Saaras can also be the one that is wrong, so listen before you decide. It often miscounts long rows of zeros, even when every
short piece was right.</p>
<ol>
__CARDS__
</ol></main></body></html>"""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Test your own sentences")
    parser.add_argument("file", type=Path)
    parser.add_argument("--model", choices=["flash", "v3"], default="flash")
    parser.add_argument("--language", choices=list(load_languages()), default="ta-IN")
    parser.add_argument("--helper", action="store_true", help="try safe_numbers.py on the sentences that change")
    parser.add_argument("--go", action="store_true", help="run it, after you have seen the cost")
    parser.add_argument("--out", type=Path, default=ROOT / "private" / "own")
    parser.add_argument("--strict", action="store_true", help="end with an error if a number changed, for automatic checks")
    parser.add_argument("--max-rupees", type=float, help="stop before sending anything if the estimate is higher")
    parser.add_argument("--summary", type=Path, help="also add a short table to this Markdown file")
    args = parser.parse_args()
    try:
        rows = read_sentences(args.file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    cost = plan(rows, args.model, args.language, args.helper)
    print(f"{cost['count']} {'sentence' if cost['count'] == 1 else 'sentences'}, {cost['new']} new, up to {2 * cost['new']} API calls, about ₹{cost['cost']:.2f} before GST")
    if cost["helper"]:
        print(f"The helper runs only on sentences that change. It could add up to ₹{cost['helper']:.2f}")
    if args.max_rupees is not None and cost["cost"] + cost["helper"] > args.max_rupees:
        sys.exit(f"Stopped: this could cost more than ₹{args.max_rupees:g}. Nothing was sent.")
    if not args.go:
        return print("Add --go to run it.")
    results = run(rows, args.model, args.language, args.helper)
    for r in results:
        print(f"{VERDICTS[r['result']].upper()}: {r['given']} | {r['heard']}")
        if "helped" in r:
            print(f"   with our helper, {VERDICTS[r['helped']['result']].lower()}: {r['helped']['heard']}")
    print(f"Saved: {save_page(results, args.model, args.language, args.out)}")
    if args.summary:
        with open(args.summary, "a", encoding="utf-8") as file:
            file.write(summary(results))
    bad = sum(r["result"] in ("fail", "error") for r in results)
    if args.strict and bad:
        sys.exit(f"{bad} of {len(results)} did not come back right. Listen to the clips, or see safe_numbers.py for long numbers.")


if __name__ == "__main__":
    main()
