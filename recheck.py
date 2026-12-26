"""Are our bug reports fixed yet? Sends the same requests again and compares with what came back on Dec 25, 2026.

    python recheck.py             shows the plan and cost
    python recheck.py --go        runs it, and writes recheck/<date>/report.md
    python recheck.py --go --bulbul MODEL --voice SPEAKER
                                  tries only the Bulbul reports, on another Bulbul model your key can use

Answers are saved in one folder per day, so a second run on the same day is free. That folder is not in git.
A sentence only counts as right when Bulbul says it and Saaras writes it down correctly.
"""
import argparse
import json
import re
import sys
from datetime import date

import issues
import sarvam_api
from build_report import load_results
from normaliser import judge
from runner import load_cases
from sarvam_api import ROOT, STT_PRICE_PER_MINUTE, TTS_MODELS, TTS_PRICE_PER_1000_CHARS, ApiError
from text_tasks import judge_reply, make_prompt
from token_factory import CHAT_MODEL, chat
from workaround_test import FACTS

sys.stdout.reconfigure(encoding="utf-8")

AUDIO = ROOT / "recheck_audio"
SECONDS_PER_CLIP = 8  # for the estimate only
SMALL_CALLS = 0.45    # rupees for the three uploads, one translation and one question, rounded up


def in_tamil(heard):
    return "ரூபாய்" in heard and "ருபீ" not in heard and "ரூபீ" not in heard


def in_rupees(english):
    return "$" not in english and "dollar" not in english.lower() and bool(re.search("₹|rupee|rs|inr", english.lower()))


def build_checks():
    """One row per report and model: how to ask again, how to score the answer, and the answers we saved before."""
    cases = {case["id"]: case for case in load_cases()}
    repeat, ways = load_results("repeat"), load_results("workaround")
    human = {r["id"]: r for r in load_results("human")}
    tidied = next(r for r in load_results("dictate") if r["id"] == "v3-digits-08")
    price = issues.find("sarvam-translate", id="money-09")
    clock = issues.find("text_tasks", id="time-03")

    def matches(case_id, also=()):
        return lambda heard: judge(heard, [*cases[case_id]["accepted_answers"], *also]) == "pass"

    def spoken(issue, case_id, model, before, right=None):
        text = cases[case_id]["spoken_text"]

        def ask(take):
            audio = sarvam_api.speak(text, model, preprocess=True, take=take)
            return sarvam_api.transcribe(audio, model)
        return {"issue": issue, "on": f"Bulbul {'v4 Flash' if model == 'flash' else 'v3'}", "model": model, "text": text,
                "ask": ask, "right": right or matches(case_id), "before": before, "tries": len(before)}

    def once(issue, on, ask, right, before):
        return {"issue": issue, "on": on, "model": None, "ask": lambda take: ask(), "right": right, "before": [before], "tries": 1}

    def sign(fact, model):
        return [r["heard"] for r in ways if r["fact"] == fact and r["way"] == "digits" and r["model"] == model]

    def upload(case_id):
        return lambda: sarvam_api.transcribe(AUDIO / f"human-{case_id}.wav", "human")

    checks = [spoken("repeated-digits", "digits-23", "flash",
                     [r["output"] for r in repeat if r["case_id"] == "digits-23" and r["model"] == "flash"])]
    checks += [once(issue, "Saaras v4", upload(case_id), matches(case_id), human[case_id]["heard"])
               for issue, case_id in (("missing-zeros", "digits-09"), ("large-amount", "money-14"))]
    for model in ("flash", "v3"):
        checks += [spoken("fraction-sign", "money-24", model, sign("¾", model)),
                   spoken("am-pm", "datetime-19", model, sign("10:50 AM, 1:20 PM", model),
                          matches("datetime-19", also=FACTS["10:50 AM, 1:20 PM"][0])),
                   spoken("rupee-sign", "money-02", model, [issues.find(model, id="money-02")["heard"]], in_tamil)]
    checks += [
        once("tidy-up", "Dictate", lambda: sarvam_api.dictate(AUDIO / "v3-digits-08.wav")["text"],
             matches("digits-08"), tidied["output"]),
        once("lakh-to-dollars", "Sarvam Translate", lambda: sarvam_api.translate(price["input"], "sarvam-translate:v1"),
             in_rupees, price["output"]),
        once("quarter-hour", "Sarvam 105B conversational", lambda: chat(make_prompt(clock), CHAT_MODEL) or "",
             lambda reply: judge_reply(reply, clock["answer"]) != "fail", clock["reply"])]
    order = [issue["id"] for issue in issues.build()]
    return sorted(checks, key=lambda check: order.index(check["issue"]))


