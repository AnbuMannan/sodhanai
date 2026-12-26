"""Make two Tamil texts comparable, so only real mistakes count as failures.

Examples that must become equal:
    ஐநூறு             -> 500
    ₹5,00,000         -> 500000
    ஐந்து லட்சம்        -> 500000
    15/03/2026        -> 15 மார்ச் 2026
"""
import re
import unicodedata
from decimal import Decimal

# ---------- Number words ----------

UNITS = {
    1: ["ஒன்று", "ஒண்ணு", "one"],
    2: ["இரண்டு", "ரெண்டு", "two"],
    3: ["மூன்று", "மூணு", "three"],
    4: ["நான்கு", "நாலு", "four"],
    5: ["ஐந்து", "அஞ்சு", "five"],
    6: ["ஆறு", "six"],
    7: ["ஏழு", "seven"],
    8: ["எட்டு", "eight"],
    9: ["ஒன்பது", "nine"],
}
TEENS = {
    10: ["பத்து", "ten"],
    11: ["பதினொன்று", "பதினொன்னு", "eleven"],
    12: ["பன்னிரண்டு", "பன்னிரெண்டு", "twelve"],
    13: ["பதிமூன்று", "பதிமூணு", "thirteen"],
    14: ["பதினான்கு", "பதினாலு", "fourteen"],
    15: ["பதினைந்து", "பதினஞ்சு", "fifteen"],
    16: ["பதினாறு", "sixteen"],
    17: ["பதினேழு", "seventeen"],
    18: ["பதினெட்டு", "eighteen"],
    19: ["பத்தொன்பது", "nineteen"],
}
# value: (plain word, stem used when another number follows, English)
TENS = {
    20: ("இருபது", "இருபத்த", "twenty"),
    30: ("முப்பது", "முப்பத்த", "thirty"),
    40: ("நாற்பது", "நாற்பத்த", "forty"),
    50: ("ஐம்பது", "ஐம்பத்த", "fifty"),
    60: ("அறுபது", "அறுபத்த", "sixty"),
    70: ("எழுபது", "எழுபத்த", "seventy"),
    80: ("எண்பது", "எண்பத்த", "eighty"),
    90: ("தொண்ணூறு", "தொண்ணூற்ற", "ninety"),
}
# Endings that join to a tens stem: இருபத்த + ைந்து = இருபத்தைந்து
JOINED_UNITS = {
    1: ["ொன்று", "ொண்ணு"],
    2: ["ிரண்டு", "ிரெண்டு"],
    3: ["ுமூன்று", "ிமூன்று", "ிமூணு"],
    4: ["ுநான்கு", "ிநான்கு", "ிநாலு"],
    5: ["ைந்து", "ஞ்சு"],
    6: ["ாறு"],
    7: ["ேழு"],
    8: ["ெட்டு"],
    9: ["ொன்பது"],
}
HUNDREDS = {
    100: ["நூறு"],
    200: ["இருநூறு", "இரண்டுநூறு"],
    300: ["முந்நூறு", "முன்னூறு"],
    400: ["நானூறு"],
    500: ["ஐநூறு", "ஐந்நூறு"],
    600: ["அறுநூறு"],
    700: ["எழுநூறு"],
    800: ["எண்ணூறு", "எண்நூறு"],
}


