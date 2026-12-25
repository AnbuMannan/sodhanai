# Sodhanai (சோதனை)

A stress test for Sarvam AI in real Tamil. It is a stress test, **not a benchmark**.

**Status:** Day 1 of the Sarvam Year-End Hackathon (Dec 25-29, 2026). Work in progress.

## The idea

1. **Bulbul** speaks a Tamil test sentence.
2. **Saaras** listens to that audio and writes down what it heard.
3. A normaliser compares the two, so ₹5,00,000 and ஐந்து லட்சம் count as the same.
4. Failures go into a report with playable audio.

The test sentences cover money, dates and times, long digit strings, Tamil Nadu place names, Tanglish and Thirukkural.

## Run it

Needs Python 3.10+ and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```
pip install -r requirements.txt
cp .env.example .env          # then paste your key into .env
python test_normaliser.py     # free, no API calls
python runner.py --plan       # shows cost and what is already saved
python runner.py --limit 5
```

Every API response is saved in `cache/`, so running the same case again costs nothing.

## First results (Day 1)

> **Not yet checked by ear.** A failure below may come from Bulbul, Saaras or our checker.

150 cases on Bulbul v4 Flash with Saaras v4, one clip each.

| Category | Pass | Sounds alike | Fail |
|---|---|---|---|
| Money | 23 | 0 | 2 |
| Dates and times | 24 | 0 | 1 |
| Digits | 17 | 0 | 8 |
| Place names | 24 | 0 | 1 |
| Tanglish | 15 | 0 | 10 |
| Thirukkural | 6 | 4 | 15 |
| **Total** | **109** | **4** | **37** |

Every result is in [results/flash.jsonl](results/flash.jsonl).

## Files

| File | What it does |
|---|---|
| `cases.jsonl` | Test sentences and accepted answers |
| `sarvam_api.py` | API calls, retries, saved responses, usage log |
| `normaliser.py` | Makes spoken and heard text comparable |
| `runner.py` | Runs the cases and prints pass or fail |

## Limits

- A failure can come from Bulbul, from Saaras or from our checker. Failures are labelled by ear before any claim is made.
- "Sounds alike" means the heard spelling differs but sounds the same in everyday Tamil, such as கசடறக் and கசடரக். It is counted apart from failures.
- A pass does not prove perfect audio, because Saaras may correct a small slip.
- Bulbul's output varies, so one clip is one sample.

## Sources

Thirukkural lines are public classic text, checked against [tk120404/thirukkural](https://github.com/tk120404/thirukkural).

## About

New project, started on Dec 25, 2026 for this hackathon. Built by Anbalagan Mannan
([X](https://x.com/AnbalaganMannan), [LinkedIn](https://www.linkedin.com/in/anbalagan-mannan/)) with help from Claude Code.
