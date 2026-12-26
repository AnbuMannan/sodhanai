# Sodhanai (சோதனை)

[![Checks](https://github.com/AnbuMannan/sodhanai/actions/workflows/check.yml/badge.svg)](https://github.com/AnbuMannan/sodhanai/actions/workflows/check.yml)

**Does a Tamil voice app say the right number?** Sodhanai (Tamil for "test") makes Sarvam's Bulbul speak, lets Saaras listen, and
compares the two. Then a Tamil speaker listens to every failure to find which side went wrong.

**[Open the app](https://anbumannan.github.io/sodhanai/app/)** |
**[Try your own sentence](https://anbumannan.github.io/sodhanai/app/#try)** |
**[Tips for developers](https://anbumannan.github.io/sodhanai/app/#tips)** |
**[Read the report](https://anbumannan.github.io/sodhanai/)** |
**[Watch the two-minute video](https://youtu.be/cFdHRQfeLZE)**

[![The start page: hear the mistake, hear the fix, then try your own sentence](docs/start.png)](https://anbumannan.github.io/sodhanai/app/)

A wrong digit in a spoken account number or loan amount is a real problem for a bank, clinic or helpline.
Sodhanai is for the Sarvam team, and for developers who need spoken numbers to be right. It is a stress test, **not a benchmark**.

## At a glance

| | |
|---|---|
| **Tamil test** | 150 sentences: money, dates and times, long numbers, place names, Tanglish and Thirukkural |
| **Checked by ear** | All 67 failures from Bulbul v4 Flash and v3 |
| **10 languages** | Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi, Odia |
| **10 Sarvam products** | Bulbul, Saaras, Sarvam 105B, Token Factory, Sarvam Prism, Translation (Mayura, Sarvam Translate, Transliteration, Language Identification), Dictate, Document AI, Content Studio, Voice Agents ([where each is used](#ten-sarvam-products)) |
| **Test your own sentences** | [One command, or the Run page](#test-your-own-sentences): see the cost, then hear each one and see what changed |
| **For the Sarvam team** | [Nine bug reports](ISSUES.md), each with the exact request to reproduce it |
| **For developers** | [Try it](https://anbumannan.github.io/sodhanai/app/#try): paste a sentence and see what could go wrong, or [paste what came back](https://anbumannan.github.io/sodhanai/app/#try-back) from any voice tool and see which numbers changed. These pages can also be read [in Tamil](https://anbumannan.github.io/sodhanai/app/#start-ta). [Five tips](https://anbumannan.github.io/sodhanai/app/#tips) and [safe_numbers.py](safe_numbers.py), a helper for long numbers |

## What we found

1. **Bulbul adds and drops repeated digits.** By ear, v4 Flash spoke 7777777 with 10 to 11 sevens.
2. **Saaras loses count in long runs.** It wrote 1000 0000 0001 two zeros short even when a person read it, yet heard the
   same zeros correctly in groups of four.
3. **It is not only Tamil.** The same number came back wrong in all ten languages. A date and ₹25,50,000 came back right in all ten.
4. **Both Bulbul models skip the ¾ sign, and AM and PM go missing.** Written in Tamil words, they came back right
   all 12 times.
5. **Ordinary numbers do well.** All 20 made-up account, phone and order numbers came back right on v4 Flash. The trouble is
   with [repeated digits](#which-numbers-need-care).
6. **Much else works well.** Amounts, dates and place names mostly passed, and Document AI read every long number,
   even on blurred pages.

## What you can use today

**In your own Python project:**

```
pip install git+https://github.com/AnbuMannan/sodhanai
```

```python
from safe_numbers import needs_care, speak_safely

text = "கணக்கு எண் 1111 2222 3333 4444."
if needs_care(text):  # False for ordinary numbers, so speak those as usual
    audio, groups = speak_safely(text)   # add language="hi-IN" for Hindi, and so on
    print(audio, "ready" if all(g["ok"] for g in groups) else "needs a listener")
```

Set `SARVAM_API_KEY` in your environment or in a `.env` file. Clips are saved in a `sodhanai_files` folder, so asking for the same
sentence again costs nothing. Each group needs its own Bulbul and Saaras call.

[![The Tips page: what to write instead, the result, clips to compare and code to copy](docs/tips.png)](https://anbumannan.github.io/sodhanai/app/#tips)

[safe_numbers.py](safe_numbers.py) speaks long numbers in small groups, checks each group and records wrong ones again. Whole clips
that came back right went from 21 of 50 to 13 of 20 ([details](#a-fix-for-long-numbers)).

Built for the Sarvam Year-End Hackathon, Dec 25-30, 2026.

## The idea

1. **Bulbul** speaks a Tamil test sentence.
2. **Saaras** listens to that audio and writes down what it heard.
3. A normaliser compares the two, so ₹5,00,000 and ஐந்து லட்சம் count as the same.
4. Failures go into a report with playable audio.

Many of the same sentences then go through the other Sarvam products.

The test sentences cover money, dates and times, long digit strings, Tamil Nadu place names, Tanglish and Thirukkural.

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
python test_own.py
python test_results.py
```

The first should end with `56 of 56 correct`. The next two use a pretend Bulbul and Saaras. The last checks that every published score, label and clip is consistent,
and should end with `All consistent`.

**3. Add your key**

Copy `.env.example` to `.env` (`cp .env.example .env`, or `copy .env.example .env` on Windows), open `.env`, and paste your key
after `SARVAM_API_KEY=`. Git ignores this file.

**4. Try five sentences**, which costs less than ₹1

```
python runner.py --limit 5
```

Each sentence prints what was spoken, what was heard, and PASS, ALIKE or FAIL.

**5. Run everything.** Without `--go` (or `--plan` for the first one), these show the cost or try a few items.

| Command | What it runs |
|---|---|
| `python runner.py --plan`, then `--go` | 150 sentences on Bulbul v4 Flash. Add `--model v3` for v3 |
| `python text_tasks.py --go` | 30 questions for Sarvam 105B. Add `--main` for the main model |
| `python product_tests.py mayura --go` | One added product. Run it without a name to list them |
| `python language_test.py --go` | Numbers, amounts and a date in ten languages |
| `python workaround_test.py --go` | The same numbers as digits, spaced out and in words |
| `python settings_test.py safe --go` | Our fix for long numbers. `safe-languages` runs it in nine more languages. `listen` and `speak` test Sarvam's own settings |
| `python voice_agent_test.py --go` | 10 simulated calls to a Tamil Voice Agent, about ₹20. Make the agent first, from `voice_agent.json` |
| `python build_report.py` | Rebuilds `docs/index.html` from the saved results. Free |

**6. Or use the app.** It shows every result, plays the clips, and runs the tests with the cost shown first.

```
python app.py
```

This works without a key too, to look at the saved results. It opens http://127.0.0.1:8130 and works only on your computer. Your key stays in `.env` and is never sent to the page.

Every API response is saved in `cache/`, so running the same thing again costs nothing.
Files in `results/` change only after a full run with no errors.

## Help us listen

Speak Tamil? [Listen to the helper clips](https://anbumannan.github.io/sodhanai/app/#listen-safe), count the digits, and press **Copy my
answers**. Then paste them in a [new issue](https://github.com/AnbuMannan/sodhanai/issues/new?title=Listening%20answers). The page hides
what Saaras wrote until you choose, so it does not influence you. One person has labelled the failures so far, and nobody has
checked the helper clips yet.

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

- **Scoring in Tamil:** if the sentence has numbers, all of them must come back the same. ₹5,00,000 and ஐந்து லட்சம் are equal, and so
  are 6:45 and 6 மணி 45 நிமிடம். Without numbers, the whole sentence must match. Text after a `|` sign says exactly what must come back.
- **Checked against our own results:** on 418 saved number clips, 404 scores were the same. The other 14 have letters in the number,
  such as TN 00 XQ 0417, so they are marked "Check yourself".
- **Nine other languages:** add `--language hi-IN`, for example. Plain numbers are compared, and anything else is marked "Check yourself".
- **Tried with real calls:** three new Tamil sentences and two in Hindi all came back right.
- "Changed" does not say who made the mistake. It can be Bulbul or Saaras, so listen first.

## Results: 150 Tamil sentences

[![The answer sheet: one square per Tamil sentence, with a red cross where the wrong thing came back](docs/answer-sheet.png)](https://anbumannan.github.io/sodhanai/app/#sheet)

> **All 67 failures were labelled by ear** by one Tamil speaker ([labels.csv](labels.csv)).
> Passes were not checked by ear.

150 cases, one clip each, transcribed by Saaras v4. Shown as pass / sounds alike / fail.

| Category | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| Money | 23 / 0 / 2 | 23 / 0 / 2 |
| Dates and times | 24 / 0 / 1 | 24 / 0 / 1 |
| Digits | 17 / 0 / 8 | 22 / 0 / 3 |
| Place names | 24 / 0 / 1 | 23 / 1 / 1 |
| Tanglish | 15 / 0 / 10 | 17 / 0 / 8 |
| Thirukkural | 6 / 4 / 15 | 7 / 3 / 15 |
| **Total** | **109 / 4 / 37** | **116 / 4 / 30** |

The two models use different voices, and one clip each is too few to name a winner.

Who got it wrong, by ear:

| Label | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| Bulbul spoke it wrong | 22 | 15 |
| Saaras wrote it wrong | 7 | 7 |
| Our checker was wrong | 0 | 0 |
| Unsure | 8 | 8 |

- v4 Flash spoke five of its eight digit failures wrong. For example, 7777777 was spoken with 10 to 11 sevens.
- Both models skip the ¾ sign without saying முக்கால்.
- Saaras wrote ₹10,05,50,000 for a correctly spoken ₹10,05,00,050.

Every result is in [results/](results/).

## Human voice check

A person read five of the same sentences, and Saaras transcribed them. A mistake here cannot come from Bulbul.
These are from Saaras's default mode. [Verbatim mode](#sarvams-own-settings) fixed the ₹ amount and சாப்டியா, but not the zeros.

| Sentence | Saaras on a human voice | What it shows |
|---|---|---|
| 1000 0000 0001 | 1000000001 | Saaras drops two zeros |
| ₹10,05,00,050 | 10,05,50,000 | Saaras gets this amount wrong |
| 7777777 | 7777777 | The extra sevens came from Bulbul v4 Flash |
| ¾ பங்கு | முக்கால் பங்கு | Bulbul is the one skipping ¾ |
| சாப்டியா | சாப்பிட்டியா | Saaras makes casual Tamil formal |

Five clips from one speaker is a small check. Results are in [results/human.jsonl](results/human.jsonl).

## Text tasks on Sarvam 105B

30 short questions about Tamil messages, each with one exact answer, asked through Token Factory.

| Model | Exact answers | Cost of all 30 |
|---|---|---|
| `sarvam-105b`, which thinks first | **29 of 30** | ₹0.36 |
| `sarvam-105b-conversations`, which answers at once | 26 of 30 | ₹0.04 |

So use the main model when the answer must be exact, and the conversational one for quick replies. Neither added extra words.
The main model fixed all four mistakes below, and made one new one: it read ஒன்றேமுக்கால் லட்சம் (175000) as 125000.
What the conversational model missed:

| Question | Expected | Answer given |
|---|---|---|
| Bus time, given as ஏழேகால் மணி | 07:15 | 07:45 |
| Town a misdelivered parcel should have gone to | விருதுநகர் | விருத்தசேலம் |
| Last four digits of 10482 75936 | 5936 | 75936 |
| How many zeros in 1000 0000 0001 | 10 | 10000000001 |

Each question was asked once per model, so this is a hint and not a ranking. Results are in
[results/text_tasks_main.jsonl](results/text_tasks_main.jsonl) and [results/text_tasks.jsonl](results/text_tasks.jsonl).

## Is it only Tamil? Ten languages

The same six values, in simple sentences in ten Indian languages. Bulbul speaks, Saaras writes. Shown as right / total.

| Value | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| 1111 2222 3333 4444 | 7 / 10 | 7 / 10 |
| 1000 0000 0001 | **0 / 10** | **0 / 10** |
| 7777777 | 5 / 10 | 5 / 10 |
| ₹10,05,00,050 | **0 / 10** | 1 / 10 |
| ₹25,50,000 | 10 / 10 | 10 / 10 |
| 15/03/2026 | 10 / 10 | 10 / 10 |

| Language, out of 6 | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| Hindi | 4 | 3 |
| Bengali | 2 | 3 |
| Telugu | 4 | 4 |
| Kannada | 4 | 3 |
| Malayalam | 3 | 3 |
| Marathi | 4 | 3 |
| Gujarati | 3 | 4 |
| Punjabi | 3 | 3 |
| Odia | 3 | 3 |
| Tamil | 2 | 4 |

Each clip was recorded once and compared by script, not by ear, so a miss can come from Bulbul or from Saaras.
AI wrote the sentences in the nine other languages, and native speakers have not checked them.
Sentences are in [languages.json](languages.json), results in [results/languages.jsonl](results/languages.jsonl).

## Ten Sarvam products

[See all ten in the app](https://anbumannan.github.io/sodhanai/app/#compare-products), each with its result, code and saved results.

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

### Results for the other products

Each item ran once and was scored by a script. No Tamil speaker has checked these results yet.

| Product | Test | Result |
|---|---|---|
| Document AI | Read our sentences from 10 printed pages, half blurred on purpose | 243 of 250 lines exact, every long number right |
| Sarvam Translate | Tamil to English: do amounts, dates, numbers and places survive? | 93 of 100 |
| Mayura | Same test | 91 of 100 |
| Transliteration | Tanglish to Tamil script, then spoken by Bulbul v4 Flash | 7 of 11 lines pass, against 4 of 11 without it |
| Language Identification | Is Tanglish recognised as Tamil? | 25 of 25 |
| Dictate | Clips that Saaras had already heard | 40 of 55, with the same transcript as Saaras every time |
| Sarvam Prism | Can it replace our checker? Original against transcript, 200 clips | 185 of 200. It caught 12 of 19 wrong transcripts and accepted 173 of 181 good ones |
| Content Studio | Dub six Tamil clips into English: does the value survive? | 2 of 6 in the voice, 4 of 6 in the subtitles |

What broke:

- **Dictate** heard 1111 2222 3333 4444 correctly, then its tidy-up step dropped one 4.
- **Sarvam Translate** turned ₹12.5 லட்சம் into $1.25 million, and ஆறேகால் (6:15) into 6:45.
- **Mayura** wrote 1000 0000 0001 one zero short, and replaced Virudhachalam with Virudhunagar.
- **Document AI** cut the end off one line on the money page and one on the digits page, and read a blurred ¾ as ¼.
- **Sarvam Prism** was 97% sure that 1000 0000 0001 and a transcript two zeros short were the same.
- **Content Studio** lost the same two zeros and got ₹10,05,00,050 wrong, as Saaras does. For 1111 2222 3333 4444 and 7777777
  the subtitles were right, but Saaras heard one extra digit in the dubbed voice.

The translation test scores only the facts listed in `translation_facts.json`. A sentence can pass and still be a poor translation:
Sarvam Translate kept the name Hogenakkal but turned "high water flow" into "nothing but a trickle".

### Voice Agents: 7 of 10 conversations right

We made a Tamil helpdesk agent. Sarvam's simulated callers spoke to it twice for each case, with no phone calls.

| Case | Right |
|---|---|
| Repeat 1111 2222 3333 4444 | 2 of 2 |
| Repeat 7777777 | 1 of 2 |
| Say the reference number 1000 0000 0001 | 2 of 2 |
| Say the loan amount ₹10,05,00,050 | **0 of 2** |
| Say the opening time, 7:15 | 2 of 2 |

- **Every number it gave was right.** In the three failures, it said goodbye without giving the number at all.
- In the failed 7777777 call, the caller had also said "that is all", so that goodbye is easier to understand. In both loan
  calls, the caller had only asked for the amount.
- Sarvam's AI judge and our checker agreed on all 10.
- This checks text only, not how the agent's voice sounds. The callers often spoke English, although we asked for Tamil.
  The agent's "Output numbers in Indic" setting was on.

Every conversation is in [results/voice-agent.jsonl](results/voice-agent.jsonl).

## Does it happen every time?

The nine digit sentences that had failed were recorded five more times on each model.
These clips were not checked by ear, so a miss can come from Bulbul or from Saaras.

| Sentence | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| 1111 2222 3333 4444 | 0 of 5 right | 1 of 5 right |
| 1000 0000 0001 | 0 of 5 | 0 of 5 |
| 0909 9090 0990 9009 | 2 of 5 | 4 of 5 |
| +91 10203 04050 | 4 of 5 | 5 of 5 |
| TN 00 XQ 0417 | 4 of 5 | 5 of 5 |
| 192.168.1.10 | 5 of 5 | 5 of 5 |
| 4.10.2 | 0 of 5 | 1 of 5 |
| 009087.65 | 0 of 5 | 0 of 5 |
| 7777777 | 2 of 5 | 3 of 5 |
| **Total** | **17 of 45** | **24 of 45** |

## Does writing it differently help?

The same facts, written three ways and recorded three times each on both models: 78 clips.
Each cell is right out of three on v4 Flash, then on v3.

| Fact | As digits or signs | Spaced out | In words |
|---|---|---|---|
| 7777777 | 0, 1 | 0, 0 | 0, 0 |
| 1111 2222 3333 4444 | 2, 2 | 2, 3 | 2, 3 |
| 1000 0000 0001 | 0, 1 | 0, 0 | 0, 0 |
| ¾ | 0, 0 | not tested | **3, 3** |
| 10:50 AM, 1:20 PM | 0, 0 | not tested | **3, 3** |

- **Works:** write முக்கால் instead of ¾, and காலை and மதியம் instead of AM and PM.
- **No reliable help:** spacing out long numbers or writing them in words.
- 1111 2222 3333 4444 passed 4 of 6 here as plain digits, but 1 of 10 in the repeats above. Results vary a lot between recordings.
- These clips were scored by script, not by ear. Saaras drops zeros even from a human voice, so the 1000 0000 0001 row
  cannot show whether Bulbul improved.

Results are in [results/workaround.jsonl](results/workaround.jsonl).

## Which numbers need care?

Our first numbers were chosen to be hard. So we made up 20 ordinary ones, such as 2588 1399 8698, and spoke each once on
Bulbul v4 Flash. **All 20 came back right**, and all 20 with the helper too.

This counts every long number we have spoken without the helper, on both Bulbul models and in ten languages:

| Long number | Example | Came back right |
|---|---|---|
| Ordinary | 2588 1399 8698 | **40 of 42** |
| A digit three or more times in a row, or only two different digits | 1000 0000 0001 | **41 of 110** |

- So save the helper for the second kind. `needs_care()` in [safe_numbers.py](safe_numbers.py) tells you which kind you have.
- These were scored from transcripts, not by ear. A few numbers were spoken many times, so read this as a pattern and not a rate.
- We have not tested exactly three in a row. `needs_care()` includes it to be safe.

Run it with `python ordinary_test.py`. Results are in [results/ordinary.jsonl](results/ordinary.jsonl).

## A fix for long numbers

Bulbul and Saaras both lose count in long runs of the same digit. [safe_numbers.py](safe_numbers.py) works around it:

1. It writes ¾, AM and PM in Tamil words.
2. It speaks numbers of seven digits or more in groups of up to four.
3. It checks each group with Saaras in verbatim mode, and records a wrong group again, up to four times.
4. It joins the audio. If a group never comes back right, it says so.

```
python safe_numbers.py "கணக்கு எண் 1111 2222 3333 4444."
```

We ran five hard numbers twice on each model, and compared them with the five plain recordings above.
The table counts whole clips that Saaras wrote correctly.

| Number | v4 Flash before | With helper | v3 before | With helper |
|---|---|---|---|---|
| 1111 2222 3333 4444 | 0 of 5 | **2 of 2** | 1 of 5 | **2 of 2** |
| 1000 0000 0001 | 0 of 5 | 0 of 2 | 0 of 5 | 0 of 2 |
| 0909 9090 0990 9009 | 2 of 5 | 0 of 2 | 4 of 5 | 1 of 2 |
| +91 10203 04050 | 4 of 5 | 2 of 2 | 5 of 5 | 2 of 2 |
| 7777777 | 2 of 5 | **2 of 2** | 3 of 5 | **2 of 2** |
| **Total** | **8 of 25** | **6 of 10** | **13 of 25** | **7 of 10** |

- Checked group by group, all 20 clips were right. That is partly by design, because the helper records a wrong group again.
- In the 7 whole clips that failed, Saaras had just heard every group correctly. So use the group checks, not one transcript
  of the whole clip.
- Saaras does the checking, so it could miss a mistake. Nobody has checked these clips by ear yet.
- It costs more: each group needs its own Bulbul and Saaras call.

### The helper in nine more languages

It also takes a language, such as `python safe_numbers.py "खाता नंबर 7777777।" hi-IN`. We ran two numbers once in each of the
nine other languages on v4 Flash, 18 clips in all.

| | Before | With helper |
|---|---|---|
| Every group right | not checked | **16 of 18** |
| 1111 2222 3333 4444, whole clip | 7 of 9 | **9 of 9** |
| 1000 0000 0001, whole clip | 0 of 9 | 0 of 9 |

- Two groups never passed in four tries: 2222 in Gujarati and 0000 in Marathi. The helper reported both.
- As in Tamil, Saaras miscounts the zeros once the clips are joined, so use the group checks.
- These were scored by script. Nobody has checked them by ear. Results are in
  [results/settings-safe-languages.jsonl](results/settings-safe-languages.jsonl).

## Sarvam's own settings

| Setting | Result |
|---|---|
| Saaras `mode="verbatim"`, on 95 saved clips | 4.10.2 went from 1 of 10 to **10 of 10**. For a human voice, it fixed ₹10,05,00,050 and kept சாப்டியா. 1000 0000 0001 was still wrong every time |
| Bulbul `temperature=0.1`, five hard numbers | v4 Flash 3 of 25, v3 9 of 25. Normal settings: 4 and 9 |
| Bulbul `temperature=0.1, pace=0.8` | v4 Flash 7 of 25, v3 8 of 25 |

So verbatim mode helps with codes and casual speech, but no setting we tried fixes long numbers.
Results are in `results/settings-*.jsonl`. They were scored by script, not by ear.

## Files

| File | What it does |
|---|---|
| `cases.jsonl` | Test sentences and accepted answers |
| `sarvam_api.py` | API calls, retries, saved responses, usage log |
| `token_factory.py` | Token Factory calls: chat with Sarvam 105B, and decisions with Sarvam Prism |
| `normaliser.py` | Makes spoken and heard text comparable |
| `own_test.py` | Tests your own sentences and makes a results page |
| `numbers.js` | The same number checker for the Try it page |
| `test_*.py` | Free checks of the checker, the helper, your-own-sentences and the published results |
| `runner.py` | Runs the cases and prints pass or fail |
| `text_tasks.py`, `text_tasks.jsonl` | Runs and checks the Sarvam 105B questions |
| `voice_check.py`, `voice_clips.md` | Transcribes the human recordings. The list has 20 sentences, and 5 were recorded |
| `product_tests.py`, `translation_facts.json` | Tests eight of the added products, and repeats failed digit clips |
| `language_test.py`, `languages.json` | The same values in ten languages |
| `workaround_test.py` | The same facts as digits, spaced out and in words |
| `ordinary_test.py` | 20 ordinary numbers, spoken normally and with the helper |
| `safe_numbers.py` | The helper: speaks long numbers in small, checked groups |
| `settings_test.py` | Tests the helper, and Sarvam's own settings |
| `voice_agent_test.py`, `voice_agent.json` | Tests a Tamil Voice Agent with simulated callers |
| `app.py`, `app_template.html`, `build_app.py` | The answer sheet: public page, and the local app that runs tests |
| `tamil.json` | Tamil wording for the Start, Try it and Tips pages |
| `make_pages.py`, `doc_pages/` | Draws the printed pages for Document AI |
| `build_report.py` | Builds the report page in `docs/` from saved results (needs ffmpeg) |
| `issues.py`, `ISSUES.md` | Bug reports for Sarvam, made from the saved results |
| `pyproject.toml` | Lets other projects install the helper |
| `labels.csv` | Failures labelled by listening: speech error or transcript error |

## Limits

- A failure can come from Bulbul, from Saaras or from our checker. Failures are labelled by ear before any claim is made.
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

New project, started on Dec 25, 2026 for this hackathon. Built by Anbalagan Mannan
([X](https://x.com/AnbalaganMannan), [LinkedIn](https://www.linkedin.com/in/anbalagan-mannan/)) with help from Claude Code.
