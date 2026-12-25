"""Checks for the normaliser. Run: python test_normaliser.py"""
import sys

from normaliser import check, normalise

sys.stdout.reconfigure(encoding="utf-8")

# (heard text, accepted answer, should it pass?)
EXAMPLES = [
    # Same amount, written differently
    ("ஐநூறு ரூபாய்", "500", True),
    ("விலை ₹15,499 மட்டும்", "15499", True),
    ("பதினைந்தாயிரத்து நானூற்று தொண்ணூற்றொன்பது ரூபாய்", "15499", True),
    ("இருபத்தைந்து லட்சத்து ஐம்பதாயிரம்", "₹25,50,000", True),
    ("25 லட்சத்து 50 ஆயிரம் ரூபாய்", "₹25,50,000", True),
    ("3.75 கோடி ரூபாய்", "₹3,75,00,000", True),
    ("ஒரு லட்சம் ரூபாய்", "₹1,00,000", True),
    ("இரண்டரை லட்சம்", "₹2,50,000", True),
    ("two lakh fifty thousand", "₹2,50,000", True),
    ("₹42.50", "42.5", True),
    ("௫௦௦ ரூபாய்", "500", True),
    # Dates and times
    ("கூட்டம் 15/3/2026 அன்று", "15 மார்ச் 2026", True),
    ("மார்ச் 15ஆம் தேதி 2026", "மார்ச் 15 2026", True),
    ("march 15, 2026", "மார்ச் 15 2026", True),
    ("இரண்டாயிரத்து இருபத்தாறு", "2026", True),
    ("காலை 6.45 மணிக்கு", "6:45", True),
    # Digits
    ("ஒன்று பூஜ்யம் நான்கு எட்டு இரண்டு", "10482", True),
    ("எண் 10482 75936", "1048275936", True),
    ("எண் TN-4821", "TN4821", True),
    ("டோக்கன் 000417", "000417", True),
    # Spacing and punctuation
    ("கற்க, கசடறக் கற்பவை!", "கற்க கசடற க் கற்பவை", True),
    ("நான் ஆஃபீஸுக்கு லேட்டா வருவேன்", "நான் ஆபீஸுக்கு லேட்டா வருவேன்", True),
    # Real mistakes must still fail
    ("₹1,500", "500", False),
    ("₹5,000", "₹50,000", False),
    ("15 லட்சம்", "5 லட்சம்", False),
    ("12.5", "2.5", False),
    ("டோக்கன் 417", "000417", False),
    ("16/03/2026", "15 மார்ச் 2026", False),
    ("6:40 மணி", "6:45", False),
    ("தூத்துக்குடி", "தூத்துகுடி", False),
]

failed = 0
for heard, answer, expected in EXAMPLES:
    ok = check(heard, [answer]) == expected
    failed += not ok
    print(f"{'ok ' if ok else 'BAD'} {'match  ' if expected else 'differ '} "
          f"{normalise(heard)}  |  {normalise(answer)}")
print(f"\n{len(EXAMPLES) - failed} of {len(EXAMPLES)} correct")
sys.exit(bool(failed))
