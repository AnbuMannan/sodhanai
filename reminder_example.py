"""An example: payment reminders in Tamil, spoken as usual and with the number helper. The customers are made up.

    python reminder_example.py         shows the reminders and the most they can cost
    python reminder_example.py --go    makes the clips, and has Saaras write down each one

Each reminder is spoken once each way, and the first recording is kept, right or wrong.
"""
import json
import sys

from own_test import compare, helper_cost
from safe_numbers import needs_care, speak_safely
from sarvam_api import FILES, ROOT, STT_PRICE_PER_MINUTE, TTS_PRICE_PER_1000_CHARS, speak, transcribe

sys.stdout.reconfigure(encoding="utf-8")

CUSTOMERS = [
    {"id": "loan", "what": "கடன் கணக்கு எண்", "number": "1111 2222 3333 4444", "amount": "₹2,350", "due": "15/01/2027"},
    {"id": "electricity", "what": "மின் இணைப்பு எண்", "number": "3000 0005 1188", "amount": "₹1,480", "due": "10/01/2027"},
    {"id": "order", "what": "ஆர்டர் எண்", "number": "45556660", "amount": "₹699", "due": "05/01/2027"},
]


def reminder(customer):
    return "வணக்கம். உங்கள் {what} {number}. கட்டணம் {amount}. கடைசி தேதி {due}.".format(**customer)


def main():
    texts = {c["id"]: reminder(c) for c in CUSTOMERS}
    plain = sum(len(t) * TTS_PRICE_PER_1000_CHARS["flash"] / 1000 + 15 / 60 * STT_PRICE_PER_MINUTE for t in texts.values())
    most = plain + sum(helper_cost(t, "flash") for t in texts.values())
    print("\n".join(texts.values()), f"\nAt most ₹{most:.2f} if every group needs all its tries. Saved clips are free.")
    if "--go" not in sys.argv:
        return
    rows = []
    for key, text in texts.items():
        for way in ("plain", "helper"):
            if way == "helper" and needs_care(text):
                audio, groups = speak_safely(text)
            else:
                audio, groups = speak(text, "flash", preprocess=True), []
            heard = transcribe(audio, "flash")
            rows.append({"id": key, "way": way, "text": text, "heard": heard, "result": compare(text, heard),
                         "groups": groups, "audio": audio.resolve().relative_to(FILES.resolve()).as_posix()})
            print(f"{rows[-1]['result']}  {key}, {way}: {heard}")
    (ROOT / "results" / "reminder.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
