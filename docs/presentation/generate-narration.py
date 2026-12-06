#!/usr/bin/env python3
"""Generate the narration of the presentation with ElevenLabs: one MP3 per slide in audio/.

    export ELEVENLABS_API_KEY=...            # your key; never stored by this script
    python3 presentation/generate-narration.py            # all slides
    python3 presentation/generate-narration.py 03 07      # only these slides

The text comes from narration.js (the same text the deck shows as captions).
Voice: ELEVENLABS_VOICE_ID, default Alice (multilingual v2). Existing files are kept unless
you name the slide or set FORCE=1. Only the narration text is sent to ElevenLabs.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "Xb7hH8MSUJpSbSDYk0k2")   # Alice
MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
SETTINGS = {"stability": 0.55, "similarity_boost": 0.75, "style": 0.25, "use_speaker_boost": True}


def slides():
    src = (HERE / "narration.js").read_text()
    return json.loads(src[src.index("["): src.rindex("]") + 1])


def speak(text, previous, following):
    body = {"text": text, "model_id": MODEL, "voice_settings": SETTINGS}
    if previous:
        body["previous_text"] = previous      # keeps the intonation continuous between slides
    if following:
        body["next_text"] = following
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}?output_format=mp3_44100_128",
        data=json.dumps(body).encode(),
        headers={"xi-api-key": KEY, "Content-Type": "application/json", "Accept": "audio/mpeg"},
        method="POST")
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def main():
    if not KEY:
        sys.exit("ELEVENLABS_API_KEY is not set (export it first; this script does not read .env files).")
    only = set(sys.argv[1:])
    all_slides = slides()
    out = HERE / "audio"
    out.mkdir(exist_ok=True)
    for i, s in enumerate(all_slides):
        nr = s["id"][:2]
        target = out / f"{nr}.mp3"
        if only and nr not in only:
            continue
        if target.exists() and not only and not os.environ.get("FORCE"):
            print(f"{target.name}: kept")
            continue
        try:
            audio = speak(s["text"], all_slides[i - 1]["text"] if i else "",
                          all_slides[i + 1]["text"] if i + 1 < len(all_slides) else "")
        except urllib.error.HTTPError as e:
            sys.exit(f"{target.name}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
        target.write_bytes(audio)
        print(f"{target.name}: {len(audio) // 1024} KB, {len(s['text'])} characters")


if __name__ == "__main__":
    main()
