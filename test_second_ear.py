"""Check the second ear without any recordings: it must read numbers put together from its own example sounds."""
import json
import subprocess
import sys

import second_ear
from sarvam_api import ROOT

sys.stdout.reconfigure(encoding="utf-8")

CODE = """
const ear = require("./second_ear.js"), fs = require("fs"), sounds = ear.unpack(JSON.parse(fs.readFileSync("docs/app/ear.json")));
console.log(JSON.stringify(JSON.parse(fs.readFileSync(0)).map((number, turn) => {
  const parts = [sounds.find(s => !s[0]), ...[...number].map((d, i) => { const same = sounds.filter(s => s[0] === d); return same[(i + turn) % same.length]; })].map(s => s[1]);
  const out = new Float32Array(parts.reduce((n, p) => n + p.length, 0)); let at = 0; for (const p of parts) { out.set(p, at); at += p.length; }
  return ear.decode({ n:out.length / ear.SIZE, out, loud:new Float64Array(out.length / ear.SIZE) }, sounds).map(d => d.digit).join("");
})));
"""
NUMBERS = ["7777777", "77777777777", "100000000001", "10000000001", "1111222233334444", "258813998698", "0123456789", "9876543210"]

read = json.loads(subprocess.run(["node", "-e", CODE], input=json.dumps(NUMBERS), capture_output=True, text=True, encoding="utf-8", check=True, cwd=ROOT).stdout)
wrong = [(a, b) for a, b in zip(NUMBERS, read) if a != b]
assert not wrong, wrong
summary = second_ear.summary()
assert f'"ear": {json.dumps(summary)}' in (ROOT / "docs" / "app" / "index.html").read_text(encoding="utf-8"), "the page shows other numbers"
slip, exact, zeros = summary["slip"], summary["exact"], summary["zeros"]
readme = (ROOT / "README.md").read_text(encoding="utf-8")
assert f"{slip[0]} of {slip[2]}" in readme and f"{exact[0]} of {exact[2]}" in readme and f"{zeros[0]} of {zeros[2]}" in readme
print(f"{len(NUMBERS)} numbers read back from their own sounds, and the page and README match the results")
