"""Présentation en français collée devant une sourate déjà montée (sans refaire la longue vidéo).
Usage : python coran/presentation.py 1 recitation.mp4 sortie.mp4 [--brouillon]"""
import json, os, re, subprocess, sys, asyncio
from pathlib import Path
ICI = Path(__file__).parent
sys.path[:0] = [str(ICI), str(ICI.parent / "src")]
n, video, sortie = int(sys.argv[1]), sys.argv[2], sys.argv[3]
brouillon = "--brouillon" in sys.argv
FF = "/usr/bin/ffmpeg" if Path("/usr/bin/ffmpeg").exists() else "ffmpeg"
texte = (ICI / f"presentations/{n:03d}.txt").read_text().strip()
W = Path("work_pres"); W.mkdir(exist_ok=True)

def duree(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))

if brouillon:  # voix gratuite, seulement pour contrôler la mise en page
    import edge_tts
    async def f():
        c = edge_tts.Communicate(texte, "fr-FR-HenriNeural", boundary="WordBoundary"); mots = []
        with open(W / "v.mp3", "wb") as o:
            async for x in c.stream():
                if x["type"] == "audio": o.write(x["data"])
                elif x["type"] == "WordBoundary": mots.append((x["offset"] / 1e7, (x["offset"] + x["duration"]) / 1e7, x["text"]))
        return mots
    mots = asyncio.run(f()); voix = W / "v.mp3"
else:  # jamais de repli sur une autre voix : si les crédits manquent, on s'arrête
    import eleven, requests as _r
    u = _r.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}, timeout=60)
    print("ElevenLabs :", u.status_code, {k: v for k, v in u.json().items() if k in ("tier", "character_count", "character_limit", "next_character_count_reset_unix", "status", "detail")})
    _p = eleven.requests.post
    def _post(*a, **k):
        r = _p(*a, **k)
        if not r.ok: print("Refus :", r.text[:400])
        return r
    eleven.requests.post = _post
    voix, mots, _, _ = eleven.synthesize({}, W, [("p", texte)])
d = duree(voix)
# sous-titres : les phrases du texte, réparties sur les mots horodatés
tokens = texte.split(); reels = [t for t in tokens if re.search(r"\w", t)]
lignes, cur = [], []
for t in tokens:
    cur.append(t)
    if re.search(r"[.?!:]$", t) or (len(" ".join(cur)) > 62 and re.search(r",$", t)) or len(" ".join(cur)) > 105:
        lignes.append(" ".join(cur)); cur = []
if cur: lignes.append(" ".join(cur))
pos = 0; ass = []
def ts(s): return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"
A = 0.8
bornes = []
for l in lignes:
    bornes.append(mots[min(len(mots) - 1, round(pos * len(mots) / len(reels)))][0]); pos += sum(1 for t in l.split() if re.search(r"\w", t))
for i, l in enumerate(lignes):
    e = bornes[i + 1] if i + 1 < len(bornes) else d + 0.4
    ass.append(f"Dialogue: 1,{ts(A+bornes[i])},{ts(A+e)},Pres,,0,0,0,,{{\\pos(960,560)\\fad(180,120)}}{l}")
nom = json.loads((ICI / "data/noms.json").read_text())[n - 1]
total = A + d + 1.2
ass.append(f"Dialogue: 1,{ts(0.3)},{ts(total-0.5)},Num,,0,0,0,,{{\\fad(400,300)}}Présentation · Sourate {n} · {nom[1]}")
(W / "p.ass").write_text("""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Pres,EB Garamond SemiBold,72,&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,0,0,1,2,2,5,230,230,0,1
Style: Num,EB Garamond SemiBold,38,&H00B8E3F3,&H00B8E3F3,&H64000000,&H96000000,0,0,0,0,100,100,1,0,1,1,1,8,60,60,54,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ass) + "\n", encoding="utf-8")
import requests
ids = (ICI / "data/paysages.txt").read_text().split(); ids = ids[n * 3 % len(ids):] + ids[:n * 3 % len(ids)]
plans, somme = [], 0.0
for i in ids:
    p = W / f"{i}.mp4"
    if not p.exists(): p.write_bytes(requests.get(f"https://assets.mixkit.co/videos/{i}/{i}-1080.mp4", timeout=120).content)
    plans.append(p); somme += duree(p) - 1.5
    if somme > total + 2: break
ent, flt = [], []
for k, p in enumerate(plans):
    ent += ["-i", str(p)]; flt.append(f"[{k}:v]fps=30,scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,format=yuv420p,settb=1/30[c{k}]")
prev, off = "c0", 0.0
for k in range(1, len(plans)):
    off += duree(plans[k - 1]) - 1.6; flt.append(f"[{prev}][c{k}]xfade=transition=fade:duration=1.5:offset={off:.3f}[x{k}]"); prev = f"x{k}"
flt.append(f"[{prev}]trim=duration={total:.2f},setpts=PTS-STARTPTS,colorchannelmixer=rr=0.68:gg=0.68:bb=0.68,ass={W}/p.ass:fontsdir=fonts_coran:shaping=complex,fade=t=in:d=0.8,fade=t=out:st={total-0.8:.2f}:d=0.8[v]")
flt.append(f"[{len(plans)}:a]adelay=800:all=1,apad,atrim=0:{total:.2f},loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]")
subprocess.run([FF, "-y", "-v", "error", *ent, "-i", str(voix), "-filter_complex", ";".join(flt), "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-r", "30",
    "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "8M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", str(W / "p.mp4")], check=True)
# collage sans réencodage (en-têtes répétés dans le flux pour que les deux parties se lisent bien)
for a, b in ((W / "p.mp4", W / "a.ts"), (video, W / "b.ts")):
    subprocess.run([FF, "-y", "-v", "error", "-i", str(a), "-c", "copy", "-bsf:v", "h264_mp4toannexb", "-f", "mpegts", str(b)], check=True)
subprocess.run([FF, "-y", "-v", "error", "-i", f"concat:{W}/a.ts|{W}/b.ts", "-c", "copy", "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", sortie], check=True)
attendu = total + duree(video)
assert abs(duree(sortie) - attendu) < 1.5, (duree(sortie), attendu)
print("OK", sortie, f"présentation {total:.0f}s, total {duree(sortie):.0f}s")
