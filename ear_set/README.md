# Tamil clips judged by a person

114 short Tamil clips, each with the sentence, the sound, what Saaras v4 wrote, and whether the **voice** said it correctly.
[clips.csv](clips.csv) opens in Excel, Google Sheets or any code. Made by `ear_set.py` from the saved results.

| The voice was | Clips | Use them to |
|---|---|---|
| Right | 53 | Test speech to text. Saaras v4 wrote 28 of these wrong |
| Wrong | 45 | Test whether a checker notices a wrong voice |
| Unsure | 16 | Leave out, or listen again |

## Test a speech-to-text model

1. Keep the rows where `voice` is `right`.
2. Send each `audio` clip to the model.
3. The answer is right if it contains one of the texts in `accepted`, split at the ` | ` signs. Write numbers one way first, because
   ₹5,00,000 and ஐந்து லட்சம் are the same. `judge()` in [normaliser.py](../normaliser.py) does this.

## Columns

| Column | What it holds |
|---|---|
| `clip`, `audio` | A name, and a link to an MP3 copy. Our tests used the original WAV |
| `source`, `bulbul` | Bulbul, Bulbul with our helper, or a person, and which Bulbul model |
| `category`, `sentence`, `accepted` | The kind of sentence, its text, and what must come back |
| `voice` | `right`, `wrong` or `unsure`: what the listener decided |
| `saaras_wrote`, `saaras` | What Saaras v4 wrote in its default mode, and our checker's result |
| `note` | What the listener heard, if they wrote it down |

## Please know

- **This is not a fair sample.** Most clips are here because something went wrong, so do not read a rate for Bulbul or Saaras from it.
- One Tamil speaker judged the clips. The 5 clips marked `person` are that speaker reading aloud, so they count as `right`.
- `right` means the listener heard nothing wrong. For Thirukkural lines, small sound differences are easy to miss.
- Many clips repeat the same few long numbers.
- The table is under the [MIT licence](../LICENSE). The licence does not cover the audio: it is output from Sarvam's Bulbul, or the
  author's own voice.
