# Results in detail

Everything behind the short version in the [README](README.md). You can also [see and hear it all in the app](https://anbumannan.github.io/sodhanai/app/).

## Results: 150 Tamil sentences

[![The answer sheet: six groups of Tamil sentences, with Digits open and a red cross where the wrong thing came back](docs/answer-sheet.png)](https://anbumannan.github.io/sodhanai/app/#sheet)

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

## Which numbers need care?

Our first numbers were chosen to be hard. So we made up 20 ordinary ones, such as 2588 1399 8698, and spoke each once on
both Bulbul models. **All 20 came back right on v4 Flash, and all 20 on v3.** All 20 were also right with the helper on v4 Flash.

This counts every long number we have spoken without the helper, on both Bulbul models and in ten languages:

| Long number | Example | Came back right |
|---|---|---|
| Ordinary | 2588 1399 8698 | **60 of 62** |
| A digit exactly three times in a row | 4721 5399 9310 | **18 of 20** |
| A digit four or more times in a row, or only two different digits | 1000 0000 0001 | **41 of 110** |

- So save the helper for the last two kinds. `needs_care()` in [safe_numbers.py](safe_numbers.py) tells you which kind you have.
- Except for the two misses below, these rows count transcripts, not listening. A few numbers were spoken many times, so read this as a pattern and not a rate.
- With three in a row, v4 Flash got 8 of 10 right and v3 got all 10. On v4 Flash, one number gained an extra 2 and one had a digit changed.
  A listener who had seen the transcripts heard the same two mistakes, so they are Bulbul's and not Saaras's.
- With the helper, both of those numbers came out right on v4 Flash. The listener wrote down every digit without being told what Saaras wrote.
  Two clips are few, and the listener knew the numbers.
  Each was spoken once, so this is too little to rank the models.

Run it with `python ordinary_test.py`, and add `--v3` for that model. Results are in [results/ordinary.jsonl](results/ordinary.jsonl),
[results/ordinary-v3.jsonl](results/ordinary-v3.jsonl),
[results/ordinary-three.jsonl](results/ordinary-three.jsonl), [results/ordinary-three-v3.jsonl](results/ordinary-three-v3.jsonl) and
[results/ordinary-three-helper.jsonl](results/ordinary-three-helper.jsonl).

## A fix for long numbers

Bulbul and Saaras both lose count in long runs of the same digit. [safe_numbers.py](safe_numbers.py) works around it:

1. It writes ¾, AM and PM in Tamil words.
2. It speaks numbers of seven digits or more in groups of up to four, and makes four groups at once.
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
- **By ear, the voice said every digit in all 20 clips.** So in the 7 that failed above, the mistake was in Saaras' transcript.
  One Tamil speaker listened, and knew these were helper clips. The answers are in [labels.csv](labels.csv).
- For a fair comparison by ear, see the blind test below.
- Saaras does the checking when you use the helper, so it could still miss a mistake.
- It costs more: each group needs its own Bulbul and Saaras call. See [what the helper costs](#what-the-helper-costs).

### Blind listening test

We mixed 20 plain recordings with the 20 helper clips. The page hid the model, the transcript and which clips used the helper
until all 40 were answered. The plain clips were the first two repeat recordings of each number on each model, chosen by that
rule and not by their results.

| Every digit right, by ear | Plain | With the helper |
|---|---|---|
| 1111 2222 3333 4444 | 1 of 4 | **4 of 4** |
| 1000 0000 0001 | 3 of 4 | **4 of 4** |
| 0909 9090 0990 9009 | 4 of 4 | 4 of 4 |
| +91 10203 04050 | 3 of 4 | **4 of 4** |
| 7777777 | 3 of 4 | **4 of 4** |
| **Total** | **14 of 20** | **20 of 20** |

- Without the helper, v4 Flash was right in 6 of 10 and v3 in 8 of 10.
- Saaras also got all 6 wrong clips wrong. In 4 plain clips and 7 helper clips the voice was right and only Saaras was wrong.
- **Limits:** one Tamil speaker, 40 clips. They had heard the helper clips once before, and the helper's short pauses may give
  some away. The helper also gets up to four tries at each group, and a plain recording gets one.
- Answers are in `results/blind.jsonl`. `python blind_test.py` counts them, and can add more listeners.

[Take the test yourself](https://anbumannan.github.io/sodhanai/app/#listen-blind), or a [short version with 10 of the 40 clips](https://anbumannan.github.io/sodhanai/app/#listen-quick):
one plain and one helper clip of each number, chosen by a fixed rule (`quick_order` in `build_app.py`). The listening game never plays those 10.

### In a real message

Three payment reminders for made-up customers, each with a long number, an amount and a due date. Each was spoken once each way on
v4 Flash, and the first recording was kept.

| Reminder | Plain, by ear | With the helper, by ear | Saaras's transcript |
|---|---|---|---|
| Loan, 1111 2222 3333 4444 | One 4 missing | Right | Agreed both times |
| Electricity, 3000 0005 1188 | Right | Right | Extra zeros both times: one in the plain clip, two with the helper |
| Order, 45556660 | Right | Right | Right both times |

- Every amount and date was right, by ear and in the transcripts.
- One Tamil speaker wrote down each number. The clips were mixed and not named, but the listener had seen the loan number before.
- Three reminders are an example, not a rate. They are not counted in [Which numbers need care?](#which-numbers-need-care)

Three of these clips are the calls in [Answer the call](https://anbumannan.github.io/sodhanai/call/). Run the test with `python reminder_example.py`. Results are in [results/reminder.jsonl](results/reminder.jsonl).

### What the helper costs

`helper_cost.py` replays our 20 Tamil helper clips from saved answers and counts every call, with repeated groups included.

| Average per hard number | Bulbul v4 Flash | Bulbul v3 |
|---|---|---|
| Spoken once, not checked | ₹0.05 | ₹0.08 |
| Spoken once, then checked with Saaras | ₹0.13 | ₹0.14 |
| **With the helper** | **₹0.15** | **₹0.19** |
| Calls with the helper | 9.4 | 9.0 |

- The dearest single number cost ₹0.26 on v4 Flash and ₹0.33 on v3. In both, 2222 or 3333 had to be recorded again.
- Ordinary numbers do not need the helper, and `needs_care()` tells you which ones to skip.
- These are list prices before GST, worked out from characters and seconds. A bill may round differently.

### How long the helper takes

The helper first made its groups one after another. Now it makes up to four at once. `helper_speed.py` timed both on v4 Flash.

| Five hard numbers | Average | Slowest |
|---|---|---|
| Spoken once, not checked | 3.1 s | 5.8 s |
| Helper, one group at a time | 7.5 s | 12.2 s |
| **Helper now, four groups at once** | **3.0 s** | **4.0 s** |

- Each number was timed once in each way, from Chennai on Dec 26, with the network included. This is a small sample.
- One group had to be recorded again in the one-at-a-time runs, and none in the four-at-once runs, which helped the faster version a little.
- The saved helper clips and their cost are the same either way. Times are in `results/helper-speed.jsonl`.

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

## The JavaScript helper

[safe_numbers.mjs](safe_numbers.mjs) does the same job on a Node server. `python test_js_helper.py` checks, for free, that it splits and rewrites
every sentence in our results the same way as the Python helper, reads digit words the same way, and joins audio into the same file.

We ran it for real on Dec 26 with Bulbul v4 Flash. Every group passed the first time, and the listener heard every digit:

| Number | Clip |
|---|---|
| 1111 2222 3333 4444 | [Listen](https://anbumannan.github.io/sodhanai/app/audio/js-helper-1.mp3) |
| 7777777 | [Listen](https://anbumannan.github.io/sodhanai/app/audio/js-helper-2.mp3) |

This is only two clips. The listener was not told the numbers, but had heard both many times in our other tests. We make no claim about its speed:
these two took 36 and 19 seconds on a slow connection. Results are in [results/js-helper.jsonl](results/js-helper.jsonl).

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

## The other products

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

## Cowork: every count right, but the summary was wrong

We gave Sarvam Cowork [our v4 Flash results](cowork/sodhanai_v4_flash.csv), 150 Tamil rows, and [five questions](cowork/questions.txt)
that need counting and filtering. [cowork_test.py](cowork_test.py) works out the right answers from the same file.

| Question | Right answer | Cowork |
|---|---|---|
| How many rows failed? | 37 | 37 |
| How many Tanglish rows failed? | 10 | 10 |
| Which category has the most failures? | kural | kural |
| How many failed rows are marked speech? | 22 | 22 |
| How many failed digits rows are marked speech? | 5 | 5 |

Then we asked for one short summary in Tamil. This is what it wrote ([summary.txt](cowork/summary.txt)):

> தோல்விகள் பெரும்பாலும் ஒலிபெயர்ப்புப் பிழைகளே — குறளில் சந்தி/எழுத்து மாற்றம், Tanglish ஆங்கிலச் சொற்கள் தமிழாக மாறியது, எண்களில் இடைவெளி/பூஜ்யம் விட்டுப்போனது; 37 தோல்விகளில் 22 பேச்சைக் கேட்டே உறுதி செய்யப்பட்டவை.

**Its main point is wrong.** It says the failures are mostly transcription errors, and that 22 of 37 were confirmed by listening.
In the file, those 22 are marked `speech`, which our question explained as the voice making the mistake. Only 7 are transcript
errors, and 8 are unsure. So trust the counts, and check the explanation against them.

Cowork is an app, so a person ran this once by hand and passed on the reply.

## Does it happen every time?

The nine digit sentences that had failed were recorded five more times on each model.
These were scored from transcripts, so a miss can come from Bulbul or from Saaras. Twenty of them were later
checked by ear in the [blind test](#blind-listening-test).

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

## Sarvam's own settings

| Setting | Result |
|---|---|
| Saaras `mode="verbatim"`, on 95 saved clips | 4.10.2 went from 1 of 10 to **10 of 10**. For a human voice, it fixed ₹10,05,00,050 and kept சாப்டியா. 1000 0000 0001 was still wrong every time |
| Bulbul `temperature=0.1`, five hard numbers | v4 Flash 3 of 25, v3 9 of 25. Normal settings: 4 and 9 |
| Bulbul `temperature=0.1, pace=0.8` | v4 Flash 7 of 25, v3 8 of 25 |

So verbatim mode helps with codes and casual speech, but no setting we tried fixes long numbers.
Results are in `results/settings-*.jsonl`. They were scored by script, not by ear.

## Run every test

Without `--go` (or `--plan` for the first one), these show the cost or try a few items.

| Command | What it runs |
|---|---|
| `python runner.py --plan`, then `--go` | 150 sentences on Bulbul v4 Flash. Add `--model v3` for v3 |
| `python text_tasks.py --go` | 30 questions for Sarvam 105B. Add `--main` for the main model |
| `python product_tests.py mayura --go` | One added product. Run it without a name to list them |
| `python language_test.py --go` | Numbers, amounts and a date in ten languages |
| `python workaround_test.py --go` | The same numbers as digits, spaced out and in words |
| `python settings_test.py safe --go` | Our fix for long numbers. `safe-languages` runs it in nine more languages. `listen` and `speak` test Sarvam's own settings |
| `python voice_agent_test.py --go` | 10 simulated calls to a Tamil Voice Agent, about ₹20. Make the agent first, from `voice_agent.json` |
| `python cowork_test.py` | Scores the answers Cowork gave. Free |
| `python build_report.py` | Rebuilds `docs/index.html` from the saved results. Free |

## Every file

| File | What it does |
|---|---|
| `cases.jsonl` | Test sentences and accepted answers |
| `sarvam_api.py` | API calls, retries, saved responses, usage log |
| `token_factory.py` | Token Factory calls: chat with Sarvam 105B, and decisions with Sarvam Prism |
| `normaliser.py` | Makes spoken and heard text comparable |
| `own_test.py` | Tests your own sentences and makes a results page |
| `action.yml`, `example_sentences.txt` | Lets other GitHub projects run that test on every push |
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
| `safe_numbers.mjs`, `package.json` | The same helper for JavaScript, and what `npm install` needs. |
| `reminder_example.py` | Three payment reminders, spoken as usual and with the helper |
| `make_packages.py`, `pyproject.toml` | Builds the small files that `pip` and `npm` install the helper from |
| `settings_test.py` | Tests the helper, and Sarvam's own settings |
| `voice_agent_test.py`, `voice_agent.json` | Tests a Tamil Voice Agent with simulated callers |
| `app.py`, `app_template.html`, `build_app.py` | The answer sheet: public page, and the local app that runs tests |
| `tamil.json` | Tamil wording for the Start, Play, Try it, Tips and blind test pages |
| `make_pages.py`, `doc_pages/` | Draws the printed pages for Document AI |
| `build_report.py` | Builds the report page in `docs/` from saved results (needs ffmpeg) |
| `issues.py`, `ISSUES.md` | Bug reports for Sarvam, made from the saved results |
| `recheck.py`, `recheck_audio/` | Sends the nine bug report requests again and says which look fixed |
| `helper_cost.py` | Counts what the helper costs, from saved answers |
| `helper_speed.py` | Times the helper with fresh calls |
| `blind_test.py` | Adds and counts answers from the blind listening test |
| `pyproject.toml` | Lets other projects install the helper |
| `cowork_test.py`, `cowork/` | The file and questions we gave Cowork, and the scoring |
| `ear_set.py`, `ear_set/` | Every clip a person judged, in one table with sound links |
| `labels.csv` | Failures labelled by listening: speech error or transcript error |
