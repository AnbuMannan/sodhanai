"""Checks for the normaliser. Run: python test_normaliser.py"""
import sys

from normaliser import judge, normalise

sys.stdout.reconfigure(encoding="utf-8")

# (heard text, accepted answer, expected result)
EXAMPLES = [
    # Same amount, written differently
    ("ஐநூறு ரூபாய்", "500", "pass"),
    ("விலை ₹15,499 மட்டும்", "15499", "pass"),
    ("பதினைந்தாயிரத்து நானூற்று தொண்ணூற்றொன்பது ரூபாய்", "15499", "pass"),
    ("இருபத்தைந்து லட்சத்து ஐம்பதாயிரம்", "₹25,50,000", "pass"),
    ("25 லட்சத்து 50 ஆயிரம் ரூபாய்", "₹25,50,000", "pass"),
    ("3.75 கோடி ரூபாய்", "₹3,75,00,000", "pass"),
    ("ஒரு லட்சம் ரூபாய்", "₹1,00,000", "pass"),
    ("இரண்டரை லட்சம்", "₹2,50,000", "pass"),
    ("two lakh fifty thousand", "₹2,50,000", "pass"),
    ("₹42.50", "42.5", "pass"),
    ("௫௦௦ ரூபாய்", "500", "pass"),
    # Dates and times
    ("கூட்டம் 15/3/2026 அன்று", "15 மார்ச் 2026", "pass"),
    ("மார்ச் 15ஆம் தேதி 2026", "மார்ச் 15 2026", "pass"),
    ("march 15, 2026", "மார்ச் 15 2026", "pass"),
    ("இரண்டாயிரத்து இருபத்தாறு", "2026", "pass"),
    ("காலை 6.45 மணிக்கு", "6:45", "pass"),
    ("இரவு 09:30 மணிக்கு", "9:30", "pass"),
    # Digits
    ("ஒன்று பூஜ்யம் நான்கு எட்டு இரண்டு", "10482", "pass"),
    ("எண் 10482 75936", "1048275936", "pass"),
    ("எண் TN-4821", "TN4821", "pass"),
    ("டோக்கன் 000417", "000417", "pass"),
    # Spacing and punctuation
    ("கற்க, கசடறக் கற்பவை!", "கற்க கசடற க் கற்பவை", "pass"),
    ("நான் ஆஃபீஸுக்கு லேட்டா வருவேன்", "நான் ஆபீஸுக்கு லேட்டா வருவேன்", "pass"),
    ("ப்ராஜெக்ட் டெட்லைன் நாளைக்கு", "Project deadline நாளைக்கு", "pass"),
    ("பல்க்கா வாங்குறேன்", "bulk-ஆ வாங்குறேன்", "pass"),
    # Fractions, big amounts and other date styles
    ("ஒன்றேகால் லட்சம்", "₹1,25,000", "pass"),
    ("மூன்றே முக்கால் கோடி", "₹3.75 கோடி", "pass"),
    ("ஒரு கோடியே இருபத்து மூன்று லட்சத்து நாற்பத்தைந்தாயிரத்து அறுநூற்று எழுபத்தெட்டு", "₹1,23,45,678", "pass"),
    ("ஏழு லட்சத்து ஏழாயிரத்து எழுபது", "₹7,07,070", "pass"),
    ("ஒன்றேகால் லட்சம்", "₹1,75,000", "fail"),
    ("2026-12-05", "5 டிசம்பர் 2026", "pass"),
    ("15 Aug 2026", "15 ஆகஸ்ட் 2026", "pass"),
    # Same sound, different spelling
    ("கற்க கசடரக் கற்பவை", "கற்க கசடறக் கற்பவை", "alike"),
    ("நன்னயஞ் செய்து", "னன்னயஞ் செய்து", "alike"),
    ("அதற்கு தக", "அதற்குத் தக", "alike"),
    # Real mistakes must still fail
    ("பல்லி", "பள்ளி", "fail"),
    ("வாளை", "வாழை", "fail"),
    ("கன்", "கண்", "fail"),
    ("கற்றார்", "கர்ரார்", "fail"),
    ("₹1,500", "500", "fail"),
    ("₹5,000", "₹50,000", "fail"),
    ("15 லட்சம்", "5 லட்சம்", "fail"),
    ("12.5", "2.5", "fail"),
    ("டோக்கன் 417", "000417", "fail"),
    ("16/03/2026", "15 மார்ச் 2026", "fail"),
    ("6:40 மணி", "6:45", "fail"),
    ("தூத்துக்குடி", "தூத்துகுடி", "fail"),
]

failed = 0
for heard, answer, expected in EXAMPLES:
    result = judge(heard, [answer])
    failed += result != expected
    print(f"{'ok ' if result == expected else 'BAD'} {result:5}  {normalise(heard)}  |  {normalise(answer)}")
print(f"\n{len(EXAMPLES) - failed} of {len(EXAMPLES)} correct")
sys.exit(bool(failed))
