# Sodhanai (சோதனை)

[![Checks](https://github.com/AnbuMannan/sodhanai/actions/workflows/check.yml/badge.svg)](https://github.com/AnbuMannan/sodhanai/actions/workflows/check.yml)

**Does a Tamil voice app say the right number?** Sodhanai (Tamil for "test") makes Sarvam's Bulbul speak, lets Saaras listen, and
compares the two. A Tamil speaker listened to all 67 failures of the main test to find which side went wrong.

**[Open the app](https://anbumannan.github.io/sodhanai/app/)** |
**[Answer the call](https://anbumannan.github.io/sodhanai/call/)** |
**[You be the judge, in one minute](https://anbumannan.github.io/sodhanai/judge/)** |
**[Play: You vs Saaras](https://anbumannan.github.io/sodhanai/play/)** |
**[Check all your messages](https://anbumannan.github.io/sodhanai/messages/)** |
**[Tips for developers](https://anbumannan.github.io/sodhanai/app/#tips)** |
**[Read the report](https://anbumannan.github.io/sodhanai/)** |
**[Watch the two-minute video](https://youtu.be/fN8yQPFSFpA)**

[![One wrong digit. Who slipped? Three phone screens: hear the mistake, see who slipped, hear the fix](docs/start.png)](https://anbumannan.github.io/sodhanai/app/)

A wrong digit in a spoken account number or loan amount is a real problem for a bank, clinic or helpline.
Sodhanai is for the Sarvam team, and for developers who need spoken numbers to be right. It is a stress test, **not a benchmark**.

## You be the judge

[![Three phone screens: hear a Tamil number, see that the voice slipped, then see all the results](docs/judge.png)](https://anbumannan.github.io/sodhanai/judge/)

[Start here if you have one minute](https://anbumannan.github.io/sodhanai/judge/). Hear three clips, count the digits, and decide who slipped: the voice (Bulbul), the listener
(Saaras), or nobody. That is how this whole test works: a wrong transcript alone does not say which side went wrong, so one Tamil speaker listened
to all 67 failures. The voice slipped in 37, Saaras in 14, and in 16 the listener could not tell.

## Fix the voice

[![Three phone screens: hear the problem, try a fix that does not help, then find the one that does](docs/fix.png)](https://anbumannan.github.io/sodhanai/fix/)

[Be the developer for two minutes](https://anbumannan.github.io/sodhanai/fix/). A voice app says something wrong. Pick a fix, hear the real recording it gives, and
see how many recordings came back right. Writing AM and PM as காலை and மதியம் worked in 3 of 3. For 1111 2222 3333 4444, writing it in words worked in 2 of 3. Our helper got that one
right in 2 of 2, and ordinary numbers needed no fix at all. The counts come from Saaras transcripts of v4 Flash clips.

## The second ear

[![Three phone screens: a number Saaras wrote with two zeros missing, the second ear counting all ten, and how often each agrees with our listener](docs/ear.png)](https://anbumannan.github.io/sodhanai/ear/)

Saaras can lose count when a digit repeats, so its transcript alone cannot always say whether Bulbul slipped. [The second ear](https://anbumannan.github.io/sodhanai/ear/)
is a tiny listener that counts digits from the sound, live in your browser, with no AI model and no API call. It matches a recording against a few examples of each digit,
a 1970s method called dynamic time warping. The code is one file, [second_ear.js](second_ear.js).

We compared it with our listener on recordings it had never been given. On whether the voice slipped, it agreed on 17 of 17, and Saaras on 15. For 1000 0000 0001, it counted
the zeros right in 3 of 3, and Saaras in none. It is a second opinion, not a better listener: each got every digit the same as our listener in 12 of 16, on different clips.
It knows one voice, v4 Flash in Tamil, and only numbers read digit by digit. The settings were fixed before this comparison. The page plays MP3 copies, and on 9 of 78 it read
some digits differently from the original recordings.

## Choose your Bulbul

[![Three phone screens: choose what your app says, compare cost and hear both models, then see a different answer for hard numbers](docs/pick.png)](https://anbumannan.github.io/sodhanai/pick/)

[Which Bulbul fits your app?](https://anbumannan.github.io/sodhanai/pick/) Pick what your app says and how much it speaks. The page counts our saved results for those
messages, works out the monthly cost and plays the same sentence on both models. For money, dates and ordinary numbers, v4 Flash and v3 both came back right in 67 of 70, and
v4 Flash costs a third less. For numbers with repeated digits, v3 was ahead, 22 of 25 against 17. Each sentence was spoken once, so treat these as a starting point.

## Check our numbers

[![Three phone screens: before counting, all 11 numbers match, and the same page in Tamil](docs/check.png)](https://anbumannan.github.io/sodhanai/check/)

[Count our results yourself](https://anbumannan.github.io/sodhanai/check/). Press one button and your browser downloads the raw files from this repo and
counts 11 of our main numbers again. For the 40 ordinary numbers it also scores the saved texts again. GitHub runs [the same code](recount.js) on every
push. This shows that our pages match our files. It does not show that our listener heard right, so press any result and listen yourself.

## Name that language

[![Three phone screens: hear a clip, name the language, then hear all ten](docs/guess.png)](https://anbumannan.github.io/sodhanai/guess/)

[One voice AI, ten Indian languages](https://anbumannan.github.io/sodhanai/guess/). Hear five Bulbul clips, name each language, then press any of the ten to
hear it. The clips say a date or an amount, and all 40 of those came back right, in ten languages on two Bulbul models. The very hard 1000 0000 0001 came
back wrong in all ten. This is scored from Saaras transcripts, not by ear. AI wrote the nine other languages' sentences, and native speakers have not checked them.

## Answer the call

[![Three phone screens: Kumar calls about a bill, you type the number you hear, and the payment goes through](docs/call.png)](https://anbumannan.github.io/sodhanai/call/)

[A voice app calls about your bill](https://anbumannan.github.io/sodhanai/call/). Type the long number you hear, and see whether the payment
goes through. On one call the voice leaves out a 4, so a customer who types exactly what they hear still cannot pay. Then the same bill comes
again with our helper. The recordings are real and checked by ear. The companies, bills and payments are made up, and nothing is called.
Plain Bulbul said the long number right in two of our three reminders ([results](RESULTS.md#in-a-real-message)).

## Play: You vs Saaras

[![You vs Saaras: Chittu reads a Tamil number, you type the digits, and you see both scores](docs/play.png)](https://anbumannan.github.io/sodhanai/play/)

[Five clips, about two minutes](https://anbumannan.github.io/sodhanai/play/). Type the digits you hear, and see whether you or Saaras got more right.
Every key shows how its digit sounds, so you do not need to know Tamil. The numbers are hard on purpose, and our listener confirmed that the
voice says every digit. Saaras's answers were saved earlier. At the end, challenge a friend: they get the same five clips and your score to beat.

## At a glance

| | |
|---|---|
| **Tamil test** | 150 sentences: money, dates and times, long numbers, place names, Tanglish and Thirukkural |
| **Checked by ear** | All 67 failures from Bulbul v4 Flash and v3, and a [blind test](#what-you-can-use-today) of 40 clips with and without our helper |
| **10 languages** | Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia |
| **11 Sarvam products** | Bulbul, Saaras, Sarvam 105B, Token Factory, Sarvam Prism, Translation (Mayura, Sarvam Translate, Transliteration, Language Identification), Dictate, Document AI, Content Studio, Voice Agents, Cowork ([where each is used](#eleven-sarvam-products)) |
| **Test your own sentences** | [One command, or the Run page](#test-your-own-sentences): see the cost, then hear each one and see what changed. [A GitHub Action](#check-every-push) can do it on every push |
| **For the Sarvam team** | [Nine bug reports](ISSUES.md), each with the exact request to reproduce it. After a model update, `python recheck.py` tries all nine again and says which look fixed. None did on Dec 26. Also [122 Tamil clips judged by a person](ear_set/README.md), to test speech to text |
| **For developers** | [Check a sentence](https://anbumannan.github.io/sodhanai/app/#try) or [compare what came back](https://anbumannan.github.io/sodhanai/app/#try-back), free in the browser. [Five tips](https://anbumannan.github.io/sodhanai/app/#tips) and an [installable helper](#what-you-can-use-today) |
| **In Tamil too** | [Every page of the app](https://anbumannan.github.io/sodhanai/app/#start-ta) can be read in Tamil or English. Switch at the top, and your choice stays |
| **Every result** | [Results in detail](RESULTS.md) |

## How it works

1. **Bulbul** speaks a Tamil test sentence.
2. **Saaras** listens to that audio and writes down what it heard.
3. A normaliser compares the two, so ₹5,00,000 and ஐந்து லட்சம் count as the same.
4. Failures go into a report with playable audio.

Many of the same sentences then go through the other Sarvam products.

## What we found

1. **Bulbul adds and drops repeated digits.** By ear, v4 Flash spoke 7777777 with 10 to 11 sevens.
2. **Saaras loses count in long runs.** It wrote 1000 0000 0001 two zeros short even when a person read it, yet heard the
   same zeros correctly in groups of four. In 7 of 20 helper clips, a listener heard every digit and Saaras still wrote them wrong.
3. **It is not only Tamil.** The same number came back wrong in all ten languages. A date and ₹25,50,000 came back right in all ten.
4. **Both Bulbul models skip the ¾ sign, and AM and PM go missing.** Written in Tamil words, they came back right
   all 12 times.
5. **Ordinary numbers do well.** All 20 made-up account, phone and order numbers came back right on both Bulbul models. The trouble is
   with [repeated digits](RESULTS.md#which-numbers-need-care).
6. **Much else works well.** Amounts, dates and place names mostly passed, and Document AI read every long number,
   even on blurred pages.

## What you can use today

**Send a secret number:** [type any made-up number](https://anbumannan.github.io/sodhanai/secret/), and a Tamil voice reads it to a friend, who types what
they hear. It joins ten digit sounds cut from saved Bulbul recordings ([digit_sounds.py](digit_sounds.py)), so it can read out any number in the browser
with no API call. A voice app can use the same idea for long account numbers. The joined sound has not been checked by a listener yet.

[![Three phone screens: type a secret number, a friend gets a call, and every digit is right](docs/secret.png)](https://anbumannan.github.io/sodhanai/secret/)

**Check every message your app speaks:** [paste them all](https://anbumannan.github.io/sodhanai/messages/), one on each line. You see which look fine, which
need safer text, and which need our helper. It spots blanks such as `{name}` and `{#var#}` too, and gives you a report and a file for the
[automatic check](#check-every-push). It is free and nothing leaves your browser. The page also shows how well its advice matched our own results.

[![Three phone screens: paste your messages, see which need care, and copy safer text](docs/messages.png)](https://anbumannan.github.io/sodhanai/messages/)

**In your own Python project:**

```
pip install https://anbumannan.github.io/sodhanai/sodhanai-0.1.0-py3-none-any.whl
```

```python
from safe_numbers import needs_care, speak_safely

text = "கணக்கு எண் 1111 2222 3333 4444."
if needs_care(text):  # False for ordinary numbers, so speak those as usual
    audio, groups = speak_safely(text)   # add language="hi-IN" for Hindi, and so on
    print(audio, "ready" if all(g["ok"] for g in groups) else "needs a listener")
```

Set `SARVAM_API_KEY` in your environment or in a `.env` file. Clips are saved in a `sodhanai_files` folder, so asking for the same
sentence again costs nothing. The helper costs about **15 paise a hard number**
on v4 Flash, against 5 paise spoken once and not checked ([how we counted](RESULTS.md#what-the-helper-costs)). It works on four groups at once,
so in a small test it took **3.0 seconds** on average, close to speaking the number once ([times](RESULTS.md#how-long-the-helper-takes)).

[![The Tips page: what to write instead, the result, clips to compare and code to copy](docs/tips.png)](https://anbumannan.github.io/sodhanai/app/#tips)

[safe_numbers.py](safe_numbers.py) speaks long numbers in small groups, checks each group and records wrong ones again. **In a blind
listening test, every digit was right in 20 of 20 clips with the helper, and in 14 of 20 without it.** One person listened ([details and limits](RESULTS.md#blind-listening-test)).
Saaras wrote only 13 of the 20 helper clips correctly as whole clips, so trust the group checks.

**In a real message:** [reminder_example.py](reminder_example.py) speaks three Tamil payment reminders for made-up customers. By ear, the
long number was right in 3 of 3 with the helper and 2 of 3 without it ([hear them](https://anbumannan.github.io/sodhanai/app/#compare-fix)).

**In JavaScript**, for a Node 20 server: install it (a small file, with nothing else to download), or copy [safe_numbers.mjs](safe_numbers.mjs) into your project.

```
npm install https://anbumannan.github.io/sodhanai/sodhanai-0.1.0.tgz
```

```js
import { needsCare, speakSafely } from "sodhanai";

const text = "கணக்கு எண் 1111 2222 3333 4444.";
if (needsCare(text)) {
  const { audio, ok } = await speakSafely(text);  // audio is a WAV file. Do not use it if ok is false
}
```

Set `SARVAM_API_KEY` on the server, and never put it in a web page. This version does not save clips, so each call is paid for.
It splits and rewrites every sentence in our tests the same way as the Python one. We ran it for real on two numbers, and a listener heard every digit
([details](RESULTS.md#the-javascript-helper)).

## Test your own sentences

This is the quickest way to check the sentences your app will speak. Put one on each line of a text file:

```
உங்கள் கணக்கு எண் 1111 2222.
பேருந்து தூத்துக்குடி போகும். | தூத்துக்குடி
```

```
python own_test.py my_sentences.txt         # shows the cost
python own_test.py my_sentences.txt --go    # runs it and saves private/own/index.html
python own_test.py my_sentences.txt --helper --go    # also tries our helper on the ones that change
```

[![The results page: 7777777 came back with ten sevens, then with seven after our helper recorded it again](docs/own-sentences.png)](own_test.py)

The page plays each clip, shows what came back and marks what changed. With `--helper`, a sentence that changed is recorded again
with [safe_numbers.py](safe_numbers.py), and you can play both. You can do the same on the app's **Run** page.

### Check every push

If your project is on GitHub, it can test your sentences by itself whenever they change. Save your Sarvam key as a repository
secret named `SARVAM_API_KEY`, then add this file as `.github/workflows/voice.yml`:

```yaml
name: Voice numbers
on:
  push:
    paths: [my_sentences.txt]
permissions:
  contents: read
jobs:
  numbers:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: AnbuMannan/sodhanai@main
        with:
          file: my_sentences.txt
          api-key: ${{ secrets.SARVAM_API_KEY }}
          max-rupees: 5
```

The check fails if a number changed, shows a table, and keeps the clips so you can listen. It stops before sending anything if the
estimate is above `max-rupees`, and sentences it has already tested cost nothing. Without a key it only shows the cost.

**Tested so far:** we ran the same command on our own computer with a real key. The [three example sentences](example_sentences.txt) came
back right for ₹0.35, a saved clip with extra digits failed the check, and a low limit stopped it before anything was sent. On GitHub itself it has run
only without a key.

### Good to know

- **Scoring in Tamil:** if the sentence has numbers, all of them must come back the same. ₹5,00,000 and ஐந்து லட்சம் are equal, and so
  are 6:45 and 6 மணி 45 நிமிடம். Without numbers, the whole sentence must match. Text after a `|` sign says exactly what must come back.
- **Checked against our own results:** on 418 saved number clips, 404 scores were the same. The other 14 have letters in the number,
  such as TN 00 XQ 0417, so they are marked "Check yourself".
- **Nine other languages:** add `--language hi-IN`, for example. Plain numbers are compared, and anything else is marked "Check yourself".
- **Tried with real calls:** three new Tamil sentences and two in Hindi all came back right.
- "Changed" does not say who made the mistake. It can be Bulbul or Saaras, so listen first.

## Eleven Sarvam products

[See all eleven in the app](https://anbumannan.github.io/sodhanai/app/#compare-products), each with its result, code and saved results.

Mayura, Sarvam Translate, Transliteration and Language Identification count as one product here, Translation, although each has
its own test.

| Product | Model or endpoint | Code | Saved results |
|---|---|---|---|
| Bulbul | `bulbul:v4-flash`, `bulbul:v3` | [runner.py](runner.py) | [flash](results/flash.jsonl), [v3](results/v3.jsonl), [languages](results/languages.jsonl) |
| Saaras | `saaras:v4` | [runner.py](runner.py), [language_test.py](language_test.py), [voice_check.py](voice_check.py) | [flash](results/flash.jsonl), [human voice](results/human.jsonl), [verbatim](results/settings-listen.jsonl) |
| Sarvam 105B | `sarvam-105b`, `sarvam-105b-conversations` | [text_tasks.py](text_tasks.py) | [main](results/text_tasks_main.jsonl), [conversational](results/text_tasks.jsonl) |
| Translation: Mayura | `mayura:v1` | [product_tests.py](product_tests.py) | [mayura](results/mayura.jsonl) |
| Translation: Sarvam Translate | `sarvam-translate:v1` | [product_tests.py](product_tests.py) | [sarvam-translate](results/sarvam-translate.jsonl) |
| Translation: Transliteration | `/transliterate` | [product_tests.py](product_tests.py) | [transliterate](results/transliterate.jsonl) |
| Translation: Language Identification | `/text-lid` | [product_tests.py](product_tests.py) | [language-id](results/language-id.jsonl) |
| Dictate | `/v2/dictate` | [product_tests.py](product_tests.py) | [dictate](results/dictate.jsonl) |
| Document AI | `/doc-ai/v1/job/parse` (Sarvam Vision) | [product_tests.py](product_tests.py) | [document-ai](results/document-ai.jsonl) |
| Sarvam Prism | `sarvam-prism` | [product_tests.py](product_tests.py) | [prism](results/prism.jsonl) |
| Content Studio | Dubbing API, `/dubbing/jobs` | [product_tests.py](product_tests.py) | [dubbing](results/dubbing.jsonl) |
| Voice Agents | Test Suites API, simulated callers | [voice_agent_test.py](voice_agent_test.py) | [voice-agent](results/voice-agent.jsonl) |
| Token Factory | [`/v2` model API](https://docs.sarvam.ai/api/token-factory), used to call Sarvam 105B and Sarvam Prism | [token_factory.py](token_factory.py) | [main](results/text_tasks_main.jsonl), [conversational](results/text_tasks.jsonl), [prism](results/prism.jsonl) |
| Cowork | The Cowork app, run by hand with [this file](cowork/sodhanai_v4_flash.csv) and [these questions](cowork/questions.txt). [Every count was right, the summary was not](RESULTS.md#cowork-every-count-right-but-the-summary-was-wrong) | [cowork_test.py](cowork_test.py) | [cowork](results/cowork.jsonl) |

## Run it

**You need:** Python 3.10 or newer, and a [Sarvam API key](https://indus.sarvam.ai/key-management). To make and publish new clips you also
need [ffmpeg](https://ffmpeg.org/download.html). You do not need it to look around.

**1. Get the code**

```
git clone https://github.com/AnbuMannan/sodhanai.git
cd sodhanai
pip install -r requirements.txt
```

**2. Check that it works, free and without a key**

```
python test_normaliser.py
python test_safe_numbers.py
python test_js_helper.py
python test_own.py
python test_recheck.py
python test_recount.py
python test_second_ear.py
python test_results.py
```

The first should end with `56 of 56 correct`. The next four use pretend Sarvam services, and `test_js_helper.py` needs Node. The last should end with
`All consistent`: every published score, label and clip still matches.

**3. Add your key**

Copy `.env.example` to `.env` (`cp .env.example .env`, or `copy .env.example .env` on Windows), open `.env`, and paste your key
after `SARVAM_API_KEY=`. Git ignores this file.

**4. Try five sentences**, which costs less than ₹1

```
python runner.py --limit 5
```

Each sentence prints what was spoken, what was heard, and PASS, ALIKE or FAIL.

**5. Or use the app.** It shows every result, plays the clips, and runs the tests with the cost shown first.

```
python app.py
```

This works without a key too, to look at the saved results. It opens http://127.0.0.1:8130 and works only on your computer. Your key stays in `.env` and is never sent to the page.

Every API response is saved in `cache/`, so running the same thing again costs nothing.
Files in `results/` change only after a full run with no errors.

To run any other test, see [every test and its command](RESULTS.md#run-every-test).

## Help us listen

Speak Tamil? [Take the blind test](https://anbumannan.github.io/sodhanai/app/#listen-blind) ([in Tamil](https://anbumannan.github.io/sodhanai/app/#listen-blind-ta)): 10 or 40 clips of hard numbers,
half with our helper and half without. It shows how each half did only at the end. Count the digits, press **Copy my answers**, and paste them in a
[new issue](https://github.com/AnbuMannan/sodhanai/issues/new?title=Blind%20listening%20test). One person has done all the listening
so far, so a second pair of ears would make the results stronger.

## Limits

- A failure can come from Bulbul, from Saaras or from our checker. One Tamil speaker labelled all 67 failures of the main test by ear.
  The blind test had one listener too, who had heard the helper clips before. Other tests were scored from transcripts, and each one says so.
- Native speakers have not checked the sentences in the nine other languages.
- "Sounds alike" means the heard spelling differs but sounds the same in everyday Tamil, such as கசடறக் and கசடரக். It is counted apart from failures.
- A pass does not prove perfect audio, because Saaras may correct a small slip.
- Bulbul's output varies, so one clip is one sample. Only the hardest numbers were repeated.
- The Document AI pages are made on a computer. The blurred ones imitate a poor photo, they are not real photos.

## Sources

Thirukkural lines are public classic text, checked against [tk120404/thirukkural](https://github.com/tk120404/thirukkural).

## Licence

The code and test sentences are under the [MIT licence](LICENSE), so you can reuse them. The licence does not cover the audio:
most clips are output from Sarvam's products, and five are recordings of the author's voice.

## About

New project, started on Dec 25, 2026 for the Sarvam Year-End Hackathon. Built by Anbalagan Mannan
([X](https://x.com/AnbalaganMannan), [LinkedIn](https://www.linkedin.com/in/anbalagan-mannan/)) with help from Claude Code.
