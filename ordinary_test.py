"""Do ordinary numbers come back right? Our other numbers were chosen to be hard, such as 7777777.

    python ordinary_test.py            shows the 20 numbers and the cost
    python ordinary_test.py --try      five numbers, spoken normally and with our helper
    python ordinary_test.py --go       all 20, spoken normally
    python ordinary_test.py --helper --go    all 20, both ways
    python ordinary_test.py --three --go     10 numbers with one digit exactly three times in a row
    python ordinary_test.py --v3 --go        all 20 on Bulbul v3, spoken normally (add --try for five, or --three)
    python ordinary_test.py --missed --go    our helper on the three-in-a-row numbers v4 Flash got wrong

The numbers are made up by a fixed random seed. The phone numbers start with 1 to 5 after +91, so nobody can own them.
"""
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor

from normaliser import judge
from own_test import clip_cost, helper_cost
from safe_numbers import speak_safely
from sarvam_api import ROOT, ApiError, is_spoken, speak, transcribe

WORKERS = 4


def make_items():
    dice = random.Random(2026)

    def digits(count, first="123456789"):
        return dice.choice(first) + "".join(dice.choice("0123456789") for _ in range(count - 1))

    items = []
    for number in range(1, 8):
        d = digits(12)
        items.append({"id": f"account-{number}", "kind": "account", "number": f"{d[:4]} {d[4:8]} {d[8:]}", "text": "உங்கள் கணக்கு எண் {}."})
        d = digits(10, "12345")
        items.append({"id": f"phone-{number}", "kind": "phone", "number": f"+91 {d[:5]} {d[5:]}", "text": "தொலைபேசி எண் {}."})
        if number < 7:
            items.append({"id": f"order-{number}", "kind": "order", "number": digits(8), "text": "உங்கள் ஆர்டர் எண் {}."})
    return [{**item, "text": item["text"].format(item["number"])} for item in items]


def make_threes():
    """One digit exactly three times in a row, as in 4555 2781 9036. No other digit is next to itself."""
    dice, items = random.Random(3), []
    for number, repeated in enumerate("0123456789"):
        kind, length = [("account", 12), ("phone", 10), ("order", 8)][number % 3]
        while True:
            start = dice.randrange(1, length - 3)
            d = [dice.choice("12345" if kind == "phone" else "123456789")] + [dice.choice("0123456789") for _ in range(length - 1)]
            d[start:start + 3] = repeated * 3
            d = "".join(d)
            pairs = [i for i in range(length - 1) if d[i] == d[i + 1]]
            if pairs == [start, start + 1] and (kind != "phone" or d[0] in "12345"):
                break
        shown = {"account": f"{d[:4]} {d[4:8]} {d[8:]}", "phone": f"+91 {d[:5]} {d[5:]}", "order": d}[kind]
        text = {"account": "உங்கள் கணக்கு எண் {}.", "phone": "தொலைபேசி எண் {}.", "order": "உங்கள் ஆர்டர் எண் {}."}[kind]
        items.append({"id": f"three-{repeated}", "kind": kind, "number": shown, "text": text.format(shown)})
    return items


def score(heard, item):
    return judge(heard, ["".join(c for c in item["number"] if c.isdigit())])


def run(item, helper, model):
    try:
        audio = speak(item["text"], model, preprocess=True)
        heard = transcribe(audio, model)
        row = {**item, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(), "result": score(heard, item)}
        if helper:
            audio, groups = speak_safely(item["text"], model, workers=1)
            heard = transcribe(audio, model)
            row["helped"] = {"heard": heard, "audio": audio.relative_to(ROOT).as_posix(), "result": score(heard, item), "groups": groups}
    except ApiError as error:
        return {**item, "heard": str(error), "result": "error"}
    return row


def run_missed():
    """Does the helper fix the numbers that went wrong when spoken normally?"""
    path = ROOT / "results" / "ordinary-three.jsonl"
    missed = [r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines()) if r["result"] == "fail"]
    print(f"{len(missed)} numbers with the helper: at most ₹{sum(helper_cost(r['text'], 'flash') for r in missed):.2f}. Saved clips are free")
    if "--go" not in sys.argv:
        return
    rows = []
    for item in missed:
        audio, groups = speak_safely(item["text"], "flash")
        heard = transcribe(audio, "flash")
        rows.append({**{k: item[k] for k in ("id", "kind", "number", "text")}, "heard": heard,
                     "audio": audio.relative_to(ROOT).as_posix(), "result": score(heard, item), "groups": groups})
        print(f"{rows[-1]['result'].upper()} {item['id']}: {item['text']} | {heard}")
    path.with_name("ordinary-three-helper.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--missed" in sys.argv:
        return run_missed()
    three = "--three" in sys.argv
    items, trial, helper = make_threes() if three else make_items(), "--try" in sys.argv, "--helper" in sys.argv or ("--try" in sys.argv and "--v3" not in sys.argv)
    model = "v3" if "--v3" in sys.argv else "flash"
    if model == "v3" and helper:
        sys.exit("--v3 runs the numbers spoken normally only")
    if trial:
        items = items[:5]
    normal = sum(clip_cost(i["text"], model) for i in items if not is_spoken(i["text"], model, True))
    most = sum(helper_cost(i["text"], model) for i in items) if helper else 0
    print(f"{len(items)} numbers. Spoken normally: about ₹{normal:.2f}. With the helper: at most ₹{most:.2f} more, if every group needs four tries")
    if not trial and "--go" not in sys.argv:
        return print("\n".join(i["text"] for i in items))
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda item: run(item, helper, model), items))
    for r in results:
        print(f"{r['result'].upper()} {r['id']}: {r['text']} | {r['heard']}")
        if "helped" in r:
            h = r["helped"]
            print(f"    helper {h['result']}: {h['heard']} | " + ", ".join(f"{g['group']} {'ok' if g['ok'] else 'WRONG'} after {g['tries']}" for g in h["groups"]))
    print({name: sum(r["result"] == name for r in results) for name in ("pass", "fail", "error")})
    if any(r["result"] == "error" for r in results):
        sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
    if not trial:
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / ("ordinary" + ("-three" if three else "") + ("-v3" if model == "v3" else "") + ".jsonl")).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
