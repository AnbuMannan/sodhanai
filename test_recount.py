"""Runs the "Check our numbers" page's own code on the files in this folder. Every claim must match. No API calls."""
import json
import subprocess
import sys
from pathlib import Path

from build_app import number_words

ROOT = Path(__file__).parent
script = """const fs = require("fs"), read = name => fs.readFileSync(name, "utf8");
eval(read("numbers.js") + read("recount.js") + `
const files = Object.fromEntries(RAW_FILES.map(name => [name, read(name)])), words = JSON.parse(read(0));
const good = recount(files, words), broken = recount({ ...files, "results/flash.jsonl": files["results/flash.jsonl"].replace('"result": "pass"', '"result": "fail"') }, words);
console.log(JSON.stringify({ good, noticed: !broken[0].same && broken[1].same }));`);"""
reply = subprocess.run(["node", "-e", script], cwd=ROOT, input=json.dumps(number_words()), capture_output=True, text=True, encoding="utf-8")
if reply.returncode:
    sys.exit(reply.stderr)
result = json.loads(reply.stdout)
wrong = [row for row in result["good"] if not row["same"]]
for row in wrong:
    print(f"{row['claim']}: we say {row['ours']}, {row['file']} says {row['counted']}")
if not result["noticed"]:
    print("The recount did not notice a changed result")
print(f"{len(result['good']) - len(wrong)} of {len(result['good'])} claims match the raw files")
sys.exit(bool(wrong) or not result["noticed"])