def _build_number_words():
    words = {w: 0 for w in ("பூஜ்யம்", "பூஜ்ஜியம்", "பூஜியம்", "பூஜ்ஜ்ஜியம்", "சைபர்", "zero")}
    for table in (UNITS, TEENS):
        for value, names in table.items():
            words.update({name: value for name in names})
    for value, (plain, stem, english) in TENS.items():
        words.update({plain: value, stem + "ு": value, stem + "ி": value, english: value})
        for unit, endings in JOINED_UNITS.items():
            words.update({stem + ending: value + unit for ending in endings})

    # Words ending in ு join with "thousand" and "half":
    # பத்து -> பத்தாயிரம் (10,000), இரண்டு -> இரண்டரை (2.5)
    for word, value in list(words.items()):
        if value and word.endswith("ு"):
            for ending in ("ாயிரம்", "ாயிரத்து", "ாயிரத்தி"):
                words[word[:-1] + ending] = value * 1000
            words[word[:-1] + "ரை"] = value + Decimal("0.5")          # ஒன்றரை
            words[word[:-1] + "ேகால்"] = value + Decimal("0.25")       # ஒன்றேகால்
            words[word[:-1] + "ேமுக்கால்"] = value + Decimal("0.75")    # ஒன்றேமுக்கால்
    words.update({"மூவாயிரம்": 3000, "ஐயாயிரம்": 5000, "ஐயாயிரத்து": 5000, "அரை": Decimal("0.5"),
                  "முக்கால்": Decimal("0.75")})

    for value, names in HUNDREDS.items():
        for name in names:
            stem = name[: -len("று")]
            words.update({name: value, stem + "ற்று": value, stem + "ற்றி": value, stem + "த்தி": value})
    words.update({"தொள்ளாயிரம்": 900, "தொள்ளாயிரத்து": 900, "தொள்ளாயிரத்தி": 900})
    return words


NUMBER_WORDS = _build_number_words()

MULTIPLIERS = {
    "hundred": 100,
    "ஆயிரம்": 1000, "ஆயிரத்து": 1000, "ஆயிரத்தி": 1000, "thousand": 1000,
    "லட்சம்": 10**5, "லட்சத்து": 10**5, "லட்சத்தி": 10**5, "லட்ச": 10**5,
    "lakh": 10**5, "lakhs": 10**5,
    "கோடி": 10**7, "கோடியே": 10**7, "crore": 10**7, "crores": 10**7,
}

# ---------- Dates and spelling variants ----------

MONTHS = [
    ["ஜனவரி", "january"], ["பிப்ரவரி", "பெப்ரவரி", "february"], ["மார்ச்", "march"],
    ["ஏப்ரல்", "april"], ["மே", "may"], ["ஜூன்", "june"], ["ஜூலை", "july"],
    ["ஆகஸ்ட்", "ஆகஸ்டு", "august"], ["செப்டம்பர்", "september"],
    ["அக்டோபர்", "october"], ["நவம்பர்", "november"], ["டிசம்பர்", "december"],
]
VARIANTS = {name: names[0] for names in MONTHS for name in names}
VARIANTS.update({name[:3]: names[0] for names in MONTHS for name in names if name.isascii()})
VARIANTS.update({
    "sept": "செப்டம்பர்", "இலட்சம்": "லட்சம்", "இலட்சத்து": "லட்சத்து",
    "ருபீஸ்": "ரூபாய்", "ரூபீஸ்": "ரூபாய்", "ருபீசி": "ரூபாய்", "ரூபீசி": "ரூபாய்", "rupees": "ரூபாய்", "rs": "ரூபாய்",
    "பைசே": "பைசா", "paise": "பைசா", "percent": "சதவீதம்", "சதவிகிதம்": "சதவீதம்",
})

