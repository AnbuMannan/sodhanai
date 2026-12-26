"""Cut one sound for each digit, 0 to 9, out of saved Bulbul v4 Flash recordings. Free: no new API calls.

    python digit_sounds.py

The app joins these ten sounds in the browser, so it can read out any number without calling an API. A digit cannot be
added or dropped, because each one is its own sound. Nine come from
recordings that our listener heard as right. It needs the saved recordings in cache/, which are not in this repository.
"""
import array
import os
import re
import subprocess
import sys
import wave

os.environ["SODHANAI_OFFLINE"] = "1"  # saved recordings only

import safe_numbers  # noqa: E402
from build_report import load_labels, load_results  # noqa: E402
from sarvam_api import ROOT  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

AUDIO = ROOT / "docs" / "app" / "audio"
INTRO = "வணக்கம். உங்கள் ஆர்டர் எண்"
STEP = 100  # slices in a second
LOUDNESS = 3600
EIGHT = "486"


def read(path):
    with wave.open(str(path)) as file:
        return file.getframerate(), array.array("h", file.readframes(file.getnframes()))


def sounds(samples, rate):
    """The parts between silences, as [start, end] in slices."""
    size = rate // STEP
    peaks = [max(map(abs, samples[i:i + size]), default=0) for i in range(0, len(samples), size)]
    parts = []
    for i, peak in enumerate(peaks):
        if peak > max(peaks) * 0.045:
            if parts and i - parts[-1][1] <= 3:
                parts[-1][1] = i + 1
            else:
                parts.append([i, i + 1])
    return [part for part in parts if part[1] - part[0] >= 4]


def checked_groups():
    """Every short recording inside a v4 Flash helper clip that the listener heard as right."""
    labels, found = load_labels(), {}
    real = safe_numbers.speak

    def remember(text, *args, **kwargs):
        path = real(text, *args, **kwargs)
        found[path] = text
        return path

    jobs = [(row["text"], ("safe", row["id"]), {"first_take": 21 + 10 * row["run"]}) for row in load_results("settings-safe") if row["model"] == "flash"]
    jobs += [(row["text"], ("ordinary", f"{row['id']}-helper"), {}) for row in load_results("ordinary-three-helper")]
    jobs += [(row["text"], ("reminder", f"{row['id']}-helper"), {}) for row in load_results("reminder") if row["way"] == "helper"]
    kept = {}
    for text, label, options in jobs:
        if labels.get(label, {}).get("label") != "right":
            continue
        found.clear()
        safe_numbers.speak = remember
        _, groups = safe_numbers.speak_safely(text, "flash", workers=1, **options)
        safe_numbers.speak = real
        last = {}  # a group recorded again: keep only the last try, the one that was heard
        for path, spoken in found.items():
            last[spoken] = path
        kept.update({path: spoken for spoken, path in last.items()})
    return kept


def save(samples, rate, name):
    level = (sum(s * s for s in samples) / len(samples)) ** 0.5
    gain = min(LOUDNESS / level, 30000 / max(map(abs, samples)))
    fade = rate // 125
    out = array.array("h", (int(s * gain * min(1, i / fade, (len(samples) - 1 - i) / fade)) for i, s in enumerate(samples)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", "-", "-map_metadata", "-1", "-b:a", "64k",
                    str(AUDIO / f"{name}.mp3")], input=out.tobytes(), check=True)


def cut(samples, rate, start, end):
    return samples[max(0, (start - 1) * rate // STEP):(end + 2) * rate // STEP]


def main():
    choices, intro = {}, None
    for path, text in checked_groups().items():
        if text == INTRO:
            intro = path
        digits = text.split()
        if not re.fullmatch(r"\d( \d)+", text) or "8" in digits:
            continue
        rate, samples = read(path)
        parts = sounds(samples, rate)
        if len(parts) != len(digits):  # two digits ran together
            continue
        for i, digit in enumerate(digits):
            before = parts[i][0] - parts[i - 1][1] if i else 12
            after = parts[i + 1][0] - parts[i][1] if i + 1 < len(parts) else 12
            choices.setdefault(digit, []).append((min(before, after), text, i, path))
    for digit, options in sorted(choices.items()):  # the digit with the clearest silence around it
        silence, text, place, path = max(options, key=lambda option: (option[0], option[2] in (1, 2)))
        rate, samples = read(path)
        start, end = sounds(samples, rate)[place]
        save(cut(samples, rate, start, end), rate, f"digit-{digit}")
        print(f"{digit}: {(end - start) / STEP:.2f} s, digit {place + 1} of {text}, {silence / STEP:.2f} s of silence around it")

    # எட்டு has a short silence inside it, so it is cut by hand from "4 8 6", where it stands alone. Saaras checked that
    # recording, but it is not one that the listener heard.
    row = next(row for row in load_results("ordinary") if EIGHT in safe_numbers.digit_groups(row["number"]))
    found = {}
    real = safe_numbers.speak
    safe_numbers.speak = lambda text, *args, **kwargs: found.setdefault(text, real(text, *args, **kwargs))
    safe_numbers.speak_safely(row["text"], "flash", workers=1)
    safe_numbers.speak = real
    rate, samples = read(found[" ".join(EIGHT)])
    parts = sounds(samples, rate)
    assert len(parts) == 4, parts  # 4, the two halves of 8, and 6
    save(cut(samples, rate, parts[1][0], parts[2][1]), rate, "digit-8")
    print(f"8: {(parts[2][1] - parts[1][0]) / STEP:.2f} s, from 4 8 6")
    rate, samples = read(intro)
    save(samples, rate, "digit-intro")
    print(f"intro: {len(samples) / rate:.2f} s")


if __name__ == "__main__":
    main()
