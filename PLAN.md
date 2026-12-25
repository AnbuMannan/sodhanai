# Sodhanai (சோதனை) - Plan

A stress test (not a benchmark) for Sarvam AI in real Tamil.
Track: Beta Testers. Solo entry. Written Dec 24, 2026, before the start gate. No project code exists yet.

**Core loop:** Bulbul speaks a Tamil test case -> Saaras transcribes the audio -> normalise and compare -> static report with playable failure clips and top fixes for Sarvam.

## 1. Gates

| Gate | When | Rule |
|---|---|---|
| Start | Dec 25, 00:00 IST | No code, keyed API calls or commits before this |
| Safety check | Dec 25, 20:00 IST | Beta access has arrived. Only if it does not work with our key by then: stop and decide on the fallback project |
| Big run | Before every large run | Show calls, estimated cost and cache status, then wait for a go |
| Submit | Dec 29, 21:00 IST | Final submission. Do not rely on Dec 30 |

## 2. API facts

Read from official Sarvam docs on Dec 24, 2026. "Docs" means documented but not yet tested by us.

### Bulbul (text to speech)

| Item | Value | Status |
|---|---|---|
| Endpoint | `POST https://api.sarvam.ai/text-to-speech`, JSON body | Docs |
| Public models | `bulbul:v4-flash` (latest), `bulbul:v3` (used if `model` is omitted) | Docs |
| Sarvam's latest TTS model (beta) | Early access until Dec 30. ID is read from local `.env` (`BETA_TTS_MODEL`), never written in this repo | Not tested yet |
| Required fields | `text` (max 2,500 characters), `language_code` (`ta-IN`) | Docs |
| Main options | `model`, `speaker`, `temperature` (0.01-1.0, default 0.6), `pace`, `enable_preprocessing` (default false), `output_audio_codec` (default wav), `speech_sample_rate` (default 22050) | Docs |
| Response | `{request_id, audios: [base64]}` | Docs |
| Voices | v3 and v4 Flash use different speaker IDs; a wrong one returns 400. Tamil v4 IDs include `gokul_ta_narration`, `vijay_ta_narration`, `nila_ta_customer`, `thenmozhi_ta_customer` | Docs |
| Price, pay as you go | v4 Flash Rs 2.00, v3 Rs 3.00 per 1,000 characters, excluding GST | Docs |
| Rate limit, pay as you go | 150 requests/min | Docs |

### Saaras (speech to text)

| Item | Value | Status |
|---|---|---|
| Endpoint | `POST https://api.sarvam.ai/speech-to-text`, multipart form | Docs |
| Model | `saaras:v4` (`saaras:v3` is legacy) | Docs |
| Fields | `file` (required), `model`, `language_code` (`ta-IN`), `mode`, `keyterms`, `timestamp_granularity` | Docs |
| Modes | `transcribe` (numbers as digits), `verbatim` (numbers as words), `codemix`, `translit`, `translate` | Docs |
| Response | `{request_id, transcript, language_code, ...}` | Docs |
| Limit | 30 seconds of audio per REST request | Docs |
| Input formats | wav, mp3, m4a, ogg/opus, amr and others, so phone recordings should work | Docs |
| Price, pay as you go | Rs 0.49 per minute, billed per second, excluding GST | Docs |
| Rate limit, pay as you go | 150 requests/min | Docs |

### Sarvam 105B (text tasks)

| Item | Value | Status |
|---|---|---|
| Endpoint | `POST /v1/chat/completions` | Verified working by Anbalagan, Dec 23. Docs now call v1 **legacy** |
| Endpoint we will use | `POST /v2/chat/completions`. Confirm with one tiny call before scaling; fall back to v1 if it fails | Docs |
| Models | `sarvam-105b` (reasoning on by default), `sarvam-105b-conversations` (no reasoning) | Docs |
| Price | Rs 10 per 1M input tokens, Rs 25 per 1M output (introductory, through end of 2026) | Docs |
| Rate limit, pay as you go | 60 requests/min | Docs |

### Errors

- Auth header is `api-subscription-key`. A bad key returns 403.
- Retry with backoff: 429, 500, 502, 503. Never retry 402 (out of credits), 400, 403 or 422.
- Exception: a 429 with code `seat_budget_exhausted_error` will not clear by retrying.

### Still unverified

1. That the beta model works with our key, and what it costs.
2. That 1 credit = Rs 1. Docs price in rupees; compare the dashboard balance before and after the first test.
3. That the account is on pay-as-you-go limits. Check Dashboard -> Rate Limits.
4. Whether beta audio clips and scores may be published. Asked Sarvam by email, no reply yet.
5. Real Tamil behaviour, such as how Saaras writes lakh/crore, dates and mixed speech.

### Sources

- https://docs.sarvam.ai/openapi/apis.json
- https://docs.sarvam.ai/api/getting-started/pricing
- https://docs.sarvam.ai/api/getting-started/rate-limits
- https://docs.sarvam.ai/api/getting-started/models
- https://docs.sarvam.ai/api/getting-started/errors-troubleshooting
- https://docs.sarvam.ai/api/api-guides-tutorials/models/bulbul
- https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/best-practices
- https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/overview
- https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/how-to/select-output-mode
- https://docs.sarvam.ai/api/token-factory/chat-completions

## 3. Cost estimate

