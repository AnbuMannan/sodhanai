"""Extra tests that reuse Sodhanai's sentences and audio on other Sarvam products.

    python product_tests.py mayura            try 5 items
    python product_tests.py mayura --go       run everything

Tests: mayura, sarvam-translate, transliterate, language-id, dictate, document-ai, repeat
"""
import difflib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from normaliser import _contains, judge, normalise
from runner import load_cases
from sarvam_api import (ROOT, ApiError, dictate, identify_language, parse_page, speak,
                        transcribe, translate, transliterate)

sys.stdout.reconfigure(encoding="utf-8")

WORKERS = 4
TRIAL = 5
FACT_CATEGORIES = ("money", "datetime", "digits", "places")
PAGES = ("digits", "money", "datetime", "places", "kural")
REPEATS = range(2, 7)  # take 1 is the first run, so these are five fresh recordings


def load_results(name):
    lines = (ROOT / "results" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line]


# ---------- Translation: does every fact survive Tamil -> English? ----------

def english(text):
    """Make 5th = 5 and 6.45 p.m. = 6:45 pm before the usual normalising."""
    text = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text.lower())
    text = re.sub(r"(\d)[.](\d\d) ?(?=[ap][.]?m)", r"\1:\2 ", text)
    return normalise(re.sub(r"\b([ap])[.] ?m[.]?", r"\1m", text).replace(" of ", " "))


def lost_facts(translation, facts):
    heard = english(translation)
    return [fact[0] for fact in facts if not any(_contains(heard, english(form)) for form in fact)]


def translation_items():
    facts = json.loads((ROOT / "translation_facts.json").read_text(encoding="utf-8"))
    return [{**case, "facts": facts[case["id"]]} for case in load_cases() if case["category"] in FACT_CATEGORIES]


def test_translation(item, model):
    output = translate(item["spoken_text"], model)
    lost = lost_facts(output, item["facts"])
    return {"input": item["spoken_text"], "output": output, "lost": lost, "result": "fail" if lost else "pass"}


# ---------- Transliteration: does Tamil script fix romanised Tanglish? ----------

def test_transliterate(item):
    tamil = transliterate(item["spoken_text"])
    audio = speak(tamil, "flash")
    heard = transcribe(audio, "flash")
    return {"input": item["spoken_text"], "output": tamil, "heard": heard,
            "audio": audio.relative_to(ROOT).as_posix(), "result": judge(heard, item["accepted_answers"])}


# ---------- Language ID: is Tanglish recognised as Tamil? ----------

def test_language_id(item):
    language, script = identify_language(item["spoken_text"])
    return {"input": item["spoken_text"], "output": f"{language} {script}",
            "result": "pass" if language == "ta-IN" else "fail"}


# ---------- Dictate: the same audio Saaras heard ----------

def dictate_items():
    clips = load_results("human")
    clips += [row for model in ("flash", "v3") for row in load_results(model) if row["category"] == "digits"]
    return [{**clip, "id": f"{clip['model']}-{clip['id']}"} for clip in clips]


def test_dictate(item):
    reply = dictate(ROOT / item["audio"])
    return {"input": item["spoken_text"], "output": reply["text"], "transcript": reply["transcript"],
            "degraded": reply.get("degraded"), "saaras": item["heard"], "saaras_result": item["result"],
            "transcript_result": judge(reply["transcript"], item["accepted_answers"]),
            "result": judge(reply["text"], item["accepted_answers"])}


# ---------- Document AI: printed Tamil pages, clean and blurred ----------

def page_text(node):
    """Collect the text of every block, whatever the nesting."""
    if isinstance(node, dict):
        own = [node["text"]] if isinstance(node.get("text"), str) else []
        return own + [t for value in node.values() if isinstance(value, (dict, list)) for t in page_text(value)]
    if isinstance(node, list):
        return [t for value in node for t in page_text(value)]
    return []


def test_page(item):
    lines = [line.strip() for text in page_text(parse_page(ROOT / "doc_pages" / f"{item['id']}.png"))
             for line in text.splitlines() if line.strip()]
    lines += [f"{first} {second}" for first, second in zip(lines, lines[1:])]  # long sentences wrap
    rows = []
    for case in load_cases():
        if case["category"] == item["category"]:
            def closeness(line):
                return difflib.SequenceMatcher(None, case["spoken_text"], line, autojunk=False).ratio()
            read = max(lines, key=closeness, default="")
            rows.append({"id": case["id"], "input": case["spoken_text"], "output": read,
                         "result": "pass" if normalise(read) == normalise(case["spoken_text"]) else "fail"})
    return {"lines": rows, "result": f"{sum(r['result'] == 'pass' for r in rows)} of {len(rows)} lines"}


# ---------- Repeat the digit sentences that failed ----------

def repeat_items():
    failed = {row["id"] for model in ("flash", "v3") for row in load_results(model)
              if row["category"] == "digits" and row["result"] == "fail"}
    return [{**case, "id": f"{model}-{case['id']}-take{take}", "case_id": case["id"], "model": model, "take": take}
            for model in ("flash", "v3") for case in load_cases() if case["id"] in failed for take in REPEATS]


def test_repeat(item):
    audio = speak(item["spoken_text"], item["model"], preprocess=True, take=item["take"])
    heard = transcribe(audio, item["model"])
    return {"case_id": item["case_id"], "model": item["model"], "input": item["spoken_text"], "output": heard,
            "audio": audio.relative_to(ROOT).as_posix(), "result": judge(heard, item["accepted_answers"])}


def tanglish(only_roman=False):
    return [c for c in load_cases() if c["category"] == "tanglish" and (not only_roman or c["id"].endswith("roman"))]


TESTS = {
    "mayura": (translation_items, lambda item: test_translation(item, "mayura:v1")),
    "sarvam-translate": (translation_items, lambda item: test_translation(item, "sarvam-translate:v1")),
    "transliterate": (lambda: tanglish(only_roman=True), test_transliterate),
    "language-id": (tanglish, test_language_id),
    "dictate": (dictate_items, test_dictate),
    "document-ai": (lambda: [{"id": f"{c}-{look}", "category": c} for look in ("clean", "blurred") for c in PAGES], test_page),
    "repeat": (repeat_items, test_repeat),
}


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name not in TESTS:
        sys.exit(__doc__)
    load_items, test = TESTS[name]
    items = load_items()
    if "--go" not in sys.argv:  # a trial takes items spread across the whole list
        items = items[::max(1, len(items) // TRIAL)][:TRIAL] if name != "document-ai" else items[:TRIAL]

    def try_item(item):
        try:
            return {"id": item["id"], "category": item["category"], **test(item)}
        except ApiError as error:
            return {"id": item["id"], "result": "error", "error": str(error)}

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(try_item, items))
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    print({kind: sum(r["result"] == kind for r in results) for kind in sorted({r["result"] for r in results})})
    if "--go" in sys.argv:
        if any(r["result"] == "error" for r in results):
            sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / f"{name}.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
