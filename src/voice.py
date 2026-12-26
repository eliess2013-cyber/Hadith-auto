"""Voix off : français pour le texte, voix arabe pour les noms et la formule ﷺ.

Renvoie le chemin du fichier audio et la liste des mots avec leurs temps (pour les sous-titres).
"""
import asyncio
import re
import subprocess
from pathlib import Path

import edge_tts

FR_VOICE = "fr-FR-RemyMultilingualNeural"
FR_FALLBACK = "fr-FR-HenriNeural"
AR_VOICE = "ar-SA-HamedNeural"
FR_RATE = "+2%"
AR_RATE = "+0%"
SALAWAT_AR = "صلى الله عليه وسلم"
NAMES = {"bukhari": ("البخاري", "Al-Bukhârî"), "muslim": ("مسلم", "Muslim")}
SR = 24000

_SALAWAT = re.compile(
    r"\s*\(?\s*ﷺ\s*\)?|\s*\((?:sur lui )?(?:la )?(?:paix|prière|salut)[^)]*\)"
    r"|\s*\(qu['’]All[aâ]h (?:le couvre d['’]éloges|prie sur lui|le bénisse)[^)]*\)", re.I)


def _split_salawat(text):
    """Découpe le texte français autour de ﷺ et insère la formule en arabe."""
    parts = _SALAWAT.split(text)
    segs = []
    for i, p in enumerate(parts):
        p = p.strip()
        if re.search(r"[A-Za-zÀ-ÿ0-9]", p):  # ignore les bouts sans lettres (ex. « » seuls)
            segs.append(("fr", p, p))
        if i < len(parts) - 1:
            segs.append(("ar", SALAWAT_AR, "ﷺ"))
    return segs


PAUSES = {"hadith": 0.25, "source": 0.3, "explication": 0.5, "retenir": 0.5, "relecture": 0.5, "fin": 0.4}


def build_script(h, parties):
    """Segments (langue, texte prononcé, texte affiché), ('pause', secondes, '') ou ('partie', nom, '')."""
    segs = []
    for nom, texte in parties:
        if nom in PAUSES:
            segs.append(("pause", PAUSES[nom], ""))
        segs.append(("partie", nom, ""))
        if nom == "source":
            segs.append(("fr", "Rapporté par", "Rapporté par"))
            for i, s in enumerate(h["sources"]):
                if i:
                    segs.append(("fr", "et", "et"))
                segs.append(("ar", *NAMES[s]))
        else:
            segs += _split_salawat(texte)
    return segs


async def _tts(text, voice, rate, out_mp3):
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                words.append((chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7, chunk["text"]))
    return words


def _to_wav(src, dst, end=None):
    """end : coupe le silence que la voix laisse après le dernier mot (sinon la phrase est hachée)."""
    cut = ["-t", f"{end:.3f}"] if end else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), *cut, "-ac", "1", "-ar", str(SR), str(dst)], check=True)


def _silence(dst, seconds):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r={SR}:cl=mono",
                    "-t", f"{seconds:.3f}", str(dst)], check=True)


def _duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def synthesize(h, workdir, parties):
    """Renvoie (wav, mots, durée, {partie: début en secondes})."""
    workdir = Path(workdir)
    workdir.mkdir(parents=True, exist_ok=True)
    pieces, timeline, t, debuts = [], [], 0.0, {}
    for i, (lang, text, disp) in enumerate(build_script(h, parties)):
        if lang == "partie":
            debuts[text] = t
            continue
        wav = workdir / f"seg{i:02d}.wav"
        if lang == "pause":
            _silence(wav, text)
            dur = float(text)
        else:
            mp3 = workdir / f"seg{i:02d}.mp3"
            voice, rate = (AR_VOICE, AR_RATE) if lang == "ar" else (FR_VOICE, FR_RATE)
            try:
                words = asyncio.run(_tts(text, voice, rate, mp3))
            except Exception:
                if lang != "fr":
                    raise
                words = asyncio.run(_tts(text, FR_FALLBACK, rate, mp3))
            _to_wav(mp3, wav, words[-1][1] + 0.15 if words else None)
            dur = _duration(wav)
            if lang == "ar" or not words:
                # Les mots arabes s'affichent sous leur forme française (ou ﷺ)
                timeline.append((t, t + dur, disp))
            else:
                for s, e, w in words:
                    timeline.append((t + s, t + e, w))
        pieces.append(wav)
        t += dur
    lst = workdir / "concat.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in pieces))
    voice_wav = workdir / "voice.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(voice_wav)], check=True)
    return voice_wav, timeline, t, debuts
