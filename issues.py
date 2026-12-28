"""Turn our saved results into bug reports that a Sarvam engineer can reproduce. Free: no API calls.

    python issues.py        writes ISSUES.md

Every count below is read from results/, so the reports always match the published data.
"""
import json
import sys
from datetime import date

import blind_test
from build_report import load_results
from sarvam_api import ROOT, TTS_MODELS
from text_tasks import make_prompt
from token_factory import CHAT_MODEL, chat_request

sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.sarvam.ai"
KEY = '-H "api-subscription-key: $SARVAM_API_KEY"'
SITE = "https://anbumannan.github.io/sodhanai/app/"


def right(rows):
    return f"{sum(r['result'] == 'pass' for r in rows)} of {len(rows)}"


def post(path, body):
    return (f"curl {API}{path} \\\n  {KEY} \\\n  -H \"Content-Type: application/json\" \\\n"
            f"  -d '{json.dumps(body, ensure_ascii=False)}'")


def speech(text, model="flash"):
    return post("/text-to-speech", {"text": text, "language_code": "ta-IN", "enable_preprocessing": True, **TTS_MODELS[model]})


def upload(path, clip, **fields):
    """The clip link is an MP3 copy. Our test sent the original WAV."""
    form = "".join(f" \\\n  -F {name}={value}" for name, value in fields.items())
    return f"curl -o clip.mp3 {SITE}{clip}\ncurl {API}{path} \\\n  {KEY} \\\n  -F \"file=@clip.mp3\"{form}"


def find(name, **wanted):
    return next(r for r in load_results(name) if all(r[k] == v for k, v in wanted.items()))


def checked_again(issue):
    """What recheck.py found when it sent the same request again."""
    rows = [r for r in load_results("recheck") if r["issue"] == issue]
    return f"{date.fromisoformat(rows[0]['date']):%b %d}: " + "; ".join(f"{r['now']} right on {r['on']}" for r in rows) + "."


def build():
    return [{**issue, "again": checked_again(issue["id"])} for issue in reports()]


