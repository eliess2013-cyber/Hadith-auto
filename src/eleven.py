"""Voix ElevenLabs « Mohammed » (narration fluide, noms et ﷺ prononcés en arabe).

Utilisée automatiquement quand le secret GitHub ELEVENLABS_API_KEY existe.
Renvoie (voice.wav, timeline de mots, durée) comme voice.synthesize.
"""
import base64
import os
import re
import subprocess
from pathlib import Path

import requests

VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "TL2AdQgi37ZHBi9kafrE")  # Mohammed – Deep Arabic Narrator
MODEL_ID = os.environ.get("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
SALAWAT_AR = "صلى الله عليه وسلم"
NAMES = {"bukhari": ("البخاري", "Al-Bukhârî"), "muslim": ("مسلم", "Muslim")}
_SALAWAT = re.compile(r"\s*\(?\s*ﷺ\s*\)?|\s*\((?:sur lui )?(?:la )?(?:paix|prière|salut)[^)]*\)", re.I)
# Mots arabes affichés en sous-titre sous leur forme française
DISPLAY = {"البخاري": "Al-Bukhârî", "مسلم": "Muslim", SALAWAT_AR: "ﷺ"}


def available():
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


def _salawat(text):
    return _SALAWAT.sub(f", {SALAWAT_AR},", text)


def build_text(h, intro):
    names = " et ".join(NAMES[s][0] for s in h["sources"])
    return (
        f"{intro} D'après {names}, ... "
        f"{_salawat(h['text'])} ... "
        f"{_salawat(h['explanation'])} ... "
        f"Partage-le, pour que d'autres en profitent."
    )


def _words_from_alignment(text, al):
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0, e0 = [], "", None, None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                words.append((s0, e0, cur))
            cur, s0 = "", None
            continue
        if s0 is None:
            s0 = s
        cur += c
        e0 = e
    if cur:
        words.append((s0, e0, cur))
    # fusionne la formule ﷺ (4 mots arabes) en un seul symbole et traduit les noms
    out, i = [], 0
    sal = SALAWAT_AR.split()
    while i < len(words):
        w = words[i][2].strip(",.")
        if [x[2].strip(",.") for x in words[i:i + 4]] == sal:
            out.append((words[i][0], words[i + 3][1], "ﷺ"))
            i += 4
            continue
        if w in DISPLAY:
            out.append((words[i][0], words[i][1], DISPLAY[w]))
        elif w and w != "..." and re.search(r"\w", w):
            out.append(words[i])
        i += 1
    return out


def synthesize(h, workdir, intro=""):
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    text = build_text(h, intro)
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}/with-timestamps",
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
        json={"text": text, "model_id": MODEL_ID, "language_code": "fr",
              "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15, "speed": 0.95}},
        timeout=180,
    )
    r.raise_for_status()
    data = r.json()
    mp3 = workdir / "voice.mp3"
    mp3.write_bytes(base64.b64decode(data["audio_base64"]))
    wav = workdir / "voice.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ac", "1", "-ar", "24000", str(wav)], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(wav)],
                               capture_output=True, text=True, check=True).stdout.strip())
    al = data.get("normalized_alignment") or data.get("alignment")
    return wav, _words_from_alignment(text, al), dur
