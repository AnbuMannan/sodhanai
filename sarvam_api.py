"""The Sarvam API calls, one function per product. Token Factory has its own file, token_factory.py.

Every response is saved to disk. Asking for the same thing again costs nothing.
"""
import base64
import hashlib
import json
import os
import threading
import time
import wave
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).parent
# Inside this repository, files are saved next to the code. When the helper is installed in another project,
# they go into a sodhanai_files folder there, and the key comes from that project's .env or environment.
INSTALLED = not (ROOT / "cases.jsonl").exists()
FILES = Path.cwd() / "sodhanai_files" if INSTALLED else ROOT
BASE_URL = "https://api.sarvam.ai"
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}

# Pay-as-you-go list prices in rupees, before GST (docs, Dec 2026).
TTS_PRICE_PER_1000_CHARS = {"flash": 2.00, "v3": 3.00}
STT_PRICE_PER_MINUTE = 0.49
TEXT_PRICE_PER_1000_CHARS = {"translate": 2.00, "transliterate": 2.00, "text-lid": 0.35}
DICTATE_PRICE_PER_MINUTE = 0.50
PARSE_PRICE_PER_PAGE = 0.50
DUBBING_PRICE_PER_MINUTE = 40
DUBBING_VOICE = "shubh"


def _load_env():
    env_file = (Path.cwd() if INSTALLED else ROOT) / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.partition("=")
            if separator and not name.strip().startswith("#"):
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


_load_env()

# The early-access model ID lives only in .env. Its files stay in private/.
TTS_MODELS = {
    "flash": {"model": "bulbul:v4-flash", "speaker": "gokul_ta_narration"},
    "v3": {"model": "bulbul:v3", "speaker": "gokul"},
    "beta": {"model": os.environ.get("BETA_TTS_MODEL", ""), "speaker": "gokul_ta_narration"},
}

# v3 speaks every language with one voice. Each v4 Flash voice belongs to one language.
FLASH_VOICES = {
    "hi-IN": "roopa_hi_narration",
    "bn-IN": "arnab_bn_conversation",
    "te-IN": "tarun_te_narration",
    "kn-IN": "chaitra_kn_narration",
    "ml-IN": "sreejith_ml_customer",
    "mr-IN": "soham_mr_narration",
    "gu-IN": "bhavik_gu_conversation",
    "pa-IN": "harpreet_pa_narration",
    "od-IN": "debasish_or_narration",
    "ta-IN": "gokul_ta_narration",
}


class ApiError(Exception):
    pass


_thread = threading.local()
_log_lock = threading.Lock()


def _session():
    """One open connection per worker, so each call skips the slow connection setup."""
    if not hasattr(_thread, "session"):
        _thread.session = requests.Session()
    return _thread.session


def _hide_secrets(text):
    for name in ("SARVAM_API_KEY", "BETA_TTS_MODEL"):
        if os.environ.get(name):
            text = text.replace(os.environ[name], f"<{name}>")
    return text


def _post(path, **kwargs):
    return _call("post", path, **kwargs)


def _call(method, path, **kwargs):
    if os.environ.get("SODHANAI_OFFLINE"):  # the local app sets this to count new calls for free
        raise ApiError("Not saved yet")
    key = os.environ.get("SARVAM_API_KEY")
    if not key:
        raise ApiError("SARVAM_API_KEY is empty. Paste it into .env")
    for attempt in range(5):
        try:
            response = _session().request(
                method, BASE_URL + path, headers={"api-subscription-key": key}, timeout=90, **kwargs
            )
        except requests.ConnectionError:    # internet dropped
            if attempt == 4:
                raise ApiError("No connection to api.sarvam.ai")
            time.sleep(2**attempt)
            continue
        except requests.Timeout:            # may have been billed, so do not repeat it
            raise ApiError("No reply within 90 seconds")
        if response.ok:
            return response.json()
        if response.status_code not in RETRY_STATUSES or attempt == 4:
            raise ApiError(f"{response.status_code}: {_hide_secrets(response.text[:500])}")
        time.sleep(float(response.headers.get("Retry-After") or 2**attempt))


def _cache_path(label, kind, request):
    folder = FILES / ("private/cache" if label == "beta" else "cache") / kind
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(request, sort_keys=True, ensure_ascii=False)
    return folder / hashlib.sha256(text.encode("utf-8")).hexdigest()[:20]


