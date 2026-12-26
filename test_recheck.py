"""Check recheck.py with pretend Sarvam services. Free: no key and no API calls.

    python test_recheck.py

1. If every answer is the same as before, no report may look fixed.
2. If every answer is right, every report must look fixed.
3. If the service is down, no report may look fixed.
"""
import base64
import io
import sys
import tempfile
import wave
from pathlib import Path

import issues
import recheck
import sarvam_api
import token_factory

sys.stdout.reconfigure(encoding="utf-8")
problems = []
checks = recheck.build_checks()
RIGHT = {
    "repeated-digits": "பதிவு எண் 7777777.", "missing-zeros": "குறிப்பு எண் 1000 0000 0001.",
    "large-amount": "நிறுவனத்தின் லாபம் ₹10,05,00,050 ஆக உயர்ந்தது.", "fraction-sign": "நிலத்தில் முக்கால் பங்கு அவருக்குச் சொந்தம்.",
    "am-pm": "கூட்டம் 10:50 AM முதல் 1:20 PM வரை.", "rupee-sign": "வங்கியில் 25,50,000 ரூபாய் வீட்டுக் கடன் கிடைத்தது.",
    "tidy-up": "கணக்கு எண் 1111 2222 3333 4444.", "lakh-to-dollars": "He purchased the building for ₹12.5 lakh.", "quarter-hour": "07:15",
}


def recording(number):
    """A silent clip whose length says which sentence it is."""
    data = io.BytesIO()
    with wave.open(data, "wb") as clip:
        clip.setparams((1, 2, 8000, 0, "NONE", ""))
        clip.writeframes(bytes(2 * (800 + number)))
    return data.getvalue()


def pretend(answers):
    """answers(issue, model) gives the next reply."""
    waiting = {}  # audio: (issue, model)

    def post(path, json=None, data=None, files=None):
        if path == "/text-to-speech":
            model = "flash" if json["model"] == sarvam_api.TTS_MODELS["flash"]["model"] else "v3"
            issue = next(c["issue"] for c in checks if c.get("text") == json["text"])
            audio = recording(len(waiting))
            waiting[audio] = (issue, model)
            return {"audios": [base64.b64encode(audio).decode()]}
        if path == "/speech-to-text":
            name, audio, _ = files["file"]
            uploads = {"human-digits-09.wav": "missing-zeros", "human-money-14.wav": "large-amount"}
            return {"transcript": answers(*(waiting.get(audio) or (uploads[name], None)))}
        if path == "/v2/dictate":
            return {"text": answers("tidy-up", None), "transcript": ""}
        if path == "/translate":
            return {"translated_text": answers("lakh-to-dollars", None)}
        return {"choices": [{"message": {"content": answers("quarter-hour", None)}}], "usage": {}}
    return post


def rows_with(post):
    sarvam_api._post = token_factory._post = post
    with tempfile.TemporaryDirectory() as folder:
        sarvam_api.FILES = Path(folder)
        return [recheck.run(check) for check in checks]


def broken(*args, **kwargs):
    raise sarvam_api.ApiError("503")


saved = {(c["issue"], c["model"]): list(c["before"]) for c in checks}
same = rows_with(pretend(lambda issue, model: saved[issue, model].pop(0)))
problems += [f"Same answers, but {r['issue']} on {r['on']} says {r['before']} before and {r['now']} now ({r['verdict']})"
             for r in same if r["now"] != r["before"] or r["verdict"] == "Looks fixed"]
fixed = rows_with(pretend(lambda issue, model: RIGHT[issue]))
problems += [f"Right answers, but {r['issue']} on {r['on']} says {r['verdict']}: {r['answer']}" for r in fixed if r["verdict"] != "Looks fixed"]
# "In the morning" and "in the afternoon" in Tamil are as good as AM and PM
if not all(c["right"]("கூட்டம் காலை 10:50 முதல் மதியம் 1:20 வரை.") for c in checks if c["issue"] == "am-pm"):
    problems.append("Tamil time words are not accepted for AM and PM")
problems += [f"Service down, but {r['issue']} says {r['verdict']}" for r in rows_with(broken) if r["verdict"] != "No answer"]
missing = {issue["id"] for issue in issues.build()} - {check["issue"] for check in checks}
problems += [f"No check for {issue}" for issue in missing]
if len(recheck.report(same, "today").splitlines()) != len(checks) + 6:
    problems.append("The report table is broken")

for problem in problems:
    print("PROBLEM", problem)
print(f"{len(checks)} checks for {len(issues.build())} bug reports: {'problems found' if problems else 'all behave correctly'}")
sys.exit(bool(problems))
