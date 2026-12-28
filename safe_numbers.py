"""Speak a sentence so that long numbers come out right, using what Sodhanai found.

    python safe_numbers.py "கணக்கு எண் 1111 2222 3333 4444."
    python safe_numbers.py "खाता नंबर 1111 2222 3333 4444।" hi-IN

To use it in your own project:

    pip install https://anbumannan.github.io/sodhanai/sodhanai-0.1.1-py3-none-any.whl

1. Write ¾, AM, PM and + in Tamil words, because Bulbul skips some signs. Tamil only.
2. Speak a long number in groups of up to four digits, each as its own clip, four at the same time.
3. Check every group with Saaras, and record it again if it is wrong.
4. Join the clips. If a group never passes, say so instead of hiding it.
"""
import hashlib
import re
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

from normaliser import ascii_digits, normalise
from sarvam_api import FILES, FLASH_VOICES, speak, transcribe

SIGNS = {"¼": "கால்", "½": "அரை", "¾": "முக்கால்"}
# 7 digits or more, written together or with spaces or hyphens. Not an amount, a date such as 28-12-2026 or years such as 2026-2027
DATE = r"(?:\d{1,2}-\d{1,2}-\d{4}|\d{4}-\d{1,2}-\d{1,2}|(?:19|20)\d\d-(?:19|20)\d\d)(?![\d-])"
LONG_NUMBER = re.compile(rf"(?<!\d)(?<!\d[.,:/-])(?<!\s-)(?<!^-)(?!{DATE})\d(?:(?: (?!{DATE})|-)?\d){{6,}}(?!\d|[.,:/-]\d)")
TRIES = 4
PAUSE = 0.2  # seconds between groups
WORKERS = 4  # groups spoken and checked at the same time


def _time_in_tamil(match):
    hour, minute, half = int(match[1]), match[2], match[3].upper()
    if half == "AM":
        part = "இரவு" if hour == 12 else "அதிகாலை" if hour < 4 else "காலை"
    else:
        part = "மதியம்" if hour in (12, 1, 2, 3) else "மாலை" if hour < 7 else "இரவு"
    return f"{part} {hour}:{minute}"


def rewrite(text):
    """Replace the signs Bulbul skips. 3¾ is left alone, because it is spoken correctly.

    A sentence in English letters gets "plus" for + and no Tamil words."""
    if re.search(r"[A-Za-z]", text) and not re.search(r"[\u0B80-\u0BFF]", text):
        return re.sub(r"\+(?=\d)", "plus ", text)
    text = re.sub(r"\+(?=\d)", "பிளஸ் ", text)
    text = re.sub(r"(?<!\d)[¼½¾]", lambda m: SIGNS[m[0]], text)
    return re.sub(r"\b(\d{1,2}):(\d\d) ?(AM|PM)\b", _time_in_tamil, text, flags=re.I)


def needs_care(text):
    """True if the text has a long number with a digit three or more times in a row, or with only two different digits.

    In our saved results without the helper, 60 of 62 other long numbers came back right. With exactly three in a row
    it was 18 of 20, and with longer repeats 41 of 110.
    """
    numbers = (re.sub(r"\D", "", ascii_digits(n)) for n in LONG_NUMBER.findall(text))
    return any(re.search(r"(\d)\1\1", n) or len(set(n)) <= 2 for n in numbers)


def digit_groups(number):
    """'1111-2222' -> ['1111', '2222'], '7777777' -> ['777', '7777'] and '99999 99999' -> ['9999', '999', '999']

    Groups of two to four digits stay as written. Longer ones, and single digits, are joined and split evenly."""
    parts = []
    for part in re.split("[ -]", number):
        keep = 2 <= len(part) <= 4
        if parts and not keep and not parts[-1][1]:
            parts[-1][0] += part
        else:
            parts.append([part, keep])
    groups = []
    for part, _ in parts:
        while len(part) > 4:
            size = 3 if len(part) == 9 else 4 if len(part) >= 8 else len(part) // 2
            groups.append(part[:size])
            part = part[size:]
        groups.append(part)
    return groups


def split_text(text):
    """Yield (piece, is_number) in speaking order."""
    end = 0
    for match in LONG_NUMBER.finditer(text):
        yield text[end:match.start()], False
        for group in digit_groups(ascii_digits(match[0])):
            yield group, True
        end = match.end()
    yield text[end:], False


def digits_heard(audio, model, language):
    """Tamil number words are read by our checker. Other languages use the digits Saaras writes."""
    if language == "ta-IN":
        return normalise(transcribe(audio, model, mode="verbatim")).replace(" ", "")
    return re.sub(r"\D", "", ascii_digits(transcribe(audio, model, language=language)))


def voice_for(model, language):
    """The voice our language test uses. None means the default Tamil voice."""
    if language == "ta-IN" or model != "flash":
        return None
    if language not in FLASH_VOICES:
        raise ValueError(f"Choose one of these languages: {', '.join(FLASH_VOICES)}")
    return FLASH_VOICES[language]


def speak_group(group, model, first_take, language="ta-IN"):
    """Record one group until Saaras hears exactly these digits. Returns (audio, tries, ok)."""
    for number in range(TRIES):
        audio = speak(" ".join(group), model, preprocess=True, take=first_take + number, language=language,
                      speaker=voice_for(model, language))
        if digits_heard(audio, model, language) == group:
            return audio, number + 1, True
    return audio, TRIES, False


def join(clips, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        for i, clip in enumerate(clips):
            with wave.open(str(clip)) as audio:
                if i == 0:
                    out.setparams(audio.getparams())
                else:
                    out.writeframes(bytes(int(PAUSE * audio.getframerate()) * audio.getsampwidth() * audio.getnchannels()))
                out.writeframes(audio.readframes(audio.getnframes()))


def speak_safely(text, model="flash", first_take=31, language="ta-IN", workers=WORKERS):
    """Returns the joined audio, and what happened to each group. The groups are made at the same time."""
    pieces = [(piece.strip(), is_number) for piece, is_number in split_text(rewrite(text) if language == "ta-IN" else text)
              if is_number or re.search(r"\w", piece)]

    def make(item):
        piece, is_number = item
        if is_number:
            return speak_group(piece, model, first_take, language)
        return speak(piece, model, preprocess=True, take=first_take, language=language, speaker=voice_for(model, language)), 1, True

    different = list(dict.fromkeys(pieces))  # 0000 0000 needs only one recording
    with ThreadPoolExecutor(workers) as pool:
        made = dict(zip(different, pool.map(make, different)))
    clips = [made[item][0] for item in pieces]
    groups = [{"group": item[0], "tries": made[item][1], "ok": made[item][2]} for item in pieces if item[1]]
    key = f"{model}|{text}|{first_take}" + ("" if language == "ta-IN" else f"|{language}")
    name = hashlib.sha256(key.encode()).hexdigest()[:20]
    path = FILES / "cache" / "safe" / f"{name}.wav"
    join(clips, path)
    return path, groups


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    audio_path, checked = speak_safely(sys.argv[1], language=sys.argv[2] if len(sys.argv) > 2 else "ta-IN")
    for g in checked:
        print(f"{'OK   ' if g['ok'] else 'WRONG'} {g['group']}  ({g['tries']} tries)")
    print(f"Saved: {audio_path}")
    if not all(g["ok"] for g in checked):
        sys.exit("Do not use this clip: at least one group is still wrong.")


if __name__ == "__main__":
    main()