def _save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def _log_usage(label, kind, amount, unit, rupees):
    folder = FILES / ("private" if label == "beta" else "results")
    folder.mkdir(parents=True, exist_ok=True)
    entry = {"time": datetime.now().isoformat(timespec="seconds"), "model": label,
             "kind": kind, "amount": amount, "unit": unit, "estimated_rupees": rupees}
    with _log_lock, open(folder / "usage.jsonl", "a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")


def _seconds(audio_path):
    with wave.open(str(audio_path)) as audio:
        return audio.getnframes() / audio.getframerate()


def _speak_request(text, label, preprocess, take, language="ta-IN", speaker=None, settings=None):
    request = {"text": text, "language_code": language, "enable_preprocessing": preprocess,
               **TTS_MODELS[label], **(settings or {})}  # settings: temperature, pace
    if speaker:
        request["speaker"] = speaker
    # take > 1 asks for a fresh recording of the same text
    return request, _cache_path(label, "tts", {**request, "take": take}).with_suffix(".wav")


def is_spoken(text, label, preprocess=False, take=1, settings=None):
    return _speak_request(text, label, preprocess, take, settings=settings)[1].exists()


def speak(text, label, preprocess=False, take=1, language="ta-IN", speaker=None, settings=None):
    """Text to speech. Returns the path of the saved wav file."""
    request, audio_path = _speak_request(text, label, preprocess, take, language, speaker, settings)
    if not request["model"]:
        raise ApiError("BETA_TTS_MODEL is empty. Paste it into .env")
    if not audio_path.exists():
        response = _post("/text-to-speech", json=request)
        audio = base64.b64decode(response.pop("audios")[0])
        _save_json(audio_path.with_suffix(".json"), response)
        audio_path.write_bytes(audio)
        price = TTS_PRICE_PER_1000_CHARS.get(label)
        _log_usage(label, "tts", len(text), "characters", price and round(len(text) * price / 1000, 4))
    return audio_path


def transcribe(audio_path, label, mode="transcribe", language="ta-IN"):
    """Speech to text with Saaras v4. Returns the transcript."""
    audio = Path(audio_path).read_bytes()
    request = {"model": "saaras:v4", "language_code": language, "mode": mode}
    path = _cache_path(label, "stt", {**request, "audio": hashlib.sha256(audio).hexdigest()})
    path = path.with_suffix(".json")
    if not path.exists():
        files = {"file": (Path(audio_path).name, audio, "audio/wav")}
        _save_json(path, _post("/speech-to-text", data=request, files=files))
        seconds = _seconds(audio_path)
        _log_usage(label, "stt", round(seconds, 2), "seconds",
                   round(seconds * STT_PRICE_PER_MINUTE / 60, 4))
    return json.loads(path.read_text(encoding="utf-8"))["transcript"]


def _text_api(name, request):
    """The short-text APIs share one shape: send JSON, get JSON, pay per character."""
    path = _cache_path("public", name, request).with_suffix(".json")
    if not path.exists():
        _save_json(path, _post(f"/{name}", json=request))
        characters = len(request["input"])
        price = TEXT_PRICE_PER_1000_CHARS[name]
        _log_usage(request.get("model", name), name, characters, "characters", round(characters * price / 1000, 4))
    return json.loads(path.read_text(encoding="utf-8"))


def translate(text, model):
    """Tamil to English with mayura:v1 or sarvam-translate:v1."""
    request = {"input": text, "source_language_code": "ta-IN", "target_language_code": "en-IN",
               "model": model, "mode": "formal"}
    return _text_api("translate", request)["translated_text"]


def transliterate(text):
    """Write romanised Tamil in Tamil script."""
    request = {"input": text, "source_language_code": "en-IN", "target_language_code": "ta-IN"}
    return _text_api("transliterate", request)["transliterated_text"]


def identify_language(text):
    """Returns (language code, script code)."""
    reply = _text_api("text-lid", {"input": text})
    return reply["language_code"], reply["script_code"]


