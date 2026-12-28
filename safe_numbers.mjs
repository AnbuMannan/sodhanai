// The number helper for JavaScript. It does the same job as safe_numbers.py. Node 20 or later, nothing to install.
//
//   node --env-file=.env safe_numbers.mjs "கணக்கு எண் 1111 2222 3333 4444." out.wav
//
//   npm install https://anbumannan.github.io/sodhanai/sodhanai-0.1.1.tgz
//   import { speakSafely } from "sodhanai";  // or from "./safe_numbers.mjs" if you copy this file
//   const { audio, groups, ok } = await speakSafely("கணக்கு எண் 1111 2222 3333 4444.");
//
// Run it on your server. Never put your Sarvam key in a web page, where every visitor can read it.
import { writeFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";

const API = "https://api.sarvam.ai";
const TRIES = 4;
const PAUSE = 0.2;  // seconds between groups
const SIGNS = { "¼": "கால்", "½": "அரை", "¾": "முக்கால்" };
const DIGIT_WORDS = {
  "பூஜ்ஜியம்": 0, "பூஜ்யம்": 0, "பூஜியம்": 0, "பூஜ்ஜ்ஜியம்": 0, "சைபர்": 0, "ஒன்று": 1, "ஒண்ணு": 1, "இரண்டு": 2, "ரெண்டு": 2,
  "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4, "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9,
  zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9 };
const VOICES = {  // each v4 Flash voice belongs to one language
  "ta-IN": "gokul_ta_narration", "hi-IN": "roopa_hi_narration", "bn-IN": "arnab_bn_conversation", "te-IN": "tarun_te_narration",
  "kn-IN": "chaitra_kn_narration", "ml-IN": "sreejith_ml_customer", "mr-IN": "soham_mr_narration", "gu-IN": "bhavik_gu_conversation",
  "pa-IN": "harpreet_pa_narration", "od-IN": "debasish_or_narration" };

// 7 digits or more, written together or with spaces or hyphens. Not an amount, a date such as 28-12-2026 or years such as 2026-2027
const DATE = String.raw`(?:\p{Nd}{1,2}-\p{Nd}{1,2}-\p{Nd}{4}|\p{Nd}{4}-\p{Nd}{1,2}-\p{Nd}{1,2}|(?:19|20)\p{Nd}{2}-(?:19|20)\p{Nd}{2})(?![\p{Nd}-])`;
const LONG_NUMBER = new RegExp(String.raw`(?<!\p{Nd})(?<!\p{Nd}[.,:/\-])(?<!\s-)(?<!^-)(?!${DATE})\p{Nd}(?:(?: (?!${DATE})|-)?\p{Nd}){6,}(?!\p{Nd}|[.,:/\-]\p{Nd})`, "gu");

/** Digits of every Indian script become 0 to 9. Each script keeps its ten digits together, starting at zero. */
export function asciiDigits(text) {
  return text.replace(/\p{Nd}/gu, char => {
    let value = 0;
    while (value < 9 && /\p{Nd}/u.test(String.fromCodePoint(char.codePointAt(0) - value - 1))) value++;
    return String(value);
  });
}

function timeInTamil(_, hourText, minute, half) {
  const hour = Number(asciiDigits(hourText));
  const part = half.toUpperCase() === "AM"
    ? hour === 12 ? "இரவு" : hour < 4 ? "அதிகாலை" : "காலை"
    : [12, 1, 2, 3].includes(hour) ? "மதியம்" : hour < 7 ? "மாலை" : "இரவு";
  return `${part} ${hour}:${minute}`;
}

/** Replace the signs Bulbul skips. 3¾ is left alone, because it is spoken correctly. English letters get "plus" for + and no Tamil words. */
export function rewrite(text) {
  if (/[A-Za-z]/.test(text) && !/[\u0B80-\u0BFF]/.test(text)) return text.replace(/\+(?=\p{Nd})/gu, "plus ");
  return text
    .replace(/\+(?=\p{Nd})/gu, "பிளஸ் ")
    .replace(/(?<!\p{Nd})[¼½¾]/gu, sign => SIGNS[sign])
    .replace(/(?<![\p{L}\p{N}_])(\p{Nd}{1,2}):(\p{Nd}\p{Nd}) ?(AM|PM)(?![\p{L}\p{N}_])/giu, timeInTamil);
}

/** True if a long number repeats a digit three or more times in a row, or uses only two different digits. */
export function needsCare(text) {
  return (text.match(LONG_NUMBER) || []).some(found => {
    const digits = asciiDigits(found).replace(/[ -]/g, "");
    return /(\d)\1\1/.test(digits) || new Set(digits).size <= 2;
  });
}

/**
 * "1111-2222" becomes ["1111", "2222"], "7777777" becomes ["777", "7777"] and "99999 99999" becomes ["9999", "999", "999"].
 * Groups of two to four digits stay as written. Longer ones, and single digits, are joined and split evenly.
 */
export function digitGroups(number) {
  const parts = [];
  for (const part of number.split(/[ -]/)) {
    const keep = part.length >= 2 && part.length <= 4, last = parts.at(-1);
    if (last && !keep && !last.keep) last.part += part;
    else parts.push({ part, keep });
  }
  const groups = [];
  for (let { part } of parts) {
    while (part.length > 4) {
      const size = part.length === 9 ? 3 : part.length >= 8 ? 4 : Math.floor(part.length / 2);
      groups.push(part.slice(0, size));
      part = part.slice(size);
    }
    groups.push(part);
  }
  return groups;
}

/** The sentence in speaking order, as [{ text, isNumber }]. */
export function splitText(text) {
  const pieces = [];
  let end = 0;
  for (const match of text.matchAll(LONG_NUMBER)) {
    pieces.push({ text: text.slice(end, match.index), isNumber: false });
    pieces.push(...digitGroups(asciiDigits(match[0])).map(group => ({ text: group, isNumber: true })));
    end = match.index + match[0].length;
  }
  pieces.push({ text: text.slice(end), isNumber: false });
  return pieces.map(p => ({ ...p, text: p.text.trim() })).filter(p => p.isNumber || /[\p{L}\p{N}_]/u.test(p.text));
}

/** The digits in a transcript. In Tamil every word must be a digit, so anything unexpected counts as a miss. */
export function digitsHeard(transcript, language = "ta-IN") {
  const text = asciiDigits(transcript.normalize("NFC").toLowerCase());
  if (language !== "ta-IN") return text.replace(/\D/g, "");
  return text.replace(/[^\p{L}\p{M}\p{N}\s]/gu, " ").split(/\s+/).filter(Boolean).map(word => DIGIT_WORDS[word] ?? word).join("");
}

function readWav(wav) {
  let format;
  for (let at = 12; at + 8 <= wav.length;) {
    const name = wav.toString("latin1", at, at + 4), size = wav.readUInt32LE(at + 4), start = at + 8;
    if (name === "fmt ") format = { channels: wav.readUInt16LE(start + 2), rate: wav.readUInt32LE(start + 4), bits: wav.readUInt16LE(start + 14) };
    if (name === "data") return { ...format, sound: wav.subarray(start, start + size) };
    at = start + size + (size % 2);
  }
  throw new Error("This is not a WAV file with sound");
}

/** Join WAV clips, with a short pause between them. */
export function joinWavs(wavs) {
  const clips = wavs.map(readWav), { channels, rate, bits } = clips[0], frame = channels * bits / 8;
  const pause = Buffer.alloc(Math.floor(PAUSE * rate) * frame);
  const sound = Buffer.concat(clips.flatMap((clip, i) => i ? [pause, clip.sound] : [clip.sound]));
  const header = Buffer.alloc(44);
  header.write("RIFF", 0); header.writeUInt32LE(36 + sound.length, 4); header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16); header.writeUInt16LE(1, 20); header.writeUInt16LE(channels, 22); header.writeUInt32LE(rate, 24);
  header.writeUInt32LE(rate * frame, 28); header.writeUInt16LE(frame, 32); header.writeUInt16LE(bits, 34);
  header.write("data", 36); header.writeUInt32LE(sound.length, 40);
  return Buffer.concat([header, sound]);
}

