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

## Files

| File | What it does |
|---|---|
| `cases.jsonl` | Test sentences and accepted answers |
| `sarvam_api.py` | API calls, retries, saved responses, usage log |
| `normaliser.py` | Makes spoken and heard text comparable |
| `runner.py` | Runs the cases and prints pass or fail |

## Limits

- A failure can come from Bulbul, from Saaras or from our checker. Failures are labelled by ear before any claim is made.
- A pass does not prove perfect audio, because Saaras may correct a small slip.
- Bulbul's output varies, so one clip is one sample.

## About

New project, started on Dec 25, 2026 for this hackathon. Built by Anbalagan Mannan
([X](https://x.com/AnbalaganMannan), [LinkedIn](https://www.linkedin.com/in/anbalagan-mannan/)) with help from Claude Code.
