"""Check "test your own sentences". Free: no key and no API calls.

    python test_own.py

1. Its automatic scoring agrees with every number clip we have already checked.
2. A run with a pretend Bulbul and Saaras makes a correct, safe results page.
"""
import contextlib
import io
import sys
import tempfile
import wave
from pathlib import Path

import own_test
from build_report import load_results

sys.stdout.reconfigure(encoding="utf-8")
problems = []

# ---------- 1. Scoring ----------
agree = check = total = 0
for name in ("flash", "v3", "repeat", "workaround", "settings-speak"):
    for row in load_results(name):
        if row.get("category") not in (None, "money", "datetime", "digits"):
            continue
        given, heard = row.get("spoken_text") or row.get("text") or row["input"], row.get("heard") or row["output"]
        ours = own_test.compare(given, heard)
        total += 1
        agree += ours == row["result"]
        check += ours == "check"
        if ours not in (row["result"], "check"):
            problems.append(f"{name} {row['id']}: saved as {row['result']}, own_test says {ours}")
print(f"Scoring: {agree} of {total} the same, {check} marked for a listener")

EXAMPLES = [
    ("கட்டணம் ₹5,00,000.", "கட்டணம் ஐந்து லட்சம் ரூபாய்", "", "ta-IN", "pass"),
    ("கட்டணம் ₹500.", "கட்டணம் ₹5,000", "", "ta-IN", "fail"),
    ("மாலை 6:45 மணிக்கு வா.", "மாலை 6 மணி 45 நிமிடம் மணிக்கு வா", "", "ta-IN", "pass"),
    ("கூட்டம் 9:30 AM.", "கூட்டம் 9 மணி 30 நிமிடம்", "", "ta-IN", "fail"),
    ("நாளை வருகிறேன்.", "நாளை வருகிறேன்", "", "ta-IN", "pass"),
    ("நாளை வருகிறேன்.", "நேற்று வந்தேன்", "", "ta-IN", "fail"),
    ("பேருந்து தூத்துக்குடி போகும்.", "பஸ் தூத்துக்குடி போகும்", "தூத்துக்குடி", "ta-IN", "pass"),
    ("खाता नंबर 7777777।", "खाता नंबर 7777777।", "", "hi-IN", "pass"),
    ("₹5 लाख मिले।", "पाँच लाख रुपये मिले।", "", "hi-IN", "check"),
]
problems += [f"{given} | {heard}: got {got}, not {want}" for given, heard, expected, language, want in EXAMPLES
             if (got := own_test.compare(given, heard, expected, language)) != want]

# ---------- 2. A pretend run ----------
folder = Path(tempfile.mkdtemp())


def pretend_speak(text, model, preprocess, language, speaker):
    if "error" in text:
        raise own_test.ApiError("No connection")
    path = folder / f"{abs(hash(text))}.wav"
    with wave.open(str(path), "wb") as clip:
        clip.setparams((1, 2, 8000, 0, "NONE", ""))
        clip.writeframes(bytes(1600))
    spoken[path] = text
    return path


spoken = {}
own_test.speak = pretend_speak
own_test.transcribe = lambda audio, model, language: {"எண் 7777777.": "எண் 7777777777."}.get(spoken[audio], spoken[audio])


def pretend_helper(text, model, language, workers=1):
    audio = pretend_speak("எண் 777 7777", model, True, language, None)
    return audio, [{"group": "777", "ok": True}, {"group": "7777", "ok": True}]


own_test.speak_safely = pretend_helper
rows = own_test.read_sentences("எண் 1234.\n\nஎண் 7777777.\n<script>alert(1)</script> எண் 5 | 5\nerror 1\n")
results = own_test.run(rows, "flash", "ta-IN", helper=True)
if [r["result"] for r in results] != ["pass", "fail", "pass", "error"]:
    problems.append(f"Pretend run: {[r['result'] for r in results]}")
if [("helped" in r) for r in results] != [False, True, False, False]:
    problems.append("The helper must run only on the sentence that changed")
if results[1]["helped"]["result"] != "pass":
    problems.append("The helper's clip was scored wrongly")
page = own_test.save_page(results, "flash", "ta-IN", folder / "page").read_text(encoding="utf-8")
if "<script>" in page or "<mark>7777777777" not in page or len(list((folder / "page").glob("*.wav"))) != 4 or "With our helper" not in page:
    problems.append("The results page is wrong")


def end_of(text, *options):
    """Runs the command as the GitHub Action does. Returns how it ended: None is good, a message means it failed."""
    (folder / "list.txt").write_text(text, encoding="utf-8")
    sys.argv = ["own_test.py", str(folder / "list.txt"), "--go", "--strict", "--out", str(folder / "out"),
                "--summary", str(folder / "summary.md"), *options]
    try:
        with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())):
            own_test.main()
    except SystemExit as end:
        return str(end.code)


before = len(spoken)
if "Stopped" not in (end_of("எண் 1234.", "--max-rupees", "0.001") or "") or len(spoken) != before:
    problems.append("The cost limit did not stop the run")
if end_of("எண் 1234.", "--max-rupees", "5") is not None:
    problems.append("A good list must pass the automatic check")
if "1 of 2" not in (end_of("எண் 1234.\nஎண் 7777777.") or "") or "1 of 1" not in (end_of("error 1") or ""):
    problems.append("A changed number or a failed call must fail the automatic check")
table = (folder / "summary.md").read_text(encoding="utf-8") + own_test.summary([{"result": "pass", "given": "a|b", "heard": "<b>"}])
if "| Changed | எண் 7777777. |" not in table or "| Right | a&#124;b | &lt;b&gt; |" not in table:
    problems.append("The summary table is wrong")
for bad in ("", "x\n" * 101, "அ" * 501):
    try:
        own_test.read_sentences(bad)
        problems.append("A bad list was accepted")
    except ValueError:
        pass

print("\n".join(problems) or f"All consistent, and {len(EXAMPLES)} examples and the pretend run passed")
sys.exit(bool(problems))
