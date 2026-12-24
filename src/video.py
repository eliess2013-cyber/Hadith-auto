"""Montage : fond réaliste en boucle + voix + référence en haut + sous-titres bien cadrés."""
import random
import re
import subprocess
from pathlib import Path

W, H = 1080, 1920
FONT = "DejaVu Sans"
REF_FONT = "DejaVu Serif"
MAX_WORDS = 5
MAX_CHARS = 30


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


def _grand_salawat(t):
    """Le symbole ﷺ est minuscule dans la police normale : on l'agrandit."""
    return t.replace("ﷺ", "{\\fnNoto Naskh Arabic\\fs150}ﷺ{\\r}")


def write_ass(path, chunks, reference, duration):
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

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [f"Dialogue: 1,{_ts(0)},{_ts(duration)},Ref,,0,0,0,,{_esc(reference)}"]
    for s, e, t in chunks:
        # \pos centre les sous-titres un peu sous le milieu de l'écran, hors des boutons TikTok
        lines.append(f"Dialogue: 0,{_ts(s)},{_ts(e)},Sub,,0,0,0,,{{\\pos({W // 2},{int(H * 0.60)})\\fad(80,80)}}{_grand_salawat(_esc(t))}")
    Path(path).write_text(header + "\n".join(lines) + "\n", encoding="utf-8")


def pick_background(bg_dir, history=(), seed=None):
    """Choisit le fond le moins récemment utilisé (jamais deux fois de suite)."""
    clips = sorted(Path(bg_dir).glob("*.mp4"))
    if not clips:
        raise RuntimeError("Aucun fond vidéo dans backgrounds/")
    rng = random.Random(seed)
    def last_use(c):
        names = list(history)
        return max((i for i, n in enumerate(names) if n == c.name), default=-1)
    rng.shuffle(clips)
    return min(clips, key=last_use)


def render(voice_wav, timeline, duration, reference, background, out_path, workdir):
    workdir = Path(workdir)
    ass = workdir / "subs.ass"
    total = duration + 1.2
    write_ass(ass, group_words(timeline), reference, total)
    vf = (
        f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,"
        f"eq=brightness=-0.06:saturation=1.05,"
        f"subtitles={ass.resolve()},"
        f"fade=t=in:st=0:d=0.5,fade=t=out:st={total - 0.8:.2f}:d=0.8"
    )
    af = f"apad,atrim=0:{total:.2f},afade=t=out:st={total - 0.8:.2f}:d=0.8,loudnorm=I=-14:TP=-1.5:LRA=11"
    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-stream_loop", "-1", "-ss", f"{random.uniform(0, 6):.2f}", "-i", str(background),
        "-i", str(voice_wav),
        "-map", "0:v", "-map", "1:a",
        "-vf", vf, "-af", af, "-t", f"{total:.2f}",
        "-r", "30", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
        str(out_path),
    ], check=True)
    return total
