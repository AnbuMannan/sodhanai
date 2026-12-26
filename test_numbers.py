"""Check that numbers.js (the Try it page) agrees with own_test.py on our saved Tamil clips. Free. Needs Node.

    python test_numbers.py
"""
import json
import shutil
import subprocess
import sys

import own_test
from build_app import number_words
from build_report import load_results
from sarvam_api import ROOT

sys.stdout.reconfigure(encoding="utf-8")
if not shutil.which("node"):
    sys.exit("This test needs Node: https://nodejs.org")

pairs = [(r.get("spoken_text") or r.get("text") or r["input"], r.get("heard") or r["output"])
         for name in ("flash", "v3", "human", "repeat", "workaround", "settings-listen", "settings-speak", "settings-safe",
                      "ordinary", "ordinary-v3", "ordinary-three", "ordinary-three-v3", "ordinary-three-helper")
         for r in load_results(name)]
pairs += [("கட்டணம் ₹5,00,000.", "கட்டணம் ஐந்து லட்சம் ரூபாய்."), ("கூட்டம் 9:30 AM.", "கூட்டம் 9 மணி 30 நிமிடம்."), ("₹1.25 கோடி", "ஒன்றேகால் கோடி ரூபாய்"),
          ("நாளை வருகிறேன்.", "நேற்று வந்தேன்"), ("கசடறக் கற்பவை", "கசடரக் கற்பவை"), ("₹45,000", "நாற்பத்து ஐந்தாயிரம்"),
          ("15/03/2026", "மார்ச் 15, 2026"), ("எண் 007", "எண் 7"), ("₹42.50", "₹42.5"), ("௧௨௩ ரூபாய்", "123 ரூபாய்")]
script = """
let text = "";
process.stdin.on("data", part => text += part).on("end", () => {
  const { words, pairs } = JSON.parse(text), check = require("./numbers.js")(words);
  console.log(JSON.stringify(pairs.map(([given, heard]) => check.compare(given, heard).result)));
});"""
reply = subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps({"words": number_words(), "pairs": pairs}),
                       capture_output=True, text=True, encoding="utf-8")
if reply.returncode:
    sys.exit(reply.stderr)
wrong = [(given, heard, want, got) for (given, heard), got in zip(pairs, json.loads(reply.stdout))
         if (want := own_test.compare(given, heard)) != got]
for given, heard, want, got in wrong[:20]:
    print(f"Python says {want}, the page says {got}: {given} | {heard}")
print(f"{len(pairs) - len(wrong)} of {len(pairs)} clips scored the same in Python and in the browser")
sys.exit(bool(wrong))