# English words that Saaras may write in Tamil letters. ஃப is already ப here.
# A word ending in ா carries the Tamil ending ஆ: லேட்டா = late-ஆ.
LOANWORDS = {
    "லேட்டா": "late ஆ", "லேட்": "late", "ஆபீஸுக்கு": "office க்கு", "ஆபிஸுக்கு": "office க்கு",
    "ஆபீஸ்": "office", "ஆபிஸ்": "office", "பஸ்": "bus", "மீட்டிங்": "meeting", "கேன்சல்": "cancel",
    "டிராபிக்": "traffic", "ட்ராபிக்": "traffic", "வெயிட்": "wait", "ஈவினிங்": "evening",
    "ஈவ்னிங்": "evening", "ப்ரீயா": "free ஆ", "பிரீயா": "free ஆ", "கால் பண்ணு": "call பண்ணு",
    "ஆட்டோக்காரன்": "auto காரன்", "மொபைல்": "mobile", "சார்ஜர்": "charger", "சார்ஜ்": "charge", "ஆட்டோ": "auto",
    "ஓவரா": "over ஆ", "ஸ்டேஷன்": "station", "ப்ராஜெக்ட்": "project", "புராஜெக்ட்": "project",
    "ப்ராஜக்ட்": "project", "டெட்லைன்": "deadline", "கோட்": "code", "நம்பருக்கு": "number க்கு",
    "நம்பர்": "number", "ஓடிபி": "otp", "பாஸ்வேர்டு": "password", "பாஸ்வேர்ட்": "password",
    "ரீசெட்": "reset", "லிங்க்": "link", "ரேட்": "rate", "பல்க்கா": "bulk ஆ", "பல்கா": "bulk ஆ",
    "வீக்கெண்ட்": "weekend", "வீக்எண்ட்": "weekend", "டிரைவ்": "drive", "ட்ரைவ்": "drive",
    "இசிஆர்": "ecr", "ஈசிஆர்": "ecr",
}

YEAR_FIRST_DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
DATE = re.compile(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)")
CLOCK = re.compile(r"(?<!\d)(\d{1,2})[.:](\d{2})(?=\s*மணி)")


def _date_to_words(match):
    day, month, year = (int(part) for part in match.groups())
    if not 1 <= month <= 12:
        return match.group(0)
    return f" {day} {MONTHS[month - 1][0]} {year} "


def _clean(text):
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub("[\u200b-\u200f\ufeff]", "", text)          # invisible characters
    text = "".join(str(ord(c) - 0x0BE6) if "௦" <= c <= "௯" else c for c in text)
    text = text.replace("ஶ்ரீ", "ஸ்ரீ").replace("ஃப", "ப")       # ஆஃபீஸ் = ஆபீஸ்
    for sign, part in (("¼", ".25"), ("½", ".5"), ("¾", ".75")):
        text = re.sub(rf"(?<=\d){sign}", part, text)                  # 3¾ -> 3.75
    text = text.replace("½", "1/2").replace("¼", "1/4").replace("¾", "3/4")
    text = re.sub(r"ே (கால்|முக்கால்)(?=\s|$)", r"ே\1", text)        # ஒன்றே கால் -> ஒன்றேகால்
    text = YEAR_FIRST_DATE.sub(r"\3/\2/\1", text)
    text = DATE.sub(_date_to_words, text)
    text = CLOCK.sub(lambda m: f"{int(m[1])}:{m[2]}", text)    # 09.30 மணி -> 9:30 மணி
    text = re.sub(r"(?<![\d:.])0(?=\d:\d\d)", "", text)         # 09:30 -> 9:30
    for tamil in sorted(LOANWORDS, key=len, reverse=True):
        text = text.replace(tamil, LOANWORDS[tamil])
    text = re.sub(r"(?<=\d),(?=\d)", "", text)                 # 5,00,000 -> 500000
    text = re.sub(r"(?<=\d)\s*-?\s*(ஆம்|ம்)\s+தேதி", " ", text)  # 15ஆம் தேதி -> 15
    text = re.sub(r"(?<!\d)[.:]|[.:](?!\d)", " ", text)        # keep 42.5 and 6:45
    text = re.sub(r"[^\w\s.:\u0B80-\u0BFF]|_", " ", text)
    text = re.sub(r"(?<=\d)(?=[^\W\d]|[\u0B80-\u0BFF])", " ", text)   # tn4821 -> tn 4821
    text = re.sub(r"(?<=[^\W\d]|[\u0B80-\u0BFF])(?=\d)", " ", text)
    return [VARIANTS.get(word, word) for word in text.split() if word != "மாதம்"]


