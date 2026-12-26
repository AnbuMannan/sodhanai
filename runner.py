"""Run test cases: Bulbul speaks, Saaras transcribes, the normaliser compares.

    python runner.py --model flash --limit 5
    python runner.py --model v3 --go          (--go is needed for more than 10 new clips)
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from normaliser import judge, normalise
from sarvam_api import (ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, ApiError,
                        is_spoken, speak, transcribe)

sys.stdout.reconfigure(encoding="utf-8")

# Bulbul needs preprocessing switched on to read printed numbers properly.
PREPROCESS = {"money", "datetime", "digits"}
SMALL_RUN = 10
WORKERS = 6  # stays well under the 150 requests/minute limit
SECONDS_PER_CLIP = 6  # rough guess, used only for the estimate


def load_cases():
    lines = (ROOT / "cases.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def show_plan(cases, label):
    """Print cost and cache status. Returns how many clips are not saved yet."""
    new = [c for c in cases if not is_spoken(c["spoken_text"], label, c["category"] in PREPROCESS)]
    price = TTS_PRICE_PER_1000_CHARS.get(label)
    listening = len(new) * SECONDS_PER_CLIP / 60 * STT_PRICE_PER_MINUTE
    speaking = sum(len(c["spoken_text"]) for c in new) * (price or 0) / 1000
    cost = f"about ₹{speaking + listening:.2f} before GST" if price else "unknown price"
    print(f"{len(cases)} cases on '{label}': {len(cases) - len(new)} already saved, "
          f"{len(new)} new = up to {2 * len(new)} API calls, {cost}\n")
    return len(new)


def run_case(case, label):
    audio = speak(case["spoken_text"], label, case["category"] in PREPROCESS)
    heard = transcribe(audio, label)
    return {
        "id": case["id"], "category": case["category"], "model": label,
        "result": judge(heard, case["accepted_answers"]),
        "spoken_text": case["spoken_text"], "accepted_answers": case["accepted_answers"],
        "heard": heard, "heard_normalised": normalise(heard),
        "audio": audio.relative_to(ROOT).as_posix(),
    }


def try_case(case, label):
    try:
        return run_case(case, label)
    except ApiError as error:
        return {"id": case["id"], "error": str(error)}


def show_summary(results):
    print(f"{'':10} pass  alike  fail")
    for category in [*dict.fromkeys(r["category"] for r in results), "total"]:
        group = [r["result"] for r in results if category in (r["category"], "total")]
        print(f"{category:10} {group.count('pass'):4} {group.count('alike'):6} {group.count('fail'):5}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["flash", "v3", "beta"], default="flash")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids", nargs="*", help="run only these case ids")
    parser.add_argument("--plan", action="store_true", help="show cost and cache status only")
    parser.add_argument("--go", action="store_true", help="allow a large run")
    args = parser.parse_args()

    cases = load_cases()
    if args.ids:
        cases = [c for c in cases if c["id"] in args.ids]
    cases = cases[: args.limit]

    new = show_plan(cases, args.model)
    if args.plan:
        return
    if new > SMALL_RUN and not args.go:
        sys.exit("Large run. Check the cost above, then add --go.")

    if new and not os.environ.get("SARVAM_API_KEY"):
        sys.exit("No API key found. Copy .env.example to .env and paste your key after SARVAM_API_KEY=")

    with ThreadPoolExecutor(WORKERS) as pool:
        finished = list(pool.map(lambda case: try_case(case, args.model), cases))

    results = []
    for result in finished:
        if "error" in result:
            print(f"ERROR {result['id']}: {result['error']}\n")
            continue
        results.append(result)
        print(f"{result['result'].upper()} {result['id']}\n"
              f"  spoken: {result['spoken_text']}\n  heard:  {result['heard']}\n")

    show_summary(results)
    if len(results) < len(cases):
        print(f"{len(cases) - len(results)} errors")
    if len(results) < len(load_cases()):
        print("Partial run, so the saved results were left as they are.")
        return
    folder = ROOT / ("private" if args.model == "beta" else "results")
    folder.mkdir(exist_ok=True)
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
    (folder / f"{args.model}.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
