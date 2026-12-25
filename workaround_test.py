"""Does writing a number differently help? The same facts as signs, spaced out, and in words.

    python workaround_test.py           shows the plan and cost
    python workaround_test.py --try     runs five clips
    python workaround_test.py --go      runs everything
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from normaliser import judge
from sarvam_api import (ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, ApiError, is_spoken, speak,
                        transcribe)

sys.stdout.reconfigure(encoding="utf-8")

ZERO, ONE, TWO, THREE, FOUR, SEVEN = "பூஜ்யம்", "ஒன்று", "இரண்டு", "மூன்று", "நான்கு", "ஏழு"
WORKERS = 4
SECONDS_PER_CLIP = 7  # for the estimate only
TAKES = (11, 12, 13)  # fresh recordings, apart from the ones other tests use


def words(*groups):
    return ", ".join(" ".join([word] * count) for word, count in groups)


# fact: (accepted answers, {way of writing: sentence})
FACTS = {
    "7777777": (["7777777"], {
        "digits": "பதிவு எண் 7777777.",
        "spaced": "பதிவு எண் 7 7 7 7 7 7 7.",
        "words": f"பதிவு எண் {words((SEVEN, 7))}."}),
    "1111 2222 3333 4444": (["1111222233334444"], {
        "digits": "கணக்கு எண் 1111 2222 3333 4444.",
        "spaced": "கணக்கு எண் 1 1 1 1, 2 2 2 2, 3 3 3 3, 4 4 4 4.",
        "words": f"கணக்கு எண் {words((ONE, 4), (TWO, 4), (THREE, 4), (FOUR, 4))}."}),
    "1000 0000 0001": (["100000000001"], {
        "digits": "குறிப்பு எண் 1000 0000 0001.",
        "spaced": "குறிப்பு எண் 1 0 0 0, 0 0 0 0, 0 0 0 1.",
        "words": f"குறிப்பு எண் {ONE} {words((ZERO, 3))}, {words((ZERO, 4))}, {words((ZERO, 3))} {ONE}."}),
    "¾": (["3/4", "முக்கால்", "0.75"], {
        "digits": "நிலத்தில் ¾ பங்கு அவருக்குச் சொந்தம்.",
        "words": "நிலத்தில் முக்கால் பங்கு அவருக்குச் சொந்தம்."}),
    "10:50 AM, 1:20 PM": (["10:50 AM முதல் 1:20 PM", "காலை 10:50 முதல் மதியம் 1:20",
                            "காலை 10 மணி 50 நிமிடம் முதல் மதியம் 1 மணி 20 நிமிடம்",
                            "காலை 10:50 நிமிடம் முதல் மதியம் 1:20 நிமிடம்"], {
        "digits": "கூட்டம் 10:50 AM முதல் 1:20 PM வரை.",
        "words": "கூட்டம் காலை 10:50 முதல் மதியம் 1:20 வரை."}),
}


def all_items():
    return [{"id": f"{model}-{number}-{way}-take{take}", "fact": fact, "way": way, "model": model, "take": take,
             "text": text, "accepted_answers": accepted}
            for model in ("flash", "v3")
            for number, (fact, (accepted, ways)) in enumerate(FACTS.items(), 1)
            for way, text in ways.items() for take in TAKES]


def new_items(items):
    return [i for i in items if not is_spoken(i["text"], i["model"], True, i["take"])]


def cost_of(items):
    speaking = sum(len(i["text"]) * TTS_PRICE_PER_1000_CHARS[i["model"]] / 1000 for i in items)
    return speaking + len(items) * SECONDS_PER_CLIP * STT_PRICE_PER_MINUTE / 60


def run(item):
    try:
        audio = speak(item["text"], item["model"], preprocess=True, take=item["take"])
        heard = transcribe(audio, item["model"])
    except ApiError as error:
        return {**item, "result": "error", "heard": str(error)}
    return {**item, "heard": heard, "audio": audio.relative_to(ROOT).as_posix(),
            "result": judge(heard, item["accepted_answers"])}


def main():
    items = all_items()
    if "--try" in sys.argv:
        items = items[::len(items) // 5][:5]
    new = new_items(items)
    print(f"{len(items)} clips, {len(items) - len(new)} already saved, up to {2 * len(new)} API calls, "
          f"about ₹{cost_of(new):.2f} before GST")
    if "--go" not in sys.argv and "--try" not in sys.argv:
        return
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(run, items))
    for r in results:
        print(f"{r['result'].upper()} {r['id']}: {r['text']} | {r['heard']}")
    if any(r["result"] == "error" for r in results):
        sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
    if "--go" in sys.argv:
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / "workaround.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