async function post(path, key, body) {
  const json = !(body instanceof FormData);
  for (let attempt = 0; ; attempt++) {
    const reply = await fetch(API + path, { method: "POST", signal: AbortSignal.timeout(90_000), body: json ? JSON.stringify(body) : body,
      headers: { "api-subscription-key": key, ...(json && { "Content-Type": "application/json" }) } });
    if (reply.ok) return reply.json();
    if (![408, 429, 500, 502, 503, 504].includes(reply.status) || attempt === 4) throw new Error(`Sarvam replied ${reply.status}: ${(await reply.text()).slice(0, 300)}`);
    await new Promise(done => setTimeout(done, 1000 * (Number(reply.headers.get("Retry-After")) || 2 ** attempt)));
  }
}

async function speak(text, { model, language, speaker, apiKey }) {
  const reply = await post("/text-to-speech", apiKey, { text, model, speaker, language_code: language, enable_preprocessing: true });
  return Buffer.from(reply.audios[0], "base64");
}

async function transcribe(wav, { language, apiKey }) {
  const form = new FormData();
  form.set("model", "saaras:v4");
  form.set("language_code", language);
  form.set("mode", language === "ta-IN" ? "verbatim" : "transcribe");
  form.set("file", new Blob([wav], { type: "audio/wav" }), "group.wav");
  return (await post("/speech-to-text", apiKey, form)).transcript;
}