def _plain(number):
    text = format(Decimal(number), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _numbers_to_digits(words):
    """Turn runs of number words into digits. Digits read one by one stay separate."""
    out = []
    total, current, last_multiplier, literal = 0, None, None, None

    def flush():
        nonlocal total, current, last_multiplier, literal
        if literal is not None and last_multiplier is None:
            # Keep leading zeros, but make 42.50 equal 42.5
            out.append(literal.rstrip("0").rstrip(".") if "." in literal else literal)
        elif current is not None or last_multiplier is not None:
            out.append(_plain(total + (current or 0)))
        total, current, last_multiplier, literal = 0, None, None, None

    for i, word in enumerate(words):
        following = words[i + 1] if i + 1 < len(words) else ""
        if word in MULTIPLIERS:
            size = MULTIPLIERS[word]
            if size == 100:
                current = (current or 1) * 100
            else:
                if last_multiplier is not None and size >= last_multiplier:
                    flush()
                total += (1 if current is None else current) * size
                current, last_multiplier = None, size
            literal = None
        elif re.fullmatch(r"\d+(\.\d+)?", word):
            if current is not None:
                flush()
            current, literal = Decimal(word), word
        elif word in NUMBER_WORDS or (word == "ஒரு" and following in MULTIPLIERS):
            value = NUMBER_WORDS.get(word, 1)
            if (literal is None and current in TENS and 1000 <= value < 10000 and value % 1000 == 0):
                current = (current + value // 1000) * 1000      # நாற்பத்து ஐந்தாயிரம் = 45,000
                continue
            adds_on = current is not None and literal is None and current > 0 and value > 0 and (
                (current % 100 == 0 and value < 100) or (current % 10 == 0 and value < 10)
                or (current % 1000 == 0 and value < 1000)
            )
            if current is not None and not adds_on:
                flush()
            current = value if current is None else current + value
        else:
            flush()
            out.append(word)
    flush()
    return out


def ascii_digits(text):
    """Turn १२३ or ௧௨௩ into 123."""
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def normalise(text):
    """Readable normalised text, with single spaces."""
    text = " ".join(_numbers_to_digits(_clean(text)))
    return re.sub(r"(?<=\d) பாயிண்ட் (?=\d)", ".", text)      # 4 பாயிண்ட் 1 0 -> 4.1 0


def _contains(heard, answer):
    """True if the answer appears in the heard text. Spacing does not matter,
    but 500 must not match inside 1500."""
    heard, answer = heard.replace(" ", ""), answer.replace(" ", "")
    if not answer:
        return False
    before = r"(?<!\d)(?<!\d\.)" if answer[0].isdigit() else ""
    after = r"(?!\d|[.:]\d)" if answer[-1].isdigit() else ""
    return re.search(before + re.escape(answer) + after, heard) is not None


def _same_sound(text):
    """Merge spellings that sound alike in everyday Tamil.

    Only these: ற = ர, ந = ன, the optional linking consonant between words
    (கசடறக் கற்பவை = கசடற கற்பவை), and a final ம் that changes before the next
    word (எல்லாந் தலை = எல்லாம் தலை). Letters with clearly different sounds,
    such as ல/ள/ழ and ன/ண, are never merged.
    """
    text = re.sub("([கசதப])் (?=\\1)", " ", text)
    text = re.sub("ங்(?= க)|ஞ்(?= ச)|ந்(?= த)", "ம்", text)
    text = re.sub("(?<!ற்)ற(?!்)", "ர", text)      # ற்ற and ற் have their own sound
    return text.replace("ந", "ன")


def judge(heard, accepted_answers):
    """Return "pass", "alike" (sounds the same, spelled differently) or "fail"."""
    heard = normalise(heard)
    answers = [normalise(answer) for answer in accepted_answers]
    if any(_contains(heard, answer) for answer in answers):
        return "pass"
    if any(_contains(_same_sound(heard), _same_sound(answer)) for answer in answers):
        return "alike"
    return "fail"
