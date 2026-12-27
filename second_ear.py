"""The second ear: count the digits in a recording from its sound alone, with no AI model and no API call.

    python second_ear.py          read every v4 Flash number again and compare it with Saaras and with our listener

Saaras can lose count when a digit repeats, so it cannot always say whether Bulbul slipped. This is a second opinion.
It matches the sound against a few examples of each digit (second_ear.js). The examples come from short helper groups.
None of the recordings it is scored on is used as an example. It knows one voice, Bulbul v4 Flash in Tamil, and
only numbers read digit by digit. It needs the saved recordings in cache/, which are not in this repository.
"""
import base64
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import digit_sounds
import safe_numbers
from build_report import load_labels, load_results
from sarvam_api import ApiError, ROOT

sys.stdout.reconfigure(encoding="utf-8")

EXAMPLES = ROOT / "docs" / "app" / "ear.json"
RESULTS = ROOT / "results" / "second_ear.jsonl"
AUDIO = ROOT / "docs" / "app" / "audio"
EACH = 6  # examples of each digit, from the shortest to the longest

# What our listener counted, from the notes in labels.csv, for the recordings where the voice slipped.
HEARD = {"flash|digits-08": ["11111222233334444"], "repeat|flash-digits-08-take2": ["11111222233334444"], "repeat|flash-digits-08-take3": ["11111222233334444"],
         "flash|digits-09": ["10000000001"], "flash|digits-13": ["9111020304050"], "repeat|flash-digits-13-take3": ["9111020304050"],
         "flash|digits-23": ["7" * 10, "7" * 11], "repeat|flash-digits-23-take2": ["7" * 11], "ordinary|three-2": ["322226468"], "ordinary|three-9": ["472153999110"]}

NODE = """
const ear = require("./second_ear.js"), fs = require("fs"), { execFileSync } = require("child_process");
const job = JSON.parse(fs.readFileSync(0, "utf8"));
const read = path => { const b = execFileSync("ffmpeg", ["-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], { maxBuffer:1e8 }); return new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)); };
if (job.cuts) console.log(JSON.stringify(job.cuts.map(([path, parts]) => { const { out } = ear.features(read(path)); return parts.map(([a, z]) => [...out.slice(Math.max(0, a) * ear.SIZE, z * ear.SIZE)].map(v => Math.max(-127, Math.min(127, Math.round(v * 24))))); })));
else { const sounds = ear.unpack(JSON.parse(fs.readFileSync(job.examples))); console.log(JSON.stringify(job.clips.map(path => ear.decode(ear.features(read(path)), sounds)))); }
"""


def node(job):
    return json.loads(subprocess.run(["node", "-e", NODE], input=json.dumps(job), capture_output=True, text=True, encoding="utf-8", check=True, cwd=ROOT).stdout)


def saved_groups():
    """Every short recording that the helper made for the ordinary numbers, as {text: path}."""
    found, real = {}, safe_numbers.speak
    safe_numbers.speak = lambda text, *args, **kwargs: found.setdefault(text, real(text, *args, **kwargs))
    for row in load_results("ordinary"):
        try:
            safe_numbers.speak_safely(row["text"], "flash", workers=1)
        except ApiError:  # never spoken with the helper, so nothing is saved
            pass
    safe_numbers.speak = real
    return found


