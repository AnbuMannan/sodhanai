"""Check that safe_numbers.mjs does the same as safe_numbers.py. Free: no key and no API calls. Needs Node.

    python test_js_helper.py
"""
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import wave
from pathlib import Path

import normaliser
import safe_numbers
from build_report import load_results
from sarvam_api import FLASH_VOICES, ROOT
from test_safe_numbers_cases import CARE, GROUPS, REWRITES

sys.stdout.reconfigure(encoding="utf-8")
if not shutil.which("node"):
    sys.exit("This test needs Node: https://nodejs.org")

# Every sentence in our saved results, and what the helper should do with each
texts = {row.get(key) for file in (ROOT / "results").glob("*.jsonl") if file.stem != "usage" for row in load_results(file.stem)
         for key in ("spoken_text", "text", "input", "given") if isinstance(row.get(key), str)}
texts |= {pair[0] for pair in CARE + REWRITES + GROUPS} | {"கடை 12:05 am, 3:00pm", "அறை10:30 AM", "+௯௧ ௧௧௧௧௧௧௧", "1111111.", "1111111.5", "½ கிலோ 0000000 1234567", ""}
texts = sorted(texts)


def pieces(text):
    return [[piece.strip(), is_number] for piece, is_number in safe_numbers.split_text(text) if is_number or re.search(r"\w", piece)]


# Tamil digit words: every spelling our checker knows, alone and in a group
words = [w for w, value in normaliser.NUMBER_WORDS.items() if value in range(10)]
words += [w for w, same in normaliser.VARIANTS.items() if normaliser.NUMBER_WORDS.get(same, 99) in range(10)]
heard = words + [f"{w} {w}, {w}." for w in words] + ["௧௨ 3", "மூஞ்ச மூஞ்ச", "7777"]

package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))  # the file that npm install downloads must hold this same helper
with tarfile.open(ROOT / "docs" / f"sodhanai-{package['version']}.tgz") as packed:
    for name in ("safe_numbers.mjs", "package.json"):
        if packed.extractfile(f"package/{name}").read().decode().split() != (ROOT / name).read_text(encoding="utf-8").split():
            sys.exit(f"docs/sodhanai-{package['version']}.tgz has an old {name}. Run: python make_packages.py")

folder = Path(tempfile.mkdtemp())
clips = []
for i, size in enumerate((800, 333, 1200)):
    clips.append(folder / f"{i}.wav")
    with wave.open(str(clips[-1]), "wb") as clip:
        clip.setparams((1, 2, 24000, 0, "NONE", ""))
        clip.writeframes(bytes((i + n) % 251 for n in range(size * 2)))
safe_numbers.join(clips, folder / "joined.wav")

