"""The blind listening test: plain Bulbul recordings and helper clips, mixed, with nothing to say which is which.

    python blind_test.py                       shows the result
    python blind_test.py answers.txt "listener 2"
                                               adds the answers someone copied from the app, then shows the result

Listeners are saved as "listener 1", "listener 2" and so on, never by name.
"""
import json
import re
import sys
from pathlib import Path

from build_report import load_results
from sarvam_api import ROOT

sys.stdout.reconfigure(encoding="utf-8")

NUMBERS = {"digits-08": "1111 2222 3333 4444", "digits-09": "1000 0000 0001", "digits-11": "0909 9090 0990 9009",
           "digits-13": "+91 10203 04050", "digits-23": "7777777"}
ANSWER = re.compile(r"blind (\d+): (right|wrong|unsure)(?:, (.*))?")


def read_answers(text, order, quick, listener):
    """Turns "blind 13: wrong, 11 times heard" lines into rows. The number is the clip's place among the 40, in the short test too."""
    rows = []
    for line in filter(None, map(str.strip, text.splitlines())):
        found = ANSWER.fullmatch(line)
        if not found or not 1 <= int(found[1]) <= len(order):
            raise ValueError(f"Not an answer: {line}")
        place = int(found[1])
        rows.append({"listener": listener, "place": place, "clip": order[place - 1], "heard": found[2], "note": found[3] or ""})
    if sorted(row["clip"] for row in rows) not in (sorted(order), sorted(quick)):
        raise ValueError(f"Needs one answer for each of the {len(order)} clips, or for each of the {len(quick)} in the short test")
    return rows


def count(rows, helper, number=None, model=None):
    """(right, all) for the helper clips or the plain ones."""
    chosen = [r for r in rows if r["clip"].startswith("safe|") == helper and (number or "") in r["clip"]
              and (model or "") in r["clip"]]
    return sum(r["heard"] == "right" for r in chosen), len(chosen)


def main():
    path = ROOT / "results" / "blind.jsonl"
    rows = load_results("blind") if path.exists() else []
    if len(sys.argv) == 3:
        from build_app import blind_order, quick_order
        listener = sys.argv[2]
        if not re.fullmatch(r"listener \d+", listener):
            sys.exit('Use "listener 2", not a name')
        new = read_answers(Path(sys.argv[1]).read_text(encoding="utf-8"), blind_order(), quick_order(), listener)
        rows = [r for r in rows if r["listener"] != listener] + new
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    elif len(sys.argv) > 1:
        sys.exit(__doc__)
    for listener in sorted({r["listener"] for r in rows}):
        theirs = [r for r in rows if r["listener"] == listener]
        print("{}: {} clips, plain {} of {}, helper {} of {}".format(listener, len(theirs), *count(theirs, False), *count(theirs, True)))
    print("All listeners together:")
    for number, name in NUMBERS.items():
        print("{}: plain {} of {}, helper {} of {}".format(name, *count(rows, False, number), *count(rows, True, number)))
    print("Total: plain {} of {}, helper {} of {}".format(*count(rows, False), *count(rows, True)))


if __name__ == "__main__":
    main()
