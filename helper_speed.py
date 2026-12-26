"""How long does the number helper take? Times five hard numbers on v4 Flash with fresh calls.

    python helper_speed.py          shows the cost, and the times we published
    python helper_speed.py --go     makes fresh recordings, and adds one more run to results/helper-speed.jsonl

Each number is made three ways: spoken once, with the helper one group at a time, and with the helper on four groups at once.
Times include the network, so they depend on where you are and how busy the service is.
"""
import json
import sys
import time

from build_report import load_results
from helper_cost import average, summary as cost_summary
from runner import load_cases
from safe_numbers import speak_safely
from sarvam_api import ROOT, speak

sys.stdout.reconfigure(encoding="utf-8")

NUMBERS = ("digits-08", "digits-09", "digits-11", "digits-13", "digits-23")
WAYS = ("plain", "one", "together")
FILE = ROOT / "results" / "helper-speed.jsonl"


def saved():
    return load_results("helper-speed") if FILE.exists() else []


def measure(text, way, take):
    start = time.perf_counter()
    if way == "plain":
        speak(text, "flash", preprocess=True, take=take)
        groups = []
    else:
        _, groups = speak_safely(text, "flash", first_take=take, workers=1 if way == "one" else 4)
    return {"seconds": round(time.perf_counter() - start, 2), "groups": len(groups),
            "repeats": sum(g["tries"] - 1 for g in groups), "ok": all(g["ok"] for g in groups)}


def summary():
    return {way: {"seconds": average(rows, "seconds"), "slowest": max(r["seconds"] for r in rows), "repeats": sum(r["repeats"] for r in rows),
                  "count": len(rows)} for way in WAYS if (rows := [r for r in saved() if r["way"] == way])}


def main():
    cases = {case["id"]: case["spoken_text"] for case in load_cases()}
    cost = cost_summary()["flash"]
    print(f"{len(NUMBERS)} numbers, 3 ways, about ₹{len(NUMBERS) * (cost['plain_rupees'] + 2 * cost['rupees']):.2f} before GST for one new run")
    if "--go" in sys.argv:
        rows, run = saved(), len(saved()) // (len(NUMBERS) * len(WAYS)) + 1
        speak("வணக்கம்", "flash", preprocess=True, take=1000 * run)  # open the connection first, so it is not counted
        for place, name in enumerate(NUMBERS):
            for way in WAYS[place % 3:] + WAYS[:place % 3]:  # change the order, so no way is always first
                row = {"run": run, "id": name, "way": way, **measure(cases[name], way, 1000 * run + 10 * WAYS.index(way))}
                rows.append(row)
                print(row)
        FILE.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    for way, s in summary().items():
        print(f"{way}: {s['seconds']:.1f}s on average, slowest {s['slowest']:.1f}s, {s['repeats']} groups recorded again, {s['count']} clips")


if __name__ == "__main__":
    main()
