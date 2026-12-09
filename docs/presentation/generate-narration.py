#!/usr/bin/env python3
"""Generate the narration of the presentation with ElevenLabs: one MP3 per slide in audio/.

    export ELEVENLABS_API_KEY=...            # your key; never stored or printed by this script
    export ELEVENLABS_VOICE_ID=...           # your own (cloned) voice; default Alice
    export ELEVENLABS_VOICE_MITCHELL=...     # optional: one voice per "speaker" in narration.js
    python3 presentation/generate-narration.py            # all slides
    python3 presentation/generate-narration.py 03 07      # only these slides

The text comes from narration.js (the same text the deck can show as captions); PRONOUNCE says how
abbreviations and numbers are spoken. Optional: ELEVENLABS_MODEL, ELEVENLABS_FORMAT, ELEVENLABS_SETTINGS
(JSON). Existing files are kept unless you name the slide or set FORCE=1. Only the narration text is
sent to ElevenLabs.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY = os.environ.get("ELEVENLABS_API_KEY", "")
VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "Xb7hH8MSUJpSbSDYk0k2")   # Alice
MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
FORMAT = os.environ.get("ELEVENLABS_FORMAT", "mp3_44100_128")
SETTINGS = json.loads(os.environ.get("ELEVENLABS_SETTINGS", "") or
                      '{"stability": 0.55, "similarity_boost": 0.75, "style": 0.25, "use_speaker_boost": true}')
STITCH = not MODEL.startswith(("eleven_v3", "eleven_v4"))   # previous_text/next_text: older models only

# how the voice says what the slide writes (longest first)
PRONOUNCE = {
    "Simpl-Open 4.1": "Simple Open four point one", "Simpl-Open": "Simple Open", "Simpl-Live": "Simple Live",
    "Simpl": "Simple", "code.europa.eu": "code dot europa dot E-U", "EU Login": "E-U Login", "STACKIT": "Stack it", "EDC 1.0": "E-D-C one point oh", "EDC": "E-D-C", "READMEs": "read-me files",
    "mutual TLS": "mutual T-L-S", "Argo CD": "Argo C-D", "OVH": "O-V-H", "tier-2": "tier two", "4.0": "four point oh", "4.1": "four point one",
    "279": "two hundred and seventy-nine", "335": "three hundred and thirty-five", "387": "three hundred and eighty-seven",
    "87 percent": "eighty-seven percent", "700 critical": "seven hundred critical", "81 images": "eighty-one images", "69 percent": "sixty-nine percent", "40 percent": "forty percent", "28 gigabytes": "twenty-eight gigabytes", "32 gigabytes": "thirty-two gigabytes",
    "2024": "twenty twenty-four", "2025": "twenty twenty-five", "2026": "twenty twenty-six", "2030": "twenty thirty", "2027": "twenty twenty-seven", "2035": "twenty thirty-five", "RSA": "R-S-A", "2 December": "the second of December", "NSA": "N-S-A", "AI labs": "A-I labs", "Java 25": "Java twenty-five", "EU": "E-U", "CPU": "C-P-U", "PostgreSQL": "Postgres",
}
RULES = [(re.compile(r"(?<![\w-])" + re.escape(k) + r"(?![\w])"), v)
         for k, v in sorted(PRONOUNCE.items(), key=lambda kv: -len(kv[0]))]


def spoken(text):
    for rx, v in RULES:
        text = rx.sub(v, text)
    return text


def slides():
    src = (HERE / "narration.js").read_text()
    return json.loads(src[src.index("["): src.rindex("]") + 1])


def voice_for(slide):
    speaker = slide.get("speaker", "")
    return os.environ.get(f"ELEVENLABS_VOICE_{speaker.upper()}", "") if speaker else ""


def speak(text, previous, following, voice=""):
    body = {"text": text, "model_id": MODEL, "voice_settings": SETTINGS, "language_code": "en"}
    if not STITCH:
        previous = following = ""
    if previous:
        body["previous_text"] = previous      # keeps the intonation continuous between slides
    if following:
        body["next_text"] = following
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice or VOICE}?output_format={FORMAT}",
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
            audio = speak(spoken(s["text"]), spoken(all_slides[i - 1]["text"]) if i else "",
                          spoken(all_slides[i + 1]["text"]) if i + 1 < len(all_slides) else "", voice_for(s))
        except urllib.error.HTTPError as e:
            sys.exit(f"{target.name}: HTTP {e.code} {e.read().decode(errors='replace')[:300]}")
        target.write_bytes(audio)
        print(f"{target.name}: {len(audio) // 1024} KB, {len(s['text'])} characters, {s.get('speaker', 'default voice')}")


if __name__ == "__main__":
    main()
