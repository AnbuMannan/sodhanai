"""Build the Answer sheet page from saved results. Makes no API calls. Needs ffmpeg only for clips recorded on this computer.

    python build_app.py              -> private/app/ (a preview only you can see)
    python build_app.py --publish    -> docs/app/ (public after the next push)
"""
import array
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from build_report import CATEGORIES, HUMAN_NOTES, MODELS, PRODUCTS, load_labels, load_results, summarise_product, summarise_voice_agent
import cowork_test
import helper_cost
import helper_speed
import second_ear
import blind_test
import issues
import normaliser
import safe_numbers
from language_test import VALUES
from sarvam_api import ROOT

BARS = 56  # bars in each sound wave
PREVIEW = ROOT / "private" / "app"
PUBLIC = ROOT / "docs" / "app"
WAYS = {"digits": "As digits or signs", "spaced": "Spaced out", "words": "In words"}


def digits(text):
    return re.sub(r"\D", "", text)


def is_plain_number(expected, heard, result):
    """True when the page can compare digit by digit without misleading anyone."""
    if re.search(r"[A-Za-z.:/,₹¾-]", expected.rstrip(".")) or not digits(expected) or not digits(heard):
        return False
    return len(digits(expected)) >= 4 and (result == "fail" or digits(expected) == digits(heard))


def all_clips():
    """Every public clip, keyed so the page can link to it. Beta results are never read here."""
    labels = load_labels()
    for r in load_results("blind"):  # the plain recordings heard in the blind test
        if r["clip"].startswith("repeat|"):
            labels[tuple(r["clip"].split("|"))] = {"label": "right" if r["heard"] == "right" else "speech", "note": r["note"]}
    clips = {}

    def add(kind, model, name, category, expected, heard, result, wav, mp3, note=""):
        label = labels.get((model, name), {})
        clips[f"{model}|{name}"] = {
            "k": kind, "m": model, "id": name, "c": category, "e": expected, "h": heard, "r": result, "wav": wav,
            "a": f"audio/{mp3}.mp3", "l": label.get("label", ""), "n": label.get("note", "") or note,
            "d": int(is_plain_number(expected, heard, result))}

    for model in MODELS:
        for r in load_results(model):
            add("case", model, r["id"], CATEGORIES[r["category"]], r["spoken_text"], r["heard"], r["result"], r["audio"], f"{model}-{r['id']}")
    for r in load_results("human"):
        add("human", "human", r["id"], CATEGORIES[r["category"]], r["spoken_text"], r["heard"], r["result"], r["audio"],
            f"human-{r['id']}", HUMAN_NOTES[r["id"]])
    for r in load_results("repeat"):
        add("repeat", "repeat", r["id"], f"{MODELS[r['model']]}, take {r['id'][-1]}", r["input"], r["output"], r["result"], r["audio"], f"repeat-{r['id']}")
    names = {code: x["name"] for code, x in json.loads((ROOT / "languages.json").read_text(encoding="utf-8")).items()}
    for r in load_results("languages"):
        add("language", "language", r["id"], f"{names[r['language']]}, {MODELS[r['model']]}", r["text"], r["heard"], r["result"], r["audio"], f"language-{r['id']}")
        clips[f"language|{r['id']}"]["g"] = r["language"]
    for r in load_results("dubbing"):
        add("dubbing", "dubbing", r["id"], "English dub", r["input"], r["output"], r["result"], r["audio"], f"dubbing-{r['id']}",
            f"Subtitle: {r['subtitle']}")
    if (ROOT / "results" / "workaround.jsonl").exists():
        for r in load_results("workaround"):
            add("workaround", "workaround", r["id"], f"{MODELS[r['model']]}, {WAYS[r['way']].lower()}", r["text"], r["heard"], r["result"], r["audio"], f"workaround-{r['id']}")
    for r in load_results("settings-safe"):
        add("safe", "safe", r["id"], f"{MODELS[r['model']]} with the helper, run {r['run']}", r["text"], r["heard"], r["whole_result"], r["audio"], f"safe-{r['id']}")
    for r in load_results("settings-safe-languages"):
        add("safe-language", "safe-language", r["id"], f"{names[r['language']]}, with the helper", r["text"], r["heard"], r["whole_result"], r["audio"], f"safe-{r['id']}")
        clips[f"safe-language|{r['id']}"]["g"] = r["language"]
    for r in load_results("ordinary"):
        add("ordinary", "ordinary", r["id"], "Ordinary number, v4 Flash", r["text"], r["heard"], r["result"], r["audio"], f"ordinary-{r['id']}")
        h = r["helped"]
        add("ordinary", "ordinary", f"{r['id']}-helper", "Ordinary number, with the helper", r["text"], h["heard"], h["result"], h["audio"], f"ordinary-{r['id']}-helper")
    for r in load_results("ordinary-v3"):
        add("ordinary", "ordinary", f"{r['id']}-v3", "Ordinary number, v3", r["text"], r["heard"], r["result"], r["audio"], f"ordinary-{r['id']}-v3")
    for r in load_results("ordinary-three"):
        add("ordinary", "ordinary", r["id"], "Three in a row, v4 Flash", r["text"], r["heard"], r["result"], r["audio"], f"ordinary-{r['id']}")
    for r in load_results("ordinary-three-helper"):
        add("ordinary", "ordinary", f"{r['id']}-helper", "Three in a row, with the helper", r["text"], r["heard"], r["result"], r["audio"], f"ordinary-{r['id']}-helper")
    for r in load_results("ordinary-three-v3"):
        add("ordinary", "ordinary", f"{r['id']}-v3", "Three in a row, v3", r["text"], r["heard"], r["result"], r["audio"], f"ordinary-{r['id']}-v3")
    for r in load_results("reminder"):
        add("reminder", "reminder", f"{r['id']}-{r['way']}", "Payment reminder, " + ("with the helper" if r["way"] == "helper" else "v4 Flash"), r["text"], r["heard"], r["result"], r["audio"], f"reminder-{r['id']}-{r['way']}")
    return clips