def make_examples():
    groups, cuts = saved_groups(), []
    recordings = [(path, text) for text, path in groups.items()]
    recordings += [(path, text) for path, text in digit_sounds.checked_groups().items() if re.fullmatch(r"[0-79]( [0-79])+", text)]
    for path, text in recordings:
        rate, samples = digit_sounds.read(path)
        parts, digits = digit_sounds.sounds(samples, rate), text.split()
        if re.fullmatch(r"\d( \d)+", text):
            if len(parts) != len(digits) + digits.count("8"):  # எட்டு has a short silence inside it
                continue
            place, named = 0, []
            for digit in digits:
                end = place + (digit == "8")
                named.append((digit, parts[place][0] - 1, parts[end][1] + 1))
                place = end + 1
            cuts.append((str(path), named))
        elif "எண்" in text and not re.search(r"\d", text):  # the words before the number, so எண் is not taken for a digit
            end = parts[-1][1] + 1
            cuts.append((str(path), [("", end - size, end) for size in (22, 32, 45)]))
    made = node({"cuts": [[path, [[a, z] for _, a, z in named]] for path, named in cuts]})
    by_name = {}
    for (_, named), values in zip(cuts, made):
        for (name, _, _), value in zip(named, values):
            by_name.setdefault(name, []).append(value)
    keep = [("", value) for value in by_name.pop("")[:9]]
    for digit, options in sorted(by_name.items()):
        options.sort(key=len)
        for i in sorted({round(k * (len(options) - 1) / (EACH - 1)) for k in range(EACH)}):
            keep.append((digit, options[i]))
    data = base64.b64encode(b"".join(bytes(v & 255 for v in value) for _, value in keep)).decode()
    EXAMPLES.write_text(json.dumps({"names": [name for name, _ in keep], "lengths": [len(value) // 24 for _, value in keep], "data": data}), encoding="utf-8")
    print(f"{len(keep)} examples, {EXAMPLES.stat().st_size // 1000} kB")


def summary():
    """The numbers on the page: [second ear, Saaras, out of]."""
    rows = [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines()]
    checked = [row for row in rows if row["listener"]]
    counted = [row for row in checked if row["heard"]]
    zeros = [row for row in counted if row["given"] == "100000000001"]

    def score(chosen, right):
        return [sum(right(row, who) for row in chosen) for who in ("second_ear", "saaras")] + [len(chosen)]
    return {"slip": score(checked, lambda row, who: (row[who] == row["given"]) == (row["listener"] == "right")),
            "exact": score(counted, lambda row, who: row[who] in row["heard"]), "zeros": score(zeros, lambda row, who: row[who] in row["heard"]),
            "ordinary": score([row for row in rows if row["used_to_choose_settings"]], lambda row, who: row[who] == row["given"])}


def clips():
    """Every Tamil number that v4 Flash read digit by digit without the helper."""
    import build_app
    labels = load_labels()
    for key, clip in build_app.all_clips().items():
        kind, name = key.split("|")
        number = clip["d"] and "v3" not in key and "helper" not in key and (
            clip["k"] == "ordinary" or (clip["k"] == "case" and clip["c"] == "Digits") or (kind == "repeat" and "digits" in name) or re.match(r"workaround\|flash-[123]-digits", key))
        if number:
            yield key, clip


def main():
    make_examples()
    jobs = [(key, clip) for key, clip in clips()]
    paths = [str(ROOT / clip["wav"]) for _, clip in jobs]
    with ThreadPoolExecutor(4) as pool:
        parts = pool.map(lambda i: node({"examples": str(EXAMPLES), "clips": paths[i:i + 10]}), range(0, len(paths), 10))
        heard = [digits for part in parts for digits in part]
    rows = []
    for (key, clip), digits in zip(jobs, heard):
        rows.append({"clip": key, "given": re.sub(r"\D", "", clip["e"]), "second_ear": "".join(d["digit"] for d in digits), "saaras": re.sub(r"\D", "", clip["h"]),
                     "listener": {"right": "right", "transcript": "right", "speech": "slipped"}.get(clip["l"], ""), "note": clip["n"],
                     "heard": HEARD.get(key, []) if clip["l"] == "speech" else [re.sub(r"\D", "", clip["e"])] if clip["l"] else [],
                     "used_to_choose_settings": key.startswith("ordinary|") and clip["r"] == "pass"})
    RESULTS.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8", newline="\n")
    for row in rows:
        if row["listener"] or row["second_ear"] != row["given"]:
            print(row["clip"], row["given"], "| ear", row["second_ear"], "| Saaras", row["saaras"], "|", row["listener"], row["note"])
    print(summary())


if __name__ == "__main__":
    main()