script = r"""
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const { texts, heard, clips, joined, helper, page } = JSON.parse(readFileSync(0, "utf8"));
const js = await import(pathToFileURL(helper).href);
const out = { problems: [] };
out.texts = texts.map(t => [js.rewrite(t), js.needsCare(t), js.splitText(t).map(p => [p.text, p.isNumber])]);
const app = new Function(page + "; return { LONG, asciiDigits, needsCare, digitGroups };")();  // the copy inside the app
out.page = texts.map(t => (t.match(app.LONG) || []).map(n => [app.needsCare(n), app.digitGroups(n)]));
out.heard = heard.map(h => js.digitsHeard(h));
const wavs = clips.map(c => readFileSync(c));
if (!js.joinWavs(wavs).equals(readFileSync(joined))) out.problems.push("The joined clip is not the same as Python's");

// A pretend Bulbul and Saaras. "2222" is misheard twice, "5555" always, and the first call is told to wait
let calls = [], busy = 0, mostBusy = 0, missed = 0, refused = false;
globalThis.fetch = async (url, { headers, body }) => {
  if (!refused) { refused = true; return new Response("slow down", { status: 429, headers: { "Retry-After": "0.01" } }); }
  mostBusy = Math.max(mostBusy, ++busy);
  await new Promise(done => setTimeout(done, 20));
  busy--;
  if (headers["api-subscription-key"] !== "pretend") return new Response("bad key", { status: 403 });
  if (url.endsWith("/text-to-speech")) {
    const request = JSON.parse(body);
    calls.push(request);
    return Response.json({ audios: [Buffer.concat([wavs[0], Buffer.from(`note${request.text}`)]).toString("base64")] });
  }
  const said = Buffer.from(await body.get("file").arrayBuffer()).toString("utf8").split("note")[1].replaceAll(" ", "");
  if (body.get("mode") !== (body.get("language_code") === "ta-IN" ? "verbatim" : "transcribe")) out.problems.push("Wrong Saaras mode");
  return Response.json({ transcript: said === "5555" || (said === "2222" && missed++ < 2) ? said + said[0] : said });
};
const run = async (text, options) => { calls = []; return js.speakSafely(text, { apiKey: "pretend", ...options }); };
const same = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) out.problems.push(`${name}: ${JSON.stringify(got)}`); };
for (const language of ["ta-IN", "hi-IN"]) {
  missed = 0;
  const { groups, ok } = await run("1111 2222 3333 4444", { language });
  same(language, [groups.map(g => g.tries), ok], [[1, 3, 1, 1], true]);
}
const twice = await run("எண் 0000 1234 0000");
same("A repeated group is recorded once", [twice.groups.map(g => g.group), calls.length], [["0000", "1234", "0000"], 3]);
const never = await run("5555 1234");
same("A group that never passes is reported", [never.ok, never.groups[0].tries], [false, 4]);
await run("1111 2222", { model: "bulbul:v3" });
same("v3 voice", calls[0].speaker, "gokul");
for (const [name, options] of [["No key", { apiKey: "" }], ["Bad key", { apiKey: "wrong" }], ["Unknown language", { language: "xx-IN" }]])
  await run("1111 2222", options).then(() => out.problems.push(`${name} should stop with an error`), () => {});
if (mostBusy < 2) out.problems.push("The groups were made one after another, not together");
out.voices = {};
for (const language of VOICES_TO_CHECK) { await run("a", { language }); out.voices[language] = calls[0].speaker; }
console.log(JSON.stringify(out));
""".replace("VOICES_TO_CHECK", json.dumps(list(FLASH_VOICES)))
template = (ROOT / "app_template.html").read_text(encoding="utf-8")
page = template[template.index("const DATE ="):template.index("function checkText(")]
reply = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                       input=json.dumps({"texts": texts, "heard": heard, "clips": [str(c) for c in clips], "joined": str(folder / "joined.wav"),
                                         "helper": str(ROOT / "safe_numbers.mjs"), "page": page}))
if reply.returncode:
    sys.exit(reply.stderr)
got = json.loads(reply.stdout)
problems = got["problems"]
for text, result in zip(texts, got["texts"]):
    want = [safe_numbers.rewrite(text), safe_numbers.needs_care(text), pieces(text)]
    if result != want:
        problems.append(f"{text}: Python {want}, JavaScript {result}")
for text, result in zip(texts, got["page"]):
    want = [[safe_numbers.needs_care(n), safe_numbers.digit_groups(safe_numbers.ascii_digits(n))] for n in safe_numbers.LONG_NUMBER.findall(text)]
    if result != want:
        problems.append(f"{text}: Python {want}, the app {result}")
for text, result in zip(heard, got["heard"]):
    want = normaliser.normalise(text).replace(" ", "")
    if result != want:
        problems.append(f"Heard {text}: Python {want}, JavaScript {result}")
if got["voices"] != FLASH_VOICES:
    problems.append("The voices differ")
print("\n".join(problems[:20]) or f"JavaScript and Python agree on {len(texts)} sentences and {len(heard)} transcripts")
sys.exit(bool(problems))