def reports():
    repeat = load_results("repeat")
    languages = load_results("languages")
    ways = load_results("workaround")
    human = {r["id"]: r for r in load_results("human")}
    verbatim = {r["case_id"]: r for r in load_results("settings-listen") if r["model"] == "human"}
    plain_zeros = blind_test.count(load_results("blind"), False, "digits-09")
    sevens, fraction, times = find("flash", id="digits-23"), find("flash", id="money-24"), find("flash", id="datetime-19")
    zeros, amount = human["digits-09"], human["money-14"]
    tidied = [r for r in load_results("dictate") if r["transcript_result"] == "pass" and r["result"] == "fail"]
    price = find("sarvam-translate", id="money-09")
    clock = find("text_tasks", id="time-03")

    signs_of_money = [r for model in ("flash", "v3") for r in load_results(model) if "₹" in r["spoken_text"]]
    in_english = sum("ருபீ" in r["heard"] or "ரூபீ" in r["heard"] for r in signs_of_money)
    written_out = [r for model in ("flash", "v3") for r in load_results(model) if "ரூபாய்" in r["spoken_text"]]
    kept = sum("ரூபாய்" in r["heard"] for r in written_out)
    rupees = find("flash", id="money-02")
    both_ways = load_results("rupee")  # one sentence with the sign and with the word, transcribed word for word
    assert all(("ருபீ" in r["heard_verbatim"], "ரூபாய்" in r["heard_verbatim"]) == (r["way"] == "sign", r["way"] == "word") for r in both_ways)

    def takes(case, model="flash"):
        return right([r for r in repeat if r["case_id"] == case and r["model"] == model])

    def signs(fact):
        return right([r for r in ways if r["fact"] == fact and r["way"] == "digits"])

    def in_words(fact):
        return right([r for r in ways if r["fact"] == fact and r["way"] == "words"])

    def across(kind):
        return right([r for r in languages if r["kind"] == kind])

    return [
        {"id": "repeated-digits", "title": "Extra digits when one digit repeats", "product": "Bulbul v4 Flash",
         "given": sevens["spoken_text"], "got": sevens["heard"],
         "seen": f"A listener heard 10 to 11 sevens. In five more recordings, {takes('digits-23')} came back right. "
                 f"For 1111 2222 3333 4444 it was {takes('digits-08')}. "
                 f"In a blind test, a listener heard an extra 1 in both v4 Flash recordings of it. Three in a row can be enough: a listener heard four 2s in 32226468. Ordinary numbers did not do this: {right(load_results('ordinary'))} came back right.",
         "checked": "First clip and the blind test by ear. The five more recordings by transcript.",
         "impact": "A customer hears a wrong account or phone number, with no warning.",
         "until": "Speak up to four digits at a time and check each group (safe_numbers.py).",
         "request": speech(sevens["spoken_text"]), "clips": ["flash|digits-23", "flash|digits-08"]},
        {"id": "missing-zeros", "title": "Zeros lost in a long run", "product": "Saaras v4",
         "given": zeros["spoken_text"], "got": zeros["heard"],
         "seen": f"Two zeros missing from a clip read by a person. Verbatim mode lost two as well. "
                 f"In four clips joined from short groups, a listener heard all ten zeros, and Saaras wrote between 8 and 24. "
                 f"In a blind test, a listener heard all ten in {' of '.join(map(str, plain_zeros))} plain Bulbul recordings, and Saaras wrote eight every time. "
                 f"Across ten languages and both Bulbul models, {across('reference')} clips came back right.",
         "checked": "The person's clip by counting its pauses. The joined clips and the blind test by ear. The language clips by transcript, so some of those may be Bulbul.",
         "impact": "Reference and account numbers are stored wrongly.",
         "until": "Check numbers in short groups. Saaras usually hears four zeros correctly.",
         "request": upload("/speech-to-text", "audio/human-digits-09.mp3", model="saaras:v4", mode="transcribe", language_code="ta-IN"),
         "clips": ["human|digits-09", "safe|flash-digits-09-safe-run1", "safe|flash-digits-09-safe-run2"]},
        {"id": "large-amount", "title": "A large amount is written ₹49,950 too high", "product": "Saaras v4",
         "given": amount["spoken_text"], "got": amount["heard"],
         "seen": f"The same wrong amount came back for a person and for both Bulbul models. Verbatim mode wrote the person's clip "
                 f"correctly: {verbatim['money-14']['heard']}. That suggests the step that turns words into digits.",
         "checked": "The two Bulbul clips by ear. The third is our listener reading the amount aloud.",
         "impact": "A wrong amount looks perfectly normal in the transcript.",
         "until": "Use verbatim mode for large amounts, then convert the words yourself.",
         "request": upload("/speech-to-text", "audio/human-money-14.mp3", model="saaras:v4", mode="transcribe", language_code="ta-IN"),
         "clips": ["human|money-14", "flash|money-14", "v3|money-14"]},
        {"id": "fraction-sign", "title": "The ¾ sign is skipped", "product": "Bulbul v4 Flash and v3",
         "given": fraction["spoken_text"], "got": fraction["heard"],
         "seen": f"With the sign, {signs('¾')} recordings came back right. Written as முக்கால், {in_words('¾')} did.",
         "checked": "First clip on each model by ear. The six recordings by transcript.",
         "impact": "\"Three quarters of the land\" becomes \"the land\".",
         "until": "Write முக்கால்.",
         "request": speech(fraction["spoken_text"]), "clips": ["flash|money-24", "v3|money-24"]},
        {"id": "am-pm", "title": "AM and PM are missing", "product": "Bulbul v4 Flash and v3",
         "given": times["spoken_text"], "got": times["heard"],
         "seen": f"With AM and PM, {signs('10:50 AM, 1:20 PM')} recordings came back right. With காலை and மதியம், "
                 f"{in_words('10:50 AM, 1:20 PM')} did.",
         "checked": "First clip on each model marked as a speech error by ear. The six recordings by transcript.",
         "impact": "A listener cannot tell morning from evening.",
         "until": "Write காலை, மதியம், மாலை or இரவு before the time.",
         "request": speech(times["spoken_text"]), "clips": ["flash|datetime-19", "v3|datetime-19"]},
        {"id": "rupee-sign", "title": "₹ comes back as the English word \"rupees\"", "product": "Bulbul v4 Flash and v3",
         "given": rupees["spoken_text"], "got": rupees["heard"],
         "seen": f"In {in_english} of {len(signs_of_money)} clips with a ₹ sign, on both models. When the sentence had ரூபாய் in words, "
                 f"{kept} of {len(written_out)} came back as ரூபாய். The amounts themselves were mostly right. "
                 "We then spoke one more sentence both ways on each model: the sign became \"rupees\" and the word stayed ரூபாய், both times.",
         "checked": "By transcript only. Nobody has checked this one by ear yet.",
         "impact": "An English word in the middle of a Tamil sentence sounds less natural.",
         "until": "Write ரூபாய் after the amount instead of ₹ before it.",
         "request": speech(rupees["spoken_text"]), "clips": ["flash|money-02", "v3|money-02"]},
        {"id": "tidy-up", "title": "The tidy-up step drops a digit", "product": "Dictate",
         "given": tidied[0]["input"], "got": tidied[0]["output"],
         "seen": f"The reply's own transcript field was right ({tidied[0]['transcript']}), but its text field lost a 4. "
                 f"Seen in {len(tidied)} of {len(load_results('dictate'))} clips.",
         "checked": "By comparing the two fields of one reply.",
         "impact": "A correct number becomes wrong after it was heard correctly.",
         "until": "Read numbers from the transcript field.",
         "request": upload("/v2/dictate", "audio/v3-digits-08.mp3", language_code="ta-IN"), "clips": ["v3|digits-08"]},
        {"id": "lakh-to-dollars", "title": "Lakh rupees become million dollars", "product": "Sarvam Translate",
         "given": price["input"], "got": price["output"],
         "seen": "The same answer on both days we asked. ₹12.5 lakh is ₹1.25 million, so the number is right but the currency is not.",
         "checked": "By reading the reply.",
         "impact": "The price becomes many times higher.",
         "until": "Compare the currency and amount before and after translating.",
         "request": post("/translate", {"input": price["input"], "source_language_code": "ta-IN", "target_language_code": "en-IN",
                                        "model": "sarvam-translate:v1", "mode": "formal"}), "clips": []},
        {"id": "quarter-hour", "title": "ஏழேகால் (7:15) is read as 7:45", "product": "Sarvam 105B, conversational model",
         "given": f"{clock['message']} {clock['question']}", "got": clock["reply"],
         "seen": "The same answer on both days we asked. Sarvam Translate made the same kind of mistake with ஆறேகால் (6:15), writing 6:45.",
         "checked": "By reading the reply.",
         "impact": "Someone could miss a bus or an appointment.",
         "until": "Use the main model, sarvam-105b, which answered 07:15. Or write clock times in digits.",
         "request": post("/v2/chat/completions", chat_request(make_prompt(clock), CHAT_MODEL)[0]), "clips": []},
    ]


