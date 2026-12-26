"""Do ordinary numbers come back right? Our other numbers were chosen to be hard, such as 7777777.

    python ordinary_test.py            shows the 20 numbers and the cost
    python ordinary_test.py --try      five numbers, spoken normally and with our helper
    python ordinary_test.py --go       all 20, spoken normally
    python ordinary_test.py --helper --go    all 20, both ways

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

MODEL = "flash"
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


def score(heard, item):
    return judge(heard, ["".join(c for c in item["number"] if c.isdigit())])


def run(item, helper):
    try:
        audio = speak(item["text"], MODEL, preprocess=True)
        heard = transcribe(audio, MODEL)
        row = {**item, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(), "result": score(heard, item)}
        if helper:
            audio, groups = speak_safely(item["text"], MODEL)
            heard = transcribe(audio, MODEL)
            row["helped"] = {"heard": heard, "audio": audio.relative_to(ROOT).as_posix(), "result": score(heard, item), "groups": groups}
    except ApiError as error:
        return {**item, "heard": str(error), "result": "error"}
    return row


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    items, trial, helper = make_items(), "--try" in sys.argv, "--helper" in sys.argv or "--try" in sys.argv
    if trial:
        items = items[:5]
    normal = sum(clip_cost(i["text"], MODEL) for i in items if not is_spoken(i["text"], MODEL, True))
    most = sum(helper_cost(i["text"], MODEL) for i in items) if helper else 0
    print(f"{len(items)} numbers. Spoken normally: about ₹{normal:.2f}. With the helper: at most ₹{most:.2f} more, if every group needs four tries")
    if not trial and "--go" not in sys.argv:
        return print("\n".join(i["text"] for i in items))
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda item: run(item, helper), items))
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
        (ROOT / "results" / "ordinary.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
