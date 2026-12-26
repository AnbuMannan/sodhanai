"""Do Sarvam's own settings fix long numbers?

    python settings_test.py listen           Saaras in verbatim mode, on clips we already have
    python settings_test.py speak            Bulbul with a lower temperature, and also slower
    python settings_test.py safe             our helper, safe_numbers.py, on the same kind of numbers
    python settings_test.py safe-languages   the helper in the nine other languages

Add --try for five clips or --go for everything. Without them it only shows the cost.
"""
import json
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

from build_report import load_results
from language_test import VALUES, is_right, load_languages
from normaliser import judge
from runner import load_cases
from safe_numbers import speak_safely
from sarvam_api import (ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, ApiError, is_spoken, speak,
                        transcribe)

sys.stdout.reconfigure(encoding="utf-8")

WORKERS = 4
SECONDS_PER_CLIP = 8  # for the estimate only
HARD_NUMBERS = ("digits-08", "digits-09", "digits-11", "digits-19", "digits-23")
SAFE_NUMBERS = ("digits-08", "digits-09", "digits-11", "digits-13", "digits-23")
RUPEES_PER_SAFE_CLIP = 0.25  # with a few repeats, for the estimate only
VOICES = {"steady": {"temperature": 0.1}, "steady-slow": {"temperature": 0.1, "pace": 0.8}}
TAKES = (21, 22, 23, 24, 25)  # fresh recordings, apart from the ones other tests use


def listen_items():
    """The repeated digit clips and the human recordings, with what default mode wrote."""
    cases = {case["id"]: case for case in load_cases()}
    clips = [{"id": r["id"], "case_id": r["case_id"], "model": r["model"], "audio": r["audio"],
              "default": r["output"], "default_result": r["result"]} for r in load_results("repeat")]
    clips += [{"id": f"human-{r['id']}", "case_id": r["id"], "model": "human", "audio": r["audio"],
               "default": r["heard"], "default_result": r["result"]} for r in load_results("human")]
    return [{**c, "text": cases[c["case_id"]]["spoken_text"],
             "accepted_answers": cases[c["case_id"]]["accepted_answers"]} for c in clips]


def listen(item):
    heard = transcribe(ROOT / item["audio"], item["model"], mode="verbatim")
    return {**item, "heard": heard, "result": judge(heard, item["accepted_answers"])}


def speak_items():
    cases = {case["id"]: case for case in load_cases()}
    return [{"id": f"{model}-{case_id}-{voice}-take{take}", "case_id": case_id, "model": model, "voice": voice, "take": take,
             "text": cases[case_id]["spoken_text"], "accepted_answers": cases[case_id]["accepted_answers"]}
            for model in ("flash", "v3") for voice in VOICES for case_id in HARD_NUMBERS for take in TAKES]


def speak_and_listen(item):
    audio = speak(item["text"], item["model"], preprocess=True, take=item["take"], settings=VOICES[item["voice"]])
    heard = transcribe(audio, item["model"])
    return {**item, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(),
            "result": judge(heard, item["accepted_answers"])}


def safe_items():
    cases = {case["id"]: case for case in load_cases()}
    return [{"id": f"{model}-{case_id}-safe-run{run}", "case_id": case_id, "model": model, "run": run,
             "text": cases[case_id]["spoken_text"], "accepted_answers": cases[case_id]["accepted_answers"]}
            for case_id in SAFE_NUMBERS for model in ("flash", "v3") for run in (1, 2)]


def speak_in_groups(item):
    """"result" checks the groups one by one. "whole_result" checks the joined clip, as in the other tests."""
    audio, groups = speak_safely(item["text"], item["model"], first_take=21 + 10 * item["run"], workers=1)
    heard = transcribe(audio, item["model"])
    return {**item, "groups": groups, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(),
            "result": "pass" if all(g["ok"] for g in groups) else "fail",
            "whole_result": judge(heard, item["accepted_answers"])}


def safe_language_items():
    return [{"id": f"flash-{code}-{kind}-safe", "language": code, "model": "flash", "kind": kind,
             "text": entry["sentences"][kind].replace("{}", VALUES[kind])}
            for code, entry in load_languages().items() if code != "ta-IN" for kind in ("account", "reference")]


def speak_in_groups_in(item):
    audio, groups = speak_safely(item["text"], item["model"], first_take=31, language=item["language"], workers=1)
    heard = transcribe(audio, item["model"], language=item["language"])
    right = is_right(heard, item["kind"], load_languages()[item["language"]]["words"])
    return {**item, "groups": groups, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(),
            "result": "pass" if all(g["ok"] for g in groups) else "fail", "whole_result": "pass" if right else "fail"}


def cost_of(test, items):
    if test.startswith("safe"):
        return len(items) * RUPEES_PER_SAFE_CLIP
    if test == "listen":
        seconds = 0
        for item in items:
            with wave.open(str(ROOT / item["audio"])) as clip:
                seconds += clip.getnframes() / clip.getframerate()
        return seconds * STT_PRICE_PER_MINUTE / 60
    new = [i for i in items if not is_spoken(i["text"], i["model"], True, i["take"], VOICES[i["voice"]])]
    return sum(len(i["text"]) * TTS_PRICE_PER_1000_CHARS[i["model"]] / 1000 + SECONDS_PER_CLIP * STT_PRICE_PER_MINUTE / 60
               for i in new)


TESTS = {"listen": (listen_items, listen), "speak": (speak_items, speak_and_listen),
         "safe": (safe_items, speak_in_groups),
         "safe-languages": (safe_language_items, speak_in_groups_in)}


def main():
    test = sys.argv[1] if len(sys.argv) > 1 else ""
    if test not in TESTS:
        sys.exit(__doc__)
    load_items, run = TESTS[test]
    items = load_items()
    if test == "listen" and not all((ROOT / i["audio"]).exists() for i in items):
        sys.exit("This test reuses saved clips. Run product_tests.py repeat --go and voice_check.py first.")
    if "--try" in sys.argv:
        items = (items[:: len(items) // 5] + items[-1:])[-5:]
    print(f"{len(items)} clips, about ₹{cost_of(test, items):.2f} before GST at most. Saved answers are free.")
    if "--go" not in sys.argv and "--try" not in sys.argv:
        return

    def safely(item):
        try:
            return run(item)
        except ApiError as error:
            return {**item, "result": "error", "heard": str(error)}

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(safely, items))
    for r in results:
        print(f"{r['result'].upper()} {r['id']}: {r['text']} | {r['heard']}")
        if "default" in r:
            print(f"    default mode: {r['default']}")
        if "groups" in r:
            print("    " + ", ".join(f"{g['group']} {'ok' if g['ok'] else 'WRONG'} after {g['tries']}" for g in r["groups"]))
    if any(r["result"] == "error" for r in results):
        sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
    if "--go" in sys.argv:
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / f"settings-{test}.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
