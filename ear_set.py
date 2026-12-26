"""Put every clip that a person has judged into one table, so others can test with it. Free: no API calls.

    python ear_set.py       writes ear_set/clips.csv and ear_set/README.md
"""
import csv
import io
import re
import sys

import build_app
from runner import load_cases
from safe_numbers import LONG_NUMBER
from sarvam_api import ROOT

sys.stdout.reconfigure(encoding="utf-8")

SITE = "https://anbumannan.github.io/sodhanai/app/"
VOICE = {"speech": "wrong", "transcript": "right", "right": "right", "unsure": "unsure"}
SOURCES = {"case": "Bulbul", "repeat": "Bulbul", "safe": "Bulbul with safe_numbers.py", "ordinary": "Bulbul", "reminder": "Bulbul", "human": "person"}
RESULTS = {"pass": "right", "alike": "sounds alike", "fail": "wrong"}


def rows():
    cases = {case["id"]: case for case in load_cases()}
    table = []
    for key, clip in build_app.all_clips().items():
        if clip["k"] not in SOURCES or not (clip["l"] or clip["k"] == "human"):
            continue
        group, name = key.split("|")
        found = re.search(r"(money|datetime|digits|places|tanglish|kural)-\d+(-(roman|mixed))?", name)
        if clip["k"] == "reminder":  # the long number is what must come back
            case = {"category": "reminder", "spoken_text": clip["e"], "accepted_answers": [build_app.digits(LONG_NUMBER.search(clip["e"])[0])]}
        else:
            case = cases[found[0]] if found else {"category": "digits", "spoken_text": clip["e"], "accepted_answers": [build_app.digits(clip["e"])]}
        table.append({
            "clip": f"{group}-{name}", "audio": SITE + clip["a"], "source": SOURCES["safe" if key.endswith("-helper") else clip["k"]],
            "bulbul": "" if clip["k"] == "human" else "v3" if "v3" in key else "v4-flash", "category": case["category"],
            "sentence": case["spoken_text"], "accepted": " | ".join(case["accepted_answers"]),
            "voice": VOICE.get(clip["l"], "right"), "saaras_wrote": clip["h"], "saaras": RESULTS[clip["r"]], "note": clip["n"]})
    return table


def count(table, **wanted):
    return sum(all(row[k] == v for k, v in wanted.items()) for row in table)


def as_csv(table):
    out = io.StringIO()
    writer = csv.DictWriter(out, list(table[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    return out.getvalue()


def guide(table):
    right, missed = count(table, voice="right"), count(table, voice="right", saaras="wrong")
    return f"""# Tamil clips judged by a person

{len(table)} short Tamil clips, each with the sentence, the sound, what Saaras v4 wrote, and whether the **voice** said it correctly.
[clips.csv](clips.csv) opens in Excel, Google Sheets or any code. Made by `ear_set.py` from the saved results.

| The voice was | Clips | Use them to |
|---|---|---|
| Right | {right} | Test speech to text. Saaras v4 wrote {missed} of these wrong |
| Wrong | {count(table, voice="wrong")} | Test whether a checker notices a wrong voice |
| Unsure | {count(table, voice="unsure")} | Leave out, or listen again |

## Test a speech-to-text model

1. Keep the rows where `voice` is `right`.
2. Send each `audio` clip to the model.
3. The answer is right if it contains one of the texts in `accepted`, split at the ` | ` signs. Write numbers one way first, because
   ₹5,00,000 and ஐந்து லட்சம் are the same. `judge()` in [normaliser.py](../normaliser.py) does this.

## Columns

| Column | What it holds |
|---|---|
| `clip`, `audio` | A name, and a link to an MP3 copy. Our tests used the original WAV |
| `source`, `bulbul` | Bulbul, Bulbul with our helper, or a person, and which Bulbul model |
| `category`, `sentence`, `accepted` | The kind of sentence, its text, and what must come back |
| `voice` | `right`, `wrong` or `unsure`: what the listener decided |
| `saaras_wrote`, `saaras` | What Saaras v4 wrote in its default mode, and our checker's result |
| `note` | What the listener heard, if they wrote it down |

## Please know

- **This is not a fair sample.** Most clips are here because something went wrong, so do not read a rate for Bulbul or Saaras from it.
- One Tamil speaker judged the clips. The {count(table, source="person")} clips marked `person` are that speaker reading aloud, so they count as `right`.
- `right` means the listener heard nothing wrong. For Thirukkural lines, small sound differences are easy to miss.
- Many clips repeat the same few long numbers.
- The table is under the [MIT licence](../LICENSE). The licence does not cover the audio: it is output from Sarvam's Bulbul, or the
  author's own voice.
"""


def main():
    table = rows()
    folder = ROOT / "ear_set"
    folder.mkdir(exist_ok=True)
    (folder / "clips.csv").write_text(as_csv(table), encoding="utf-8-sig", newline="\n")
    (folder / "README.md").write_text(guide(table), encoding="utf-8", newline="\n")
    print(f"{len(table)} clips: voice right {count(table, voice='right')} (Saaras wrong on {count(table, voice='right', saaras='wrong')}), "
          f"wrong {count(table, voice='wrong')}, unsure {count(table, voice='unsure')}")


if __name__ == "__main__":
    main()
