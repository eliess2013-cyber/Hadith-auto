"""Vidéo d'une sourate : récitation d'Al-Houdhayfi, arabe + français calés verset par verset, paysages réels.
Usage : python coran/sourate.py 1 --out out"""
import argparse, json, re, subprocess, random, unicodedata
from pathlib import Path
import requests
from PIL import ImageFont

ICI = Path(__file__).parent
DATA = ICI / "data"
CACHE = Path("cache_coran"); CACHE.mkdir(exist_ok=True)
READ = 74
AUDIO = "https://cdn.mp3quran.net/audio/ali-hudhaifi/r1/%03d.mp3"
MIX = "https://assets.mixkit.co/videos/{0}/{0}-1080.mp4"
FF = "/usr/bin/ffmpeg" if Path("/usr/bin/ffmpeg").exists() else "ffmpeg"
W, H, FPS, INTRO, OUTRO, FONDU = 1920, 1080, 30, 3.0, 5.0, 1.5
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (hadith-auto)"

def tel(url, dest):
    dest = Path(dest)
    if not dest.exists():
        r = S.get(url, timeout=300); r.raise_for_status(); dest.write_bytes(r.content)
    return dest

def duree(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))

def lettres(t):
    return sum(1 for c in t if unicodedata.category(c).startswith("L"))

def couper(txt, k, poids=len):
    """Coupe en k morceaux équilibrés, de préférence après une ponctuation ou un signe d'arrêt."""
    mots = txt.split()
    if k <= 1 or len(mots) < k: return [txt] + [""] * (k - 1)
    cum, tot = [], 0
    for m in mots: tot += poids(m) + 1; cum.append(tot)
    bornes, prec = [], 0
    for i in range(1, k):
        cible = tot * i / k
        cand = range(prec + 1, len(mots) - (k - i) + 1)
        def cout(j):
            bon = re.search(r"[.;:,!?»\u06d6-\u06dc]$", mots[j - 1])
            return abs(cum[j - 1] - cible) - (tot / k * 0.22 if bon else 0)
        prec = min(cand, key=cout); bornes.append(prec)
    b = [0] + bornes + [len(mots)]
    return [" ".join(mots[x:y]) for x, y in zip(b, b[1:])]

def ts(s):
    s = max(0, s); return f"{int(s//3600)}:{int(s%3600//60):02d}:{s%60:05.2f}"

