"""Check the number helper with a pretend Bulbul and Saaras. Free: no key and no API calls.

    python test_safe_numbers.py
"""
import re
import sys
import tempfile
import threading
import time
import wave
import zipfile
from pathlib import Path

import safe_numbers
from sarvam_api import ROOT
from test_safe_numbers_cases import CARE, GROUPS, REWRITES

sys.stdout.reconfigure(encoding="utf-8")

problems = [f"{text}: needs_care should be {want}" for text, want in CARE if safe_numbers.needs_care(text) != want]
problems += [f"{text}: got {got}" for text, want in REWRITES if (got := safe_numbers.rewrite(text)) != want]
problems += [f"{text}: got {got}" for text, want in GROUPS
             if (got := [piece for piece, is_number in safe_numbers.split_text(text) if is_number]) != want]

# A pretend Bulbul that saves silence, and a pretend Saaras that mishears "2222" twice before getting it right
folder = Path(tempfile.mkdtemp())
spoken, misses = {}, []
lock = threading.Lock()
busy = most_busy = 0


def pretend_speak(text, model, preprocess, take, language, speaker):
    global busy, most_busy
    with lock:
        path = folder / f"{len(spoken)}.wav"
        spoken[path] = text
        busy += 1
        most_busy = max(most_busy, busy)
    time.sleep(0.05)
    with wave.open(str(path), "wb") as clip:
        clip.setparams((1, 2, 8000, 0, "NONE", ""))
        clip.writeframes(bytes(1600))
    with lock:
        busy -= 1
    return path


def pretend_transcribe(audio, model, mode="transcribe", language="ta-IN"):
    digits = spoken[audio].replace(" ", "")
    if digits == "2222" and len(misses) < 2:
        misses.append(audio)
        return "22222"
    return digits


safe_numbers.speak, safe_numbers.transcribe, safe_numbers.FILES = pretend_speak, pretend_transcribe, folder
for language in ("ta-IN", "hi-IN"):
    misses.clear()
    audio, groups = safe_numbers.speak_safely("1111 2222 3333 4444", language=language)
    if [(g["group"], g["tries"], g["ok"]) for g in groups] != [("1111", 1, True), ("2222", 3, True), ("3333", 1, True), ("4444", 1, True)]:
        problems.append(f"{language}: {groups}")
    if not audio.exists():
        problems.append(f"{language}: no joined clip")

if most_busy < 2:
    problems.append("The groups were made one after another, not together")
spoken.clear()
audio, groups = safe_numbers.speak_safely("எண் 0000 1234 0000")
if [g["group"] for g in groups] != ["0000", "1234", "0000"] or len(spoken) != 3:
    problems.append(f"A repeated group should be recorded once and kept in its place: {groups}, {len(spoken)} recordings")

version = re.search(r'version = "(.+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"))[1]
with zipfile.ZipFile(ROOT / "docs" / f"sodhanai-{version}-py3-none-any.whl") as wheel:  # the file that pip install downloads
    names = {name for name in wheel.namelist() if "/" not in name}
    if names != {"safe_numbers.py", "normaliser.py", "sarvam_api.py"}:
        problems.append(f"The pip package holds {names}")
    for name in names:
        if wheel.read(name).decode().split() != (ROOT / name).read_text(encoding="utf-8").split():
            problems.append(f"The pip package has an old {name}. Run: python make_packages.py")

print("\n".join(problems) or f"All {len(CARE) + len(REWRITES) + len(GROUPS) + 4} helper checks passed")
sys.exit(bool(problems))