def dictate(audio_path):
    """Dictate returns two texts: transcript (words as heard) and text (tidied up)."""
    audio = Path(audio_path).read_bytes()
    request = {"language_code": "ta-IN"}
    path = _cache_path("public", "dictate", {**request, "audio": hashlib.sha256(audio).hexdigest()})
    path = path.with_suffix(".json")
    if not path.exists():
        files = {"file": (Path(audio_path).name, audio, "audio/wav")}
        _save_json(path, _post("/v2/dictate", data=request, files=files))
        seconds = _seconds(audio_path)
        _log_usage("dictate", "dictate", round(seconds, 2), "seconds",
                   round(seconds * DICTATE_PRICE_PER_MINUTE / 60, 4))
    return json.loads(path.read_text(encoding="utf-8"))


def parse_page(image_path):
    """Read one page image with Document AI Parse. Returns the raw result."""
    image = Path(image_path).read_bytes()
    request = {"language": "ta-IN", "output_format": "md"}
    path = _cache_path("public", "doc-ai", {**request, "image": hashlib.sha256(image).hexdigest()})
    path = path.with_suffix(".json")
    if not path.exists():
        files = {"file": (Path(image_path).name, image, "image/png")}
        job = _post("/doc-ai/v1/job/parse", data=request, files=files)["job_id"]
        _log_usage("document-ai", "parse", 1, "pages", PARSE_PRICE_PER_PAGE)
        for _ in range(60):
            status = _call("get", f"/doc-ai/v1/job/{job}/status")["status"]
            if status in ("completed", "partially_completed"):
                break
            if status in ("failed", "rejected"):
                raise ApiError(f"Document AI job {status}")
            time.sleep(5)
        else:
            raise ApiError("Document AI job took over 5 minutes")
        _save_json(path, _call("get", f"/doc-ai/v1/job/{job}/results"))
    return json.loads(path.read_text(encoding="utf-8"))


def dub(audio_path, target, source="ta-IN"):
    """Dub one audio file with a preset voice (no voice cloning). Returns {export type: file path}."""
    audio = Path(audio_path).read_bytes()
    request = {"src_lang": source, "target_langs": [target], "voice_cloning": False, "voice_id": DUBBING_VOICE, "num_speakers": 1,
               "export_options": ["audio", "srt"]}
    path = _cache_path("public", "dubbing", {**request, "audio": hashlib.sha256(audio).hexdigest()})
    done = path.with_suffix(".json")
    started = path.with_suffix(".job")  # remember a paid job, so a rerun picks it up
    if not done.exists():
        if not started.exists():
            job = _post("/dubbing/jobs", json=request)["data"]
            upload = requests.put(job["upload_url"], data=audio, timeout=90,
                                  headers={"Content-Type": "audio/wav", "x-ms-blob-type": "BlockBlob"})
            if not upload.ok:
                raise ApiError(f"Upload failed: {upload.status_code}")
            _call("post", f"/dubbing/jobs/{job['job_id']}/start")
            path.parent.mkdir(parents=True, exist_ok=True)
            started.write_text(job["job_id"], encoding="utf-8")
            seconds = _seconds(audio_path)
            _log_usage("dubbing", "dubbing", round(seconds), "seconds",
                       round(round(seconds) * DUBBING_PRICE_PER_MINUTE / 60, 2))
        job_id = started.read_text(encoding="utf-8")
        for _ in range(60):
            exports = _call("get", f"/dubbing/jobs/{job_id}/export-status")["data"]["exports"]
            if len(exports) >= 2 and all(e["status"] != "in_progress" for e in exports):
                break
            if _call("get", f"/dubbing/jobs/{job_id}/live-status")["data"]["status"] == "failed":
                raise ApiError("Dubbing job failed")
            time.sleep(5)
        else:
            raise ApiError("Dubbing took over 5 minutes. Run it again to pick up the same job")
        files = {}
        for export in exports:
            if export["status"] != "completed":
                raise ApiError(f"Dubbing export {export['export_type']} {export['status']}")
            kind = "srt" if export["export_type"] == "srt" else "wav"
            reply = requests.get(export["download_url"], timeout=90)
            reply.raise_for_status()
            path.with_suffix(f".{kind}").write_bytes(reply.content)
            files[kind] = path.with_suffix(f".{kind}").name
        _save_json(done, files)
    return {kind: path.parent / name for kind, name in json.loads(done.read_text(encoding="utf-8")).items()}