def reel(ids, dest):
    """Tous les paysages enchaînés en fondu, prêts à tourner en boucle."""
    if Path(dest).exists(): return dest
    norm = []
    for i in ids:
        src = tel(MIX.format(i), CACHE / f"{i}.mp4"); n = CACHE / f"n{i}.mp4"
        if not n.exists():
            subprocess.run([FF, "-y", "-v", "error", "-i", str(src), "-an", "-vf",
                f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(n)], check=True)
        norm.append(n)
    ent, f, off, prev = [], [], 0.0, "0:v"
    for k, n in enumerate(norm):
        ent += ["-i", str(n)]
        if k:
            off += duree(norm[k - 1]) - FONDU
            f.append(f"[{prev}][{k}:v]xfade=transition=fade:duration={FONDU}:offset={off:.3f}[x{k}]"); prev = f"x{k}"
    f = f or ["[0:v]null[x0]"]; prev = prev if len(norm) > 1 else "x0"
    subprocess.run([FF, "-y", "-v", "error", *ent, "-filter_complex", ";".join(f), "-map", f"[{prev}]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(dest)], check=True)
    return dest

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("n", type=int); ap.add_argument("--out", default="out"); a = ap.parse_args()
    n, out = a.n, Path(a.out); out.mkdir(exist_ok=True)
    versets = json.loads((DATA / "french_rashid.json").read_text())[n - 1]
    nom_ar, nom_fr = json.loads((DATA / "noms.json").read_text())[n - 1]
    audio = tel(AUDIO % n, CACHE / f"{n:03d}.mp3"); d = duree(audio)
    r = S.get("https://mp3quran.net/api/v3/ayat_timing", params={"surah": n, "read": READ}, timeout=60); r.raise_for_status()
    T = {x["ayah"]: (x["start_time"] / 1000, x["end_time"] / 1000) for x in r.json()}
    # garde-fous : mieux vaut pas de vidéo qu'un verset mal calé
    num = [v[0] for v in versets]
    assert num == list(range(1, len(num) + 1)), "versets manquants dans la traduction"
    assert all(k in T for k in num), "minutage incomplet"
    assert all(T[k][1] > T[k][0] for k in num) and all(T[k][0] >= T[k - 1][1] - 0.3 for k in num[1:]), "minutage incohérent"
    assert abs(T[num[-1]][1] - d) < 8, f"minutage ({T[num[-1]][1]}) et audio ({d}) différents"
    fa = {t: ImageFont.truetype("fonts_coran/ScheherazadeNew-Regular.ttf", t) for t in (150, 124)}
    L = []
    def ligne(s, e, ar, fr, numero=None):
        larg = fa[150].getlength(ar)
        t = 150 if larg < 3000 else 124
        L.append(f"Dialogue: 1,{ts(s)},{ts(e)},Ar,,0,0,0,,{{\\pos({W//2},{H//2+10})\\fs{t}\\fad(250,200)}}{ar}")
        L.append(f"Dialogue: 1,{ts(s)},{ts(e)},Fr,,0,0,0,,{{\\pos({W//2},{H//2+70})\\fad(250,200)}}{fr}")
        if numero: L.append(f"Dialogue: 1,{ts(s)},{ts(e)},Num,,0,0,0,,{{\\fad(250,200)}}{nom_fr} · {numero}")
    ligne(0.4, INTRO - 0.1, "سُورَةُ " + nom_ar, f"Sourate {n} · {nom_fr}")
    debut1 = T[1][0]
    basmala = json.loads((DATA / "french_rashid.json").read_text())[0][0]
    ISTI = ("أَعُوذُ بِٱللَّهِ مِنَ ٱلشَّيۡطَٰنِ ٱلرَّجِيمِ", "Je cherche refuge auprès d’Allah contre Satan le banni")
    if n == 1:  # le minutage range la demande de protection dans le verset 1
        ligne(INTRO, INTRO + 7.9, *ISTI); T[1] = (8.1, T[1][1])
    elif n == 9: ligne(INTRO, INTRO + debut1, *ISTI)
    elif debut1 > 1.5: ligne(INTRO, INTRO + debut1, basmala[1], re.sub(r"\[\d+\]", "", basmala[2]))
    for k, ar, fr, _ in versets:
        fr = re.sub(r"\s*\[\d+\]", "", fr.strip()); fr = re.sub(r"^\d+\.?\s*", "", fr); ar = ar.strip()
        s, e = T[k]; parts = max(1, -(-lettres(ar) // 75), -(-len(fr) // 210)); parts = min(parts, len(ar.split()))
        A, F = couper(ar, parts, lettres), couper(fr, parts); tot = sum(lettres(x) + 1 for x in A); t = s
        for x, y in zip(A, F):
            t2 = t + (e - s) * (lettres(x) + 1) / tot; ligne(INTRO + t, INTRO + t2, x, y, k); t = t2
    total = INTRO + d + OUTRO
    L.append(f"Dialogue: 1,{ts(INTRO+d+0.3)},{ts(total-0.6)},Fin,,0,0,0,,{{\\pos({W//2},{H//2})\\fad(400,400)}}Récitation : cheikh Ali Al-Houdhayfi\\NComplexe du Roi Fahd, Médine\\NTraduction : Rachid Maach · QuranEnc.com (v1.0.6)")
    st = "&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000"
    Path("coran.ass").write_text(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Ar,Scheherazade New,120,{st},0,0,0,0,100,100,0,0,1,2,2,2,130,130,0,1
Style: Fr,EB Garamond SemiBold,52,&H00B8E3F3,&H00B8E3F3,&H64000000,&H96000000,0,0,0,0,100,100,0,0,1,1.5,2,8,220,220,0,1
Style: Num,EB Garamond SemiBold,38,&H30FFFFFF,&H30FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,1,0,1,1,1,8,60,60,54,1
Style: Fin,EB Garamond SemiBold,54,&H00B8E3F3,&H00B8E3F3,&H64000000,&H96000000,0,0,0,0,100,100,0,0,1,1.5,2,5,200,200,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(L) + "\n", encoding="utf-8")
    ids = (DATA / "paysages.txt").read_text().split(); random.Random(7).shuffle(ids); k = n * 5 % len(ids); ids = ids[k:] + ids[:k]
    besoin, somme = [], 0
    for i in ids:
        besoin.append(i); somme += 12
        if somme > total + 30: break
    fond = reel(besoin, CACHE / f"reel{n}.mp4")
    dest = out / f"{n:03d}-{re.sub(r'[^A-Za-z-]', '', nom_fr)}.mp4"
    subprocess.run([FF, "-y", "-v", "error", "-stream_loop", "-1", "-i", str(fond), "-i", str(audio), "-filter_complex",
        f"[0:v]trim=duration={total:.2f},setpts=PTS-STARTPTS,colorchannelmixer=rr=0.68:gg=0.68:bb=0.68,ass=coran.ass:fontsdir=fonts_coran:shaping=complex,fade=t=in:d=0.8,fade=t=out:st={total-1.2:.2f}:d=1.2[v];"
        f"[1:a]adelay={int(INTRO*1000)}:all=1,apad,atrim=0:{total:.2f},loudnorm=I=-14:TP=-1.5:LRA=11[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
        "-maxrate", f"{int(min(6000, 1.8e9 * 8 / total / 1000 - 180))}k", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", str(dest)], check=True)
    print("OK", dest, round(total), "s", dest.stat().st_size // 10**6, "Mo", len(versets), "versets")

main()
