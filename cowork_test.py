"""Can Sarvam Cowork read our Tamil results file and get the numbers right?

Cowork is an app, so a person ran this by hand: attach cowork/sodhanai_v4_flash.csv to a new task, paste cowork/questions.txt,
and put the answers in results/cowork.jsonl. This script works out the right answers from the file and scores them. Free.

    python cowork_test.py
"""
import csv
import json
import sys
from collections import Counter

from sarvam_api import ROOT


def right_answers():
    with open(ROOT / "cowork" / "sodhanai_v4_flash.csv", encoding="utf-8-sig", newline="") as file:
        failed = [row for row in csv.DictReader(file) if row["result"] == "fail"]
    by_category = Counter(row["category"] for row in failed)
    speech = [row for row in failed if row["checked_by_ear"] == "speech"]
    return [str(len(failed)), str(by_category["tanglish"]), by_category.most_common(1)[0][0], str(len(speech)),
            str(sum(row["category"] == "digits" for row in speech))]


def score():
    """Returns [(question, right answer, Cowork's answer, passed)]."""
    lines = (ROOT / "results" / "cowork.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line]
    return [(row["question"], right, row["answer"], row["answer"] == right) for row, right in zip(rows, right_answers(), strict=True)]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    results = score()
    for question, right, answer, passed in results:
        print(f"{'PASS' if passed else 'FAIL'} {question} Expected {right}, Cowork said {answer}")
    print(f"{sum(r[3] for r in results)} of {len(results)} right")
