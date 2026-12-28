# Bug reports for the Sarvam team

9 findings, each with the exact request we sent, so you can try it yourself. Made by `issues.py` from the saved
results. Tested on Dec 25, 2026, and checked again on Dec 26: none looked fixed yet. Speech changes between recordings, so one try may come back right.

**Changed something? Check all nine again:** `python recheck.py` shows the cost, and `--go` runs it. It sends the same requests and
says which reports look fixed. Add `--bulbul MODEL --voice SPEAKER` to try another Bulbul model your key can use.

[Hear the clips in the app](https://anbumannan.github.io/sodhanai/app/#compare-issues). For uploads, the link gives an MP3 copy. Our test sent the original WAV.

## 1. Extra digits when one digit repeats

| | |
|---|---|
| **Product** | Bulbul v4 Flash |
| **Given** | பதிவு எண் 7777777. |
| **Got back** | பதிவு எண் 7777777777. |
| **How often** | A listener heard 10 to 11 sevens. In five more recordings, 2 of 5 came back right. For 1111 2222 3333 4444 it was 0 of 5. In a blind test, a listener heard an extra 1 in both v4 Flash recordings of it. Three in a row can be enough: a listener heard four 2s in 32226468. Ordinary numbers did not do this: 20 of 20 came back right. |
| **How we know** | First clip and the blind test by ear. The five more recordings by transcript. |
| **Checked again** | Dec 26: 1 of 5 right on Bulbul v4 Flash. |
| **Why it matters** | A customer hears a wrong account or phone number, with no warning. |
| **Until it is fixed** | Speak up to four digits at a time and check each group (safe_numbers.py). |

```bash
curl https://api.sarvam.ai/text-to-speech \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "பதிவு எண் 7777777.", "language_code": "ta-IN", "enable_preprocessing": true, "model": "bulbul:v4-flash", "speaker": "gokul_ta_narration"}'
```

## 2. Zeros lost in a long run

| | |
|---|---|
| **Product** | Saaras v4 |
| **Given** | குறிப்பு எண் 1000 0000 0001. |
| **Got back** | எண் 1000000001. |
| **How often** | Two zeros missing from a clip read by a person. Verbatim mode lost two as well. In four clips joined from short groups, a listener heard all ten zeros, and Saaras wrote between 8 and 24. In a blind test, a listener heard all ten in 3 of 4 plain Bulbul recordings, and Saaras wrote eight every time. Across ten languages and both Bulbul models, 0 of 20 clips came back right. |
| **How we know** | The person's clip by counting its pauses. The joined clips and the blind test by ear. The language clips by transcript, so some of those may be Bulbul. |
| **Checked again** | Dec 26: 0 of 1 right on Saaras v4. |
| **Why it matters** | Reference and account numbers are stored wrongly. |
| **Until it is fixed** | Check numbers in short groups. Saaras usually hears four zeros correctly. |

```bash
curl -o clip.mp3 https://anbumannan.github.io/sodhanai/app/audio/human-digits-09.mp3
curl https://api.sarvam.ai/speech-to-text \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -F "file=@clip.mp3" \
  -F model=saaras:v4 \
  -F mode=transcribe \
  -F language_code=ta-IN
```

## 3. A large amount is written ₹49,950 too high

| | |
|---|---|
| **Product** | Saaras v4 |
| **Given** | நிறுவனத்தின் லாபம் ₹10,05,00,050 ஆக உயர்ந்தது. |
| **Got back** | நிறுவனத்தின் லாபம் 10,05,50,000 ரூபாயாக உயர்ந்தது. |
| **How often** | The same wrong amount came back for a person and for both Bulbul models. Verbatim mode wrote the person's clip correctly: நிறுவனத்தின் லாபம் பத்து கோடியே ஐந்து லட்சத்து ஐம்பது ரூபாயாக உயர்ந்தது. That suggests the step that turns words into digits. |
| **How we know** | The two Bulbul clips by ear. The third is our listener reading the amount aloud. |
| **Checked again** | Dec 26: 0 of 1 right on Saaras v4. |
| **Why it matters** | A wrong amount looks perfectly normal in the transcript. |
| **Until it is fixed** | Use verbatim mode for large amounts, then convert the words yourself. |

```bash
curl -o clip.mp3 https://anbumannan.github.io/sodhanai/app/audio/human-money-14.mp3
curl https://api.sarvam.ai/speech-to-text \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -F "file=@clip.mp3" \
  -F model=saaras:v4 \
  -F mode=transcribe \
  -F language_code=ta-IN
```

## 4. The ¾ sign is skipped

| | |
|---|---|
| **Product** | Bulbul v4 Flash and v3 |
| **Given** | நிலத்தில் ¾ பங்கு அவருக்குச் சொந்தம். |
| **Got back** | நிலத்தில் பங்கு அவருக்குச் சொந்தம். |
| **How often** | With the sign, 0 of 6 recordings came back right. Written as முக்கால், 6 of 6 did. |
| **How we know** | First clip on each model by ear. The six recordings by transcript. |
| **Checked again** | Dec 26: 0 of 3 right on Bulbul v4 Flash; 0 of 3 right on Bulbul v3. |
| **Why it matters** | "Three quarters of the land" becomes "the land". |
| **Until it is fixed** | Write முக்கால். |

```bash
curl https://api.sarvam.ai/text-to-speech \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "நிலத்தில் ¾ பங்கு அவருக்குச் சொந்தம்.", "language_code": "ta-IN", "enable_preprocessing": true, "model": "bulbul:v4-flash", "speaker": "gokul_ta_narration"}'
```

## 5. AM and PM are missing

| | |
|---|---|
| **Product** | Bulbul v4 Flash and v3 |
| **Given** | கூட்டம் 10:50 AM முதல் 1:20 PM வரை. |
| **Got back** | கூட்டம் 10 மணி 50 நிமிடம் முதல் 1 மணி 20 நிமிடம் வரை. |
| **How often** | With AM and PM, 0 of 6 recordings came back right. With காலை and மதியம், 6 of 6 did. |
| **How we know** | First clip on each model marked as a speech error by ear. The six recordings by transcript. |
| **Checked again** | Dec 26: 0 of 3 right on Bulbul v4 Flash; 0 of 3 right on Bulbul v3. |
| **Why it matters** | A listener cannot tell morning from evening. |
| **Until it is fixed** | Write காலை, மதியம், மாலை or இரவு before the time. |

```bash
curl https://api.sarvam.ai/text-to-speech \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "கூட்டம் 10:50 AM முதல் 1:20 PM வரை.", "language_code": "ta-IN", "enable_preprocessing": true, "model": "bulbul:v4-flash", "speaker": "gokul_ta_narration"}'
```

## 6. ₹ comes back as the English word "rupees"

| | |
|---|---|
| **Product** | Bulbul v4 Flash and v3 |
| **Given** | வங்கியில் ₹25,50,000 வீட்டுக் கடன் கிடைத்தது. |
| **Got back** | வங்கியில் 25,50,000 ருபீஸ் வீட்டுக் கடன் கிடைத்தது. |
| **How often** | In 29 of 38 clips with a ₹ sign, on both models. When the sentence had ரூபாய் in words, 4 of 4 came back as ரூபாய். The amounts themselves were mostly right. We then spoke one more sentence both ways on each model: the sign became "rupees" and the word stayed ரூபாய், both times. |
| **How we know** | By transcript only. Nobody has checked this one by ear yet. |
| **Checked again** | Dec 26: 0 of 1 right on Bulbul v4 Flash; 0 of 1 right on Bulbul v3. |
| **Why it matters** | An English word in the middle of a Tamil sentence sounds less natural. |
| **Until it is fixed** | Write ரூபாய் after the amount instead of ₹ before it. |

```bash
curl https://api.sarvam.ai/text-to-speech \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "வங்கியில் ₹25,50,000 வீட்டுக் கடன் கிடைத்தது.", "language_code": "ta-IN", "enable_preprocessing": true, "model": "bulbul:v4-flash", "speaker": "gokul_ta_narration"}'
```

## 7. The tidy-up step drops a digit

| | |
|---|---|
| **Product** | Dictate |
| **Given** | கணக்கு எண் 1111 2222 3333 4444. |
| **Got back** | கணக்கு எண் 111122223333444. |
| **How often** | The reply's own transcript field was right (கணக்கு எண் 1111222233334444.), but its text field lost a 4. Seen in 1 of 55 clips. |
| **How we know** | By comparing the two fields of one reply. |
| **Checked again** | Dec 26: 0 of 1 right on Dictate. |
| **Why it matters** | A correct number becomes wrong after it was heard correctly. |
| **Until it is fixed** | Read numbers from the transcript field. |

```bash
curl -o clip.mp3 https://anbumannan.github.io/sodhanai/app/audio/v3-digits-08.mp3
curl https://api.sarvam.ai/v2/dictate \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -F "file=@clip.mp3" \
  -F language_code=ta-IN
```

## 8. Lakh rupees become million dollars

| | |
|---|---|
| **Product** | Sarvam Translate |
| **Given** | கட்டிடத்தை ₹12.5 லட்சத்துக்கு வாங்கினார். |
| **Got back** | He purchased the building for $1.25 million. |
| **How often** | The same answer on both days we asked. ₹12.5 lakh is ₹1.25 million, so the number is right but the currency is not. |
| **How we know** | By reading the reply. |
| **Checked again** | Dec 26: 0 of 1 right on Sarvam Translate. |
| **Why it matters** | The price becomes many times higher. |
| **Until it is fixed** | Compare the currency and amount before and after translating. |

```bash
curl https://api.sarvam.ai/translate \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"input": "கட்டிடத்தை ₹12.5 லட்சத்துக்கு வாங்கினார்.", "source_language_code": "ta-IN", "target_language_code": "en-IN", "model": "sarvam-translate:v1", "mode": "formal"}'
```

## 9. ஏழேகால் (7:15) is read as 7:45

| | |
|---|---|
| **Product** | Sarvam 105B, conversational model |
| **Given** | காலை ஏழேகால் மணிக்குப் பேருந்து வரும். எட்டேமுக்கால் மணிக்குப் பள்ளி தொடங்கும். பேருந்து எத்தனை மணிக்கு வரும்? |
| **Got back** | 07:45 |
| **How often** | The same answer on both days we asked. Sarvam Translate made the same kind of mistake with ஆறேகால் (6:15), writing 6:45. |
| **How we know** | By reading the reply. |
| **Checked again** | Dec 26: 0 of 1 right on Sarvam 105B conversational. |
| **Why it matters** | Someone could miss a bus or an appointment. |
| **Until it is fixed** | Use the main model, sarvam-105b, which answered 07:15. Or write clock times in digits. |

```bash
curl https://api.sarvam.ai/v2/chat/completions \
  -H "api-subscription-key: $SARVAM_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "sarvam-105b-conversations", "temperature": 0, "max_tokens": 200, "messages": [{"role": "user", "content": "செய்தியைப் படித்துக் கேள்விக்குப் பதில் சொல்லுங்கள்.\n\nசெய்தி: காலை ஏழேகால் மணிக்குப் பேருந்து வரும். எட்டேமுக்கால் மணிக்குப் பள்ளி தொடங்கும்.\nகேள்வி: பேருந்து எத்தனை மணிக்கு வரும்?\n\nநேரத்தை 24 மணி நேர HH:MM வடிவில் மட்டும் எழுதுங்கள். உதாரணம்: 16:20\nவிளக்கம் வேண்டாம். பதிலை மட்டும் எழுதுங்கள்."}]}'
```