def cost_of(checks):
    listening = SECONDS_PER_CLIP * STT_PRICE_PER_MINUTE / 60
    return SMALL_CALLS + sum(c["tries"] * (len(c["text"]) * TTS_PRICE_PER_1000_CHARS[c["model"]] / 1000 + listening)
                             for c in checks if c["model"])


def verdict(right, tries):
    if right == tries:
        return "Looks fixed"
    return "Sometimes right" if right else "Still there"


def run(check):
    """Asks again. Returns the row for the report."""
    row = {"issue": check["issue"], "on": check["on"], "before": f"{sum(map(check['right'], check['before']))} of {len(check['before'])}"}
    try:
        answers = [check["ask"](take).strip() for take in range(1, check["tries"] + 1)]
    except ApiError as error:
        return {**row, "now": "", "verdict": "No answer", "answer": str(error), "answers": []}
    right = [check["right"](answer) for answer in answers]
    # Show a wrong answer if there is one, because that is what needs a look
    shown = answers[right.index(False)] if False in right else answers[0]
    return {**row, "now": f"{sum(right)} of {len(right)}", "verdict": verdict(sum(right), len(right)), "answer": shown, "answers": answers}


def report(rows, day):
    titles = {issue["id"]: f"{number}. {issue['title']}" for number, issue in enumerate(issues.build(), 1)}
    lines = [f"# Bug reports, checked again on {day}", "",
             "The same requests as in ISSUES.md. A few tries cannot prove a fix, so please listen before closing a report.", "",
             "| Report | On | Right before | Right now | Result | What came back |", "|---|---|---|---|---|---|"]
    for r in rows:
        answer = " ".join(r["answer"].split()).replace("|", "/")
        lines.append(f"| {titles[r['issue']]} | {r['on']} | {r['before']} | {r['now']} | {r['verdict']} | {answer} |")
    return "\n".join(lines) + "\n"


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--go", action="store_true", help="run it (uses credits)")
    options.add_argument("--bulbul", metavar="MODEL", help="another Bulbul model to try")
    options.add_argument("--voice", metavar="SPEAKER", help="a voice of that model")
    options = options.parse_args()
    checks, folder, note = build_checks(), date.today().isoformat(), ""
    if options.voice and not options.bulbul:
        sys.exit("--voice needs --bulbul")
    if options.bulbul:
        checks = [{**c, "on": options.bulbul} for c in checks if c["model"] == "flash"]
        TTS_MODELS["flash"] = {"model": options.bulbul, "speaker": options.voice or TTS_MODELS["flash"]["speaker"]}
        folder += "-" + re.sub(r"[^\w.-]", "-", f"{options.bulbul}-{TTS_MODELS['flash']['speaker']}")
        note = " This uses the v4 Flash price, so yours may differ."
    calls = sum(c["tries"] * (2 if c["model"] else 1) for c in checks)
    print(f"{len({c['issue'] for c in checks})} bug reports, {calls} calls, about ₹{cost_of(checks):.2f} before GST.{note}")
    if not options.go:
        print("Nothing sent yet. Add --go to run it.")
        return
    sarvam_api.FILES = ROOT / "recheck" / folder  # an empty folder, so every answer is new
    sarvam_api.FILES.mkdir(parents=True, exist_ok=True)
    rows = []
    for check in checks:
        rows.append(run(check))
        print(f"{rows[-1]['verdict']:<16} {check['issue']} on {check['on']}: {rows[-1]['before']} before, "
              f"{rows[-1]['now'] or 'no answer'} now | {rows[-1]['answer']}")
    lines = [json.dumps({"date": date.today().isoformat(), **row}, ensure_ascii=False) + "\n" for row in rows]
    (sarvam_api.FILES / "answers.jsonl").write_text("".join(lines), encoding="utf-8", newline="\n")
    path = sarvam_api.FILES / "report.md"
    path.write_text(report(rows, date.today().isoformat()), encoding="utf-8", newline="\n")
    print(f"\nSaved in {path.relative_to(ROOT).as_posix()}")
    if any(r["verdict"] == "No answer" for r in rows):
        sys.exit("Some calls failed. Run it again: finished calls are free.")


if __name__ == "__main__":
    main()