/** Record one group until Saaras hears exactly these digits. */
async function speakGroup(group, options) {
  let wav;
  for (let tries = 1; tries <= TRIES; tries++) {
    wav = await speak([...group].join(" "), options);
    if (digitsHeard(await transcribe(wav, options), options.language) === group) return { wav, tries, ok: true };
  }
  return { wav, tries: TRIES, ok: false };
}

/**
 * Speak a sentence with its long numbers in small, checked groups. Four groups are made at the same time.
 * Returns { audio, groups, ok }. audio is a WAV file in a Buffer. If ok is false, do not use the clip.
 */
export async function speakSafely(text, { model = "bulbul:v4-flash", language = "ta-IN", speaker, workers = 4, apiKey = process.env.SARVAM_API_KEY } = {}) {
  if (!apiKey) throw new Error("Set SARVAM_API_KEY first");
  speaker ??= model === "bulbul:v4-flash" ? VOICES[language] : "gokul";
  if (!speaker) throw new Error(`Choose one of these languages: ${Object.keys(VOICES).join(", ")}`);
  const options = { model, language, speaker, apiKey };
  const pieces = splitText(language === "ta-IN" ? rewrite(text) : text);
  if (!pieces.length) throw new Error("There is nothing to say");
  const id = piece => `${piece.isNumber} ${piece.text}`;
  const waiting = [...new Map(pieces.map(piece => [id(piece), piece]))];  // 0000 0000 needs only one recording
  const made = new Map();
  await Promise.all(Array.from({ length: workers }, async () => {
    for (let next; (next = waiting.shift());) {
      const [name, piece] = next;
      made.set(name, piece.isNumber ? await speakGroup(piece.text, options) : { wav: await speak(piece.text, options), tries: 1, ok: true });
    }
  }));
  const groups = pieces.filter(p => p.isNumber).map(p => ({ group: p.text, tries: made.get(id(p)).tries, ok: made.get(id(p)).ok }));
  return { audio: joinWavs(pieces.map(p => made.get(id(p)).wav)), groups, ok: groups.every(g => g.ok) };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [text, file = "safe.wav", language = "ta-IN"] = process.argv.slice(2);
  if (!text) {
    console.log('node --env-file=.env safe_numbers.mjs "your sentence" out.wav ta-IN');
    process.exit(1);
  }
  const { audio, groups, ok } = await speakSafely(text, { language });
  for (const g of groups) console.log(`${g.ok ? "OK   " : "WRONG"} ${g.group}  (${g.tries} tries)`);
  await writeFile(file, audio);
  console.log(ok ? `Saved: ${file}` : `Saved: ${file}. Do not use this clip: at least one group is still wrong.`);
  process.exitCode = ok ? 0 : 1;
}