Assumes about 60 characters and 6 seconds of audio per case. Replace with measured numbers after the 5-case test.

| Run | Calls | Estimate (before GST) |
|---|---|---|
| 5-case test, v4 Flash | 10 | about Rs 1 |
| 150 cases, v4 Flash + Saaras | 300 | about Rs 25 |
| 150 cases, v3 + Saaras | 300 | about Rs 34 |
| 150 cases, beta + Saaras | 300 | Unknown until the Day 1 balance check |
| 30 text tasks, 105B | 30 | under Rs 1 |
| 20 human clips, Saaras | 20 | about Rs 1 |

Reruns read from the disk cache and cost nothing.

## 4. Method choices that affect fairness

1. **`enable_preprocessing` ON for money/numbers, dates/times and phone/ID digits.** It is off by default, and leaving it off would test our setup, not Bulbul. A small set also runs with it OFF, labelled "preprocessing comparison" and never counted as a model failure.
2. **Label Tanglish carefully.** Sarvam docs say romanised Tamil lowers quality and recommend Tamil script plus English words. Approved: run some cases as pairs, romanised and recommended form, so we measure the gap instead of reporting a known limit as a discovery.
3. **Never send `keyterms`.** It would hint the answers to Saaras.
4. **Same settings for every Bulbul model.** Voices differ by model, so part of any old-vs-beta gap may be the voice. State this in the report.
5. **Bulbul output varies between runs.** Repeat failed cases (proposal: 3 times) to separate steady failures from one-off ones. Show the cost first.
6. **A round trip cannot say which side failed.** Human clips plus manual labels separate speech errors from recognition errors. Saaras may also silently repair bad speech, so passes are not proof of good audio.
7. **Judge the normaliser first.** Show examples before the full run. Always keep the raw transcript beside the normalised one.

## 5. Planned files

```
cases.jsonl        150 cases: id, category, spoken_text, accepted_answers
text_tasks.jsonl   30 exact-answer tasks for Sarvam 105B
sarvam_api.py      the three API calls, retry, disk cache, usage log
normaliser.py      digits, number words, punctuation, spacing, variants
runner.py          runs cases, human clips and text tasks
report.py          builds the static page
human/             phone recordings
cache/             saved API responses
docs/              report page and failure clips (GitHub Pages)
labels.csv         failures to label by ear
```

Plain `requests` rather than the SDK, so the endpoints are easy to see and a beta model name needs no SDK update.

## 6. Day 1 checklist (Dec 25, about 4 hours)

Starts when Anbalagan messages on Dec 25 IST.

1. Beta docs check: model ID, voices, limits, publishing rules.
2. `git init`, with `.env` in `.gitignore` from the start. Set the GitHub noreply address for commits.
3. Anbalagan pastes the API key and beta model ID into local `.env`. Confirm git ignores it.
4. Note the credit balance and account rate limits.
5. One Bulbul -> Saaras test. Listen to the audio.
6. Recheck the balance and work out the real cost.
7. Write the first 40 cases. Anbalagan reviews the Tamil.
8. Run 5 cases and show the real outputs.
9. Create the public repo `AnbuMannan/sodhanai`, push commit 1, leaderboard Started.
10. One tiny `/v2/chat/completions` call before any text-task run.
11. One beta test call, with its own balance check.
12. **20:00 IST: safety check.** Beta call must have worked by now.

## 7. Days 2 to 5

| Day | Work | Done when |
|---|---|---|
| Dec 26 (~5h) | Runner, cache, normaliser, 150 cases, text tasks, first full run | Normaliser examples approved, results saved, commit 2, post 1 material |
| Dec 27 (~5h) | Beta run, human clips, report page, deploy | Live link works, commit 3, leaderboard Building |
| Dec 28 (~2h) | 30+ labels, fix checker errors, feedback form | Labels in report, commit 4 |
| Dec 29 (~2h) | README, 2-minute video, post 2, submit | Submitted by 21:00 IST, commit 5, leaderboard Shipped |

## 8. Risks

| Risk | Response |
|---|---|
| Beta model name or preview link leaks | Kept only in `.env`; before every commit, search the files being committed for both |
| Checker marks good answers wrong | Review normaliser examples first; "checker error" is a label |
| Fewer than 30 failures to label | Pool failures from all models, then add spot-checked passes, reported separately |
| Beta results cannot be published | Public report stands on public models alone; beta findings go privately to Sarvam |
| Time runs out | Cut in this order: preprocessing comparison, repeat runs, v3 run |

## 9. Decisions (approved Dec 24)

- **Repo:** public, `AnbuMannan/sodhanai`. Commits use the GitHub noreply address.
- **Models compared:** `bulbul:v4-flash` (main old), `bulbul:v3` (second old), "latest TTS model (beta)". Cache all.
- **Beta naming:** in all public material call it "Sarvam's latest TTS model". Never share its name, its ID or the preview docs link.
- **Beta publishing:** beta audio, scores and comparisons stay local and are shared privately with the Sarvam team. The public report covers the method and public models only, unless Sarvam gives written permission.
- **Tanglish:** paired cases approved.
- **Human clips:** about 20, recorded Dec 26, each under 30 seconds. May be public.
- **Large runs:** none without an explicit go.

## 10. Still open

- Permission to publish beta audio and scores: asked, no reply yet.
- Beta price: to be measured.
- Real value of 1 credit: settled by the Day 1 balance check.
