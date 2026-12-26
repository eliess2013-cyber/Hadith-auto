"""Montage : trois fonds réalistes + voix + référence et partie en haut + sous-titres bien cadrés."""
import random
import re
import subprocess
from pathlib import Path

W, H = 1080, 1920
FONT = "DejaVu Sans"
REF_FONT = "DejaVu Serif"
MAX_WORDS = 5
MAX_CHARS = 30
OR = "&H0066D9FF"  # doré (ordre bleu-vert-rouge)
PARTIES = {"hadith": "LE HADITH", "explication": "CE QUE ÇA VEUT DIRE", "retenir": "À RETENIR", "relecture": "RÉÉCOUTE-LE"}


def _ts(sec):
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int(sec % 3600 // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _esc(text):
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def group_words(timeline):
    """Regroupe les mots en petites lignes faciles à lire."""
    chunks, cur = [], []
    for s, e, w in timeline:
        # une pause dans la voix = nouvelle ligne de sous-titre
        if cur and s - cur[-1][1] > 0.22:
            chunks.append(cur)
            cur = []
        cur.append((s, e, w))
        text = " ".join(x[2] for x in cur)
        if len(cur) >= MAX_WORDS or len(text) >= MAX_CHARS or re.search(r"[.!?:;,»]$", w) or w == "ﷺ":
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        start = c[0][0]
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else c[-1][1] + 0.4
        end = min(end, c[-1][1] + 0.8)
        out.append((start, max(end, start + 0.3), " ".join(x[2] for x in c)))
    return out


def _titre(t):
    """Une phrase par ligne, et jamais de « ? » seul au début d'une ligne."""
    t = re.sub(r" ([?!:;»…])", "\u00a0\\1", t)
    return re.sub(r"(?<=[?!.…]) ", r"\\N", t)


def _grand_salawat(t):
    """Le symbole ﷺ est minuscule dans la police normale : on l'agrandit."""
    return t.replace("ﷺ", "{\\fnNoto Naskh Arabic\\fs150}ﷺ{\\r}")


def write_ass(path, chunks, reference, duration, debuts, accroche):
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{FONT},76,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,5,2,5,90,90,0,1
Style: Ref,{REF_FONT},54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,1,0,0,0,100,100,0,0,3,3,0,8,110,110,190,1
Style: Partie,{FONT},46,{OR},{OR},&H00000000,&H64000000,1,0,0,0,100,100,2,0,1,4,2,8,90,90,325,1
Style: Accroche,{FONT},98,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,7,3,5,80,80,0,1
Style: Abonne,{FONT},72,{OR},{OR},&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,6,2,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [f"Dialogue: 1,{_ts(0)},{_ts(duration)},Ref,,0,0,0,,{_esc(reference)}"]
    # l'accroche s'affiche en grand et en entier dès la première image : c'est elle qui retient le pouce
    fin_accroche = debuts.get("hadith", 0)
    if fin_accroche > 0.5:
        lines.append(f"Dialogue: 2,{_ts(0)},{_ts(fin_accroche)},Accroche,,0,0,0,,{{\\pos({W // 2},{int(H * 0.45)})\\fad(0,150)}}{_titre(_esc(accroche))}")
    noms = [(n, t) for n, t in debuts.items()]
    for i, (n, t) in enumerate(noms):
        if n in PARTIES:
            suite = next((t2 for n2, t2 in noms[i + 1:] if n2 in PARTIES or n2 == "fin"), duration)
            lines.append(f"Dialogue: 1,{_ts(t)},{_ts(suite)},Partie,,0,0,0,,{{\\fad(200,150)}}{PARTIES[n]}")
    if "fin" in debuts:
        lines.append(f"Dialogue: 1,{_ts(debuts['fin'])},{_ts(duration)},Abonne,,0,0,0,,{{\\pos({W // 2},{int(H * 0.36)})\\fad(250,0)}}Abonne-toi\\Nun hadith chaque jour")
    for s, e, t in chunks:
        if s < fin_accroche - 0.05:
            continue
        # \pos centre les sous-titres un peu sous le milieu de l'écran, hors des boutons TikTok
        lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Sub,,0,0,0,,{{\\pos({W // 2},{int(H * 0.60)})\\fad(80,80)}}{_grand_salawat(_esc(t))}")
    Path(path).write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def _coupes(debuts, total, n):
    """Change de paysage au début d'une partie, en gardant des plans d'au moins 10 secondes."""
    vises = [total * (i + 1) / n for i in range(n - 1)]
    possibles = [t for p, t in debuts.items() if p in ("source", "explication", "retenir", "relecture", "fin")]
    out = [0.0]
    for v in vises:
        t = min(possibles + [v], key=lambda x: (abs(x - v) > total / (2 * n), x == v, abs(x - v)))
        if t - out[-1] >= 10 and total - t >= 5:
            out.append(t)
    return out + [total]


def render(voice_wav, timeline, duration, reference, backgrounds, out_path, workdir, debuts, accroche):
    workdir = Path(workdir)
    ass = workdir / "subs.ass"
    total = duration + 1.2
    write_ass(ass, group_words(timeline), reference, total, debuts, accroche)
    bornes = _coupes(debuts, total, len(backgrounds))
    plans = list(zip(backgrounds, bornes, bornes[1:]))
    entrees, filtres = [], []
    for i, (bg, t0, t1) in enumerate(plans):
        entrees += ["-stream_loop", "-1", "-ss", f"{random.uniform(0, 3):.2f}", "-t", f"{t1 - t0 + 0.2:.3f}", "-i", str(bg)]
        filtres.append(f"[{i}:v]fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
                       f"format=yuv420p,trim=duration={t1 - t0:.3f},setpts=PTS-STARTPTS[v{i}]")
    vf = ";".join(filtres) + ";" + "".join(f"[v{i}]" for i in range(len(plans))) + (
        f"concat=n={len(plans)}:v=1:a=0,eq=brightness=-0.06:saturation=1.05,"
        f"subtitles={ass.resolve()},fade=t=out:st={total - 0.6:.2f}:d=0.6[v]"
    )
    af = f"[{len(plans)}:a]apad,atrim=0:{total:.2f},afade=t=out:st={total - 0.8:.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error", *entrees, "-i", str(voice_wav),
        "-filter_complex", vf + ";" + af, "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
        "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "25", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart",
        str(out_path),
    ], check=True)
    return total
