"""Transcribe the human recordings listed in voice_clips.md with Saaras.

A person reads the same sentences Bulbul spoke. If Saaras gets the person right,
Saaras can handle that sentence. Put recordings in private/voice/ as 01.m4a and so on.
Needs ffmpeg.

    python voice_check.py
"""
import json
import re
import subprocess
import sys

from normaliser import judge, normalise
from runner import load_cases
from sarvam_api import ROOT, transcribe

sys.stdout.reconfigure(encoding="utf-8")


def clip_cases():
    """Read clip number -> case id from the table in voice_clips.md."""
    text = (ROOT / "voice_clips.md").read_text(encoding="utf-8")
    return dict(re.findall(r"^\| (\d\d) \| ([\w-]+) \|", text, flags=re.M))


def main():
    cases = {case["id"]: case for case in load_cases()}
    wav_folder = ROOT / "cache" / "voice"
    wav_folder.mkdir(parents=True, exist_ok=True)

    results = []
    for number, case_id in clip_cases().items():
        recording = next((ROOT / "private" / "voice").glob(f"{number}.*"), None)
        if not recording:
            continue
        wav = wav_folder / f"{number}.wav"
        if not wav.exists():  # -map_metadata -1 removes phone details such as time and place
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(recording), "-map_metadata", "-1",
                            "-ac", "1", "-ar", "16000", str(wav)], check=True)
        case, heard = cases[case_id], transcribe(wav, "human")
        result = judge(heard, case["accepted_answers"])
        results.append({"id": case_id, "category": case["category"], "model": "human", "result": result,
                        "spoken_text": case["spoken_text"], "accepted_answers": case["accepted_answers"],
                        "heard": heard, "heard_normalised": normalise(heard),
                        "audio": wav.relative_to(ROOT).as_posix()})
        print(f"{result.upper()} {case_id}\n  read:  {case['spoken_text']}\n  heard: {heard}")

    if not results:
        sys.exit("No recordings found in private/voice/.")
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
    (ROOT / "results" / "human.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
