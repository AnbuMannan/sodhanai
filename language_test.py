"""The same numbers, amounts and date in ten Indian languages: Bulbul speaks, Saaras writes.

    python language_test.py           shows the plan and cost
    python language_test.py --try     runs one sentence per language
    python language_test.py --go      runs everything
"""
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from sarvam_api import ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, ApiError, speak, transcribe

sys.stdout.reconfigure(encoding="utf-8")

VALUES = {"account": "1111 2222 3333 4444", "reference": "1000 0000 0001", "registration": "7777777",
          "profit": "₹10,05,00,050", "loan": "₹25,50,000", "date": "15/03/2026"}
KINDS = {"account": "digits", "reference": "digits", "registration": "digits",
         "profit": "amount", "loan": "amount", "date": "date"}

# v3 uses the same voice everywhere. v4 Flash voices belong to one language, and Odia has none.
V3_VOICE = "gokul"
WORKERS = 4
SECONDS_PER_CLIP = 7  # for the estimate only


def load_languages():
    return json.loads((ROOT / "languages.json").read_text(encoding="utf-8"))


def ascii_digits(text):
    """Turn १२३ or ௧௨௩ into 123."""
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def find_numbers(text, words):
    """All numbers in the text. 10 crore 5 lakh 50 becomes 100500050."""
    text = ascii_digits(text).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    sizes = {"100": words["hundred"], "1000": words["thousand"], "100000": words["lakh"], "10000000": words["crore"]}
    numbers, total, sized = [], 0, False
    for number, after in re.findall(r"(\d+(?:\.\d+)?)\s*([^\d\s]*)", text):
        size = next((int(s) for s, names in sizes.items() if any(after.startswith(n) for n in names)), None)
        if size:
            total, sized = total + round(float(number) * size), True
        else:
            numbers.append(str(total + int(float(number))) if sized else number)
            total, sized = 0, False
    if sized:
        numbers.append(str(total))
    return numbers


def is_right(heard, name, words):
    value = VALUES[name]
    if KINDS[name] == "digits":
        return re.sub(r"\D", "", ascii_digits(heard)) == re.sub(r"\D", "", value)
    if KINDS[name] == "amount":
        numbers = [int(float(n)) for n in find_numbers(heard, words)]
        wanted = int(re.sub(r"\D", "", value))
        return wanted in numbers or sum(numbers) == wanted  # sometimes written in parts: 10,00,00,000 5,00,000 50
    plain = ascii_digits(heard)
    if re.search(r"\b15\s*[/.-]\s*0?3\s*[/.-]\s*2026\b", plain):
        return True
    return any(m in plain for m in words["march"]) and re.findall(r"\d+", plain) in (["15", "2026"], ["2026", "15"])


def all_items():
    items = []
    for code, language in load_languages().items():
        for model in ("flash", "v3"):
            voice = language["flash_voice"] if model == "flash" else V3_VOICE
            if voice:
                items += [{"id": f"{model}-{code}-{name}", "language": code, "model": model, "voice": voice, "kind": name,
                           "text": sentence.replace("{}", VALUES[name])}
                          for name, sentence in language["sentences"].items()]
    return items


def run(item):
    try:
        language = item["language"]
        audio = speak(item["text"], item["model"], preprocess=True, language=language, speaker=item["voice"])
        heard = transcribe(audio, item["model"], language=language)
    except ApiError as error:
        return {**item, "result": "error", "heard": str(error)}
    right = is_right(heard, item["kind"], load_languages()[language]["words"])
    return {**item, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(), "result": "pass" if right else "fail"}


def main():
    items = all_items()
    if "--try" in sys.argv:
        items = [item for n, item in enumerate(items) if n % 7 == 0]
    cost = sum(len(i["text"]) * TTS_PRICE_PER_1000_CHARS[i["model"]] / 1000 for i in items)
    cost += len(items) * SECONDS_PER_CLIP * STT_PRICE_PER_MINUTE / 60
    print(f"{len(items)} clips, up to {2 * len(items)} API calls, at most about ₹{cost:.2f} before GST")
    if "--go" not in sys.argv and "--try" not in sys.argv:
        return
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(run, items))
    for r in results:
        print(f"{r['result']:5} {r['id']}: {r['text']} | {r['heard']}")
    print({kind: sum(r["result"] == kind for r in results) for kind in ("pass", "fail", "error")})
    if "--go" in sys.argv:
        if any(r["result"] == "error" for r in results):
            sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / "languages.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
