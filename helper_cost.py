"""What does the number helper cost? Replays our saved clips and counts every Bulbul and Saaras call. Free.

    python helper_cost.py --save    counts from the saved answers in cache/, and writes results/helper-cost.jsonl
    python helper_cost.py           shows the summary of the published counts

Prices are Sarvam's pay-as-you-go list prices before GST (docs, Dec 2026). Repeated groups are counted too.
"""
import json
import os
import sys
import threading

import safe_numbers
from build_report import load_results
from sarvam_api import ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, _seconds, speak, transcribe

sys.stdout.reconfigure(encoding="utf-8")


def rupees(model, characters, seconds):
    return characters * TTS_PRICE_PER_1000_CHARS[model] / 1000 + seconds * STT_PRICE_PER_MINUTE / 60


def replay(text, model, first_take):
    """Runs the helper on saved answers and counts what it asked for."""
    used = {"calls": 0, "characters": 0, "checked_seconds": 0.0}
    lock = threading.Lock()  # the helper makes its groups at the same time

    def counted_speak(piece, *args, **kwargs):
        with lock:
            used["calls"] += 1
            used["characters"] += len(piece)
        return speak(piece, *args, **kwargs)

    def counted_transcribe(audio, *args, **kwargs):
        with lock:
            used["calls"] += 1
            used["checked_seconds"] += _seconds(audio)
        return transcribe(audio, *args, **kwargs)

    safe_numbers.speak, safe_numbers.transcribe = counted_speak, counted_transcribe
    try:
        audio, groups = safe_numbers.speak_safely(text, model, first_take=first_take)
    finally:
        safe_numbers.speak, safe_numbers.transcribe = speak, transcribe
    return used, _seconds(audio), sum(g["tries"] for g in groups) - len(groups)


def measure():
    plain_audio = {(r["model"], r["case_id"]): r["audio"] for r in load_results("repeat") if r["id"].endswith("take2")}
    clips = [("hard", r["id"], r["text"], r["model"], 21 + 10 * r["run"], plain_audio[r["model"], r["case_id"]])
             for r in load_results("settings-safe")]
    clips += [("ordinary", r["id"], r["text"], "flash", 31, r["audio"]) for r in load_results("ordinary")]
    rows = []
    for kind, name, text, model, first_take, audio in clips:
        used, seconds, repeats = replay(text, model, first_take)
        plain_seconds = _seconds(ROOT / audio)
        rows.append({"kind": kind, "id": name, "model": model, "calls": used["calls"], "repeats": repeats,
                     "rupees": round(rupees(model, used["characters"], used["checked_seconds"]), 4),
                     "seconds": round(seconds, 1),
                     "plain_rupees": round(rupees(model, len(text), 0), 4),
                     "plain_checked_rupees": round(rupees(model, len(text), plain_seconds), 4),
                     "plain_seconds": round(plain_seconds, 1)})
    return rows


def average(rows, field):
    return sum(r[field] for r in rows) / len(rows)


def summary():
    """Averages for the hard numbers on each model, for the pages."""
    rows = [r for r in load_results("helper-cost") if r["kind"] == "hard"]
    return {model: {field: average([r for r in rows if r["model"] == model], field)
                    for field in ("calls", "rupees", "seconds", "plain_rupees", "plain_checked_rupees", "plain_seconds")}
            for model in ("flash", "v3")}


def main():
    if "--save" in sys.argv:
        os.environ["SODHANAI_OFFLINE"] = "1"  # never make a new call
        text = "".join(json.dumps(r) + "\n" for r in measure())
        (ROOT / "results" / "helper-cost.jsonl").write_text(text, encoding="utf-8", newline="\n")
    rows = load_results("helper-cost")
    for kind, model in (("hard", "flash"), ("hard", "v3"), ("ordinary", "flash")):
        some = [r for r in rows if (r["kind"], r["model"]) == (kind, model)]
        print(f"{kind} on {model}, {len(some)} clips: helper {average(some, 'calls'):.1f} calls, ₹{average(some, 'rupees'):.3f}, "
              f"{average(some, 'seconds'):.1f}s long ({sum(r['repeats'] for r in some)} groups recorded again) | plain 1 call, "
              f"₹{average(some, 'plain_rupees'):.3f}, or ₹{average(some, 'plain_checked_rupees'):.3f} with one check, {average(some, 'plain_seconds'):.1f}s | "
              f"dearest ₹{max(r['rupees'] for r in some):.3f}")


if __name__ == "__main__":
    main()