def markdown():
    lines = ["# Bug reports for the Sarvam team", "",
             f"{len(build())} findings, each with the exact request we sent, so you can try it yourself. Made by `issues.py` from the saved",
             "results. Tested on Dec 25, 2026, and checked again on Dec 26: none looked fixed yet. Speech changes between recordings, so one try may come back right.", "",
             "**Changed something? Check all nine again:** `python recheck.py` shows the cost, and `--go` runs it. It sends the same requests and",
             "says which reports look fixed. Add `--bulbul MODEL --voice SPEAKER` to try another Bulbul model your key can use.", "",
             f"[Hear the clips in the app]({SITE}#compare-issues). For uploads, the link gives an MP3 copy. Our test sent the original WAV.", ""]
    for number, issue in enumerate(build(), 1):
        lines += [f"## {number}. {issue['title']}", "", "| | |", "|---|---|", f"| **Product** | {issue['product']} |",
                  f"| **Given** | {issue['given']} |", f"| **Got back** | {issue['got']} |", f"| **How often** | {issue['seen']} |",
                  f"| **How we know** | {issue['checked']} |", f"| **Checked again** | {issue['again']} |", f"| **Why it matters** | {issue['impact']} |",
                  f"| **Until it is fixed** | {issue['until']} |", "", "```bash", issue["request"], "```", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    (ROOT / "ISSUES.md").write_text(markdown(), encoding="utf-8", newline="\n")
    print(f"ISSUES.md: {len(build())} bug reports")