def sound_wave(audio):
    """The loudest point in each of 56 slices, as 0 to 9."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         check=True, capture_output=True).stdout
    samples = array.array("h", raw)
    size = max(1, len(samples) // BARS)
    peaks = [max(map(abs, samples[i * size:(i + 1) * size:7]), default=0) for i in range(BARS)]
    top = max(peaks) or 1
    return "".join(str(round(9 * peak / top)) for peak in peaks)


def published_waves():
    """Sound waves of the published clips, read back from the public page."""
    page = PUBLIC / "index.html"
    if not page.exists():
        return {}
    data = re.search(r'<script[^>]*id="data"[^>]*>(.*?)</script>', page.read_text(encoding="utf-8"), re.S)
    return {c["a"]: c["w"] for c in json.loads(data[1])["clips"].values() if c["a"]}


def prepare_audio(clips, out):
    """Make the small MP3 files and sound waves that are missing."""
    (out / "audio").mkdir(parents=True, exist_ok=True)
    saved = PREVIEW / "waves.json"
    waves = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}
    published = published_waves()

    def prepare(clip):
        wav, mp3 = ROOT / clip.pop("wav"), out / clip["a"]
        if not wav.exists():  # a fresh copy of the project has only the published clips
            wav = PUBLIC / clip["a"]
        if not wav.exists():
            clip.update(a="", w="0" * BARS)
            return
        if wav.parent == PUBLIC / "audio" and clip["a"] in published:  # nothing to convert, so no ffmpeg and a quick start
            clip["w"] = published[clip["a"]]
            if mp3 != wav and not mp3.exists():
                shutil.copyfile(wav, mp3)
            return
        source = wav.relative_to(ROOT).as_posix()
        if source not in waves:
            waves[source] = sound_wave(wav)
        clip["w"] = waves[source]
        made_from = f"{mp3.relative_to(ROOT).as_posix()} made from"
        if mp3 != wav and (not mp3.exists() or waves.get(made_from, source) != source):  # recorded again since
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-ac", "1", "-b:a", "40k", str(mp3)], check=True)
        waves[made_from] = source

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(prepare, clips.values()))
    PREVIEW.mkdir(parents=True, exist_ok=True)
    saved.write_text(json.dumps(waves), encoding="utf-8")


def blind_result():
    rows = [r for r in load_results("blind") if r["listener"] == "listener 1"]  # the pages say "one listener"
    return {"plain": blind_test.count(rows, False), "helper": blind_test.count(rows, True),
            "numbers": [[name, blind_test.count(rows, False, number), blind_test.count(rows, True, number)]
                        for number, name in blind_test.NUMBERS.items()]}


def blind_order():
    """The 40 clips of the blind listening test. The rule was fixed before anyone listened, and it never looks at a result:
    the first two repeat recordings of each hard number on each model, and both helper recordings of the same number.
    Every four clips hold two of each, mixed by a hash of the name, so there are no long runs and the order never changes."""
    def mixed(names):
        return sorted(names, key=lambda name: hashlib.sha256(name.encode()).hexdigest())

    helped = load_results("settings-safe")
    numbers = {(r["case_id"], r["model"]) for r in helped}
    plain = [f"repeat|{r['id']}" for r in load_results("repeat") if (r["case_id"], r["model"]) in numbers and r["id"].endswith(("take2", "take3"))]
    plain, helper = mixed(plain), mixed(f"safe|{r['id']}" for r in helped)
    return [name for i in range(0, len(plain), 2) for name in mixed(plain[i:i + 2] + helper[i:i + 2])]


def quick_order():
    """The short blind test: 10 of the 40. For each number, its first plain and first helper clip from one model, taking the
    models in turn. Like the 40, it is chosen by this rule and never by a result."""
    order, chosen = blind_order(), set()
    for i, number in enumerate(blind_test.NUMBERS):
        for kind in ("repeat", "safe"):
            chosen.add(next(name for name in order if name.startswith(f"{kind}|{('flash', 'v3')[i % 2]}-{number}-")))
    return [name for name in order if name in chosen]


def page_data(out):
    clips = all_clips()
    prepare_audio(clips, out)
    repeats = {}
    for r in load_results("repeat"):
        repeats.setdefault(r["case_id"], {"s": r["input"], "flash": [], "v3": []})[r["model"]].append(f"repeat|{r['id']}")
    languages = [{"n": entry["name"], "code": code, **{m: [f"language|{m}-{code}-{kind}" for kind in VALUES] for m in MODELS}}
                 for code, entry in json.loads((ROOT / "languages.json").read_text(encoding="utf-8")).items()]
    workaround = {}
    if (ROOT / "results" / "workaround.jsonl").exists():
        for r in load_results("workaround"):
            workaround.setdefault(r["fact"], {}).setdefault(r["way"], []).append(f"workaround|{r['id']}")
    fix = {}
    for r in load_results("settings-safe"):
        fix.setdefault(r["case_id"], {"s": r["text"], "flash": [], "v3": []})[r["model"]].append(f"safe|{r['id']}")
    fix = [{**row, "before": repeats[case]} for case, row in fix.items()]
    language_names = {code: x["name"] for code, x in json.loads((ROOT / "languages.json").read_text(encoding="utf-8")).items()}
    fix_languages = {}
    for r in load_results("settings-safe-languages"):
        wrong = [g["group"] for g in r["groups"] if not g["ok"]]
        fix_languages.setdefault(language_names[r["language"]], []).append(
            {"before": f"language|flash-{r['language']}-{r['kind']}", "after": f"safe-language|{r['id']}", "ok": not wrong, "wrong": wrong})
    versions = [r for r in load_results("settings-listen") if r["case_id"] == "digits-19"]  # 4.10.2
    verbatim = {"before": sum(r["default_result"] == "pass" for r in versions),
                "after": sum(r["result"] == "pass" for r in versions), "total": len(versions)}
    products = [summarise_product(p, out) for p in PRODUCTS]
    tasks = load_results("text_tasks")
    main_tasks = {t["id"]: t for t in load_results("text_tasks_main")}
    return {"ear": second_ear.summary(), "ta": tamil_wording(out), "blind": blind_order(), "quick": quick_order(), "game": game_clips(clips), "blindResult": blind_result(), "cost": helper_cost.summary(), "speed": helper_speed.summary(), "words": number_words(), "models": MODELS, "categories": list(CATEGORIES.values()), "clips": clips, "repeats": list(repeats.values()),
            "values": list(VALUES.values()), "languages": languages, "ways": WAYS, "workaround": workaround, "cowork": [sum(row[3] for row in cowork_test.score()), len(cowork_test.score())], "pattern": long_number_pattern(), "ordinary": [[f"ordinary|{r['id']}", f"ordinary|{r['id']}-helper", f"ordinary|{r['id']}-v3"] for r in load_results("ordinary")], "three": [[f"ordinary|{r['id']}{end}" for r in load_results("ordinary-three")] for end in ("", "-v3")], "threeHelper": [f"ordinary|{r['id']}-helper" for r in load_results("ordinary-three-helper")], "fix": fix, "fixLanguages": fix_languages, "verbatim": verbatim, "issues": issues.build(), "agent": summarise_voice_agent(),
            "products": [{k: p[k] for k in ("name", "test", "good", "unit", "passed", "total", "misses")} for p in products],
            "questions": {"passed": sum(t["result"] == "pass" for t in tasks), "total": len(tasks), "mainPassed": sum(t["result"] == "pass" for t in main_tasks.values()),
                          "differ": [{**{k: t[k] for k in ("message", "question", "answer")}, "quick": [t["reply"], t["result"]],
                                      "main": [main_tasks[t["id"]]["reply"], main_tasks[t["id"]]["result"]]}
                                     for t in tasks if "fail" in (t["result"], main_tasks[t["id"]]["result"])],
                          "misses": [{k: t[k] for k in ("message", "question", "answer", "reply")} for t in tasks if t["result"] != "pass"]}}


def game_clips(clips):
    """The Play page: Bulbul clips of long numbers where a person confirmed the voice says every digit. One list for each number.
    The clips of the short blind test are left out, because the game says what the voice said."""
    import ear_set
    hidden = set(quick_order())
    names = {key.replace("|", "-", 1): key for key in clips}
    numbers = {}
    for row in ear_set.rows():
        clip = clips[names[row["clip"]]]
        number = re.search(r"[+\d][\d ]*\d", clip["e"])
        if row["voice"] != "right" or not row["source"].startswith("Bulbul") or row["category"] != "digits" or names[row["clip"]] in hidden or not safe_numbers.LONG_NUMBER.search(clip["e"]):
            continue
        given, wrote = (re.sub(r"\D", "", clip[side]) for side in "eh")
        if (given == wrote) == (clip["r"] == "pass"):  # what the page shows must agree with our score
            numbers.setdefault(number[0], []).append(names[row["clip"]])
    return list(numbers.values())


def number_words():
    """The word lists that numbers.js needs, taken from normaliser.py so there is only one copy."""
    return {"numbers": {word: float(value) for word, value in normaliser.NUMBER_WORDS.items()}, "sizes": normaliser.MULTIPLIERS,
            "variants": normaliser.VARIANTS, "loans": normaliser.LOANWORDS, "months": [names[0] for names in normaliser.MONTHS]}


def long_number_pattern():
    """Every long number spoken without the helper: [right, total] for ordinary ones, exactly three repeats, and more."""
    rows = [(r["text"], r["result"]) for name in ("ordinary", "ordinary-v3") for r in load_results(name)] + [(r["input"], r["result"]) for r in load_results("repeat")]
    rows += [(r["spoken_text"], r["result"]) for model in MODELS for r in load_results(model) if r["category"] == "digits"]
    rows += [(r["text"], r["result"]) for r in load_results("languages") if r["kind"] in ("account", "reference", "registration")]
    groups = {"repeated": [0, 0], "ordinary": [0, 0]}
    for text, result in rows:
        if safe_numbers.LONG_NUMBER.search(text):
            group = groups["repeated" if safe_numbers.needs_care(text) else "ordinary"]
            group[0] += result == "pass"
            group[1] += 1
    three = load_results("ordinary-three") + load_results("ordinary-three-v3")
    return {**groups, "three": [sum(r["result"] == "pass" for r in three), len(three)]}


def tamil_wording(out):
    """tamil.json has the lines built in code, tamil_pages.json the rest of each page. A draft in private/ shows only in the preview."""
    wording = {}
    for name in ("tamil_pages.json", "tamil.json"):
        draft = ROOT / "private" / name
        path = draft if out != PUBLIC and draft.exists() else ROOT / name
        wording |= json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return wording or None


def claims():
    """The claims from recount.js, to show before the visitor has counted."""
    found = re.findall(r'^    \["(.+?)", \[(\d+), (\d+)\], .*, "([\w/.-]+)", (true|false)\],$', (ROOT / "recount.js").read_text(encoding="utf-8"), re.M)
    return json.dumps([{"claim": name, "ours": [int(a), int(b)], "file": file, "scored": scored == "true"} for name, a, b, file, scored in found], ensure_ascii=False)


def page(out):
    """The whole app as one HTML page."""
    text = (ROOT / "app_template.html").read_text(encoding="utf-8")
    for mark, name in (("__NUMBERS__", "numbers.js"), ("__RECOUNT__", "recount.js"), ("__SECOND_EAR__", "second_ear.js"), ("__CHARACTERS__", "characters.js")):
        text = text.replace(mark, (ROOT / name).read_text(encoding="utf-8"))
    return text.replace("__CLAIMS__", claims()).replace("__DATA__", json.dumps(page_data(out), ensure_ascii=False).replace("</", "<\\/"))


def build(out):
    (out / "index.html").write_text(page(out), encoding="utf-8")
    if out != PUBLIC:  # the ten digit sounds, made by digit_sounds.py
        for sound in (PUBLIC / "audio").glob("digit-*.mp3"):
            shutil.copy(sound, out / "audio")
    return out / "index.html"


if __name__ == "__main__":
    print(build(PUBLIC if "--publish" in sys.argv else PREVIEW))
