"""Miniature YouTube 1280x720 d'une sourate : paysage lumineux + nom arabe + nom français.
Usage : python coran/miniature.py 2 --fond 4075 --t 3 --out out   (ou --fond chemin.mp4)
        python coran/miniature.py --planche --out out             (tous les paysages, pour choisir)"""
import argparse, json, subprocess
from pathlib import Path
ICI = Path(__file__).parent
FF = "/usr/bin/ffmpeg" if Path("/usr/bin/ffmpeg").exists() else "ffmpeg"
MIX = "https://assets.mixkit.co/videos/{0}/{0}-1080.mp4"
CACHE = Path("cache_coran"); CACHE.mkdir(exist_ok=True)

def src(f):
    if Path(f).exists(): return f
    p = CACHE / f"{f}.mp4"
    if not p.exists():
        import requests
        r = requests.get(MIX.format(f), timeout=300, headers={"User-Agent": "Mozilla/5.0 (hadith-auto)"}); r.raise_for_status(); p.write_bytes(r.content)
    return str(p)

def main():
    a = argparse.ArgumentParser(); a.add_argument("n", type=int, nargs="?"); a.add_argument("--fond"); a.add_argument("--t", default="2")
    a.add_argument("--out", default="out"); a.add_argument("--planche", action="store_true"); a = a.parse_args()
    out = Path(a.out); out.mkdir(exist_ok=True)
    if a.planche:
        for k, i in enumerate((ICI / "data/paysages.txt").read_text().split()):
            subprocess.run([FF, "-y", "-v", "error", "-ss", "3", "-i", src(i), "-frames:v", "1", "-vf",
                f"scale=480:270:force_original_aspect_ratio=increase,crop=480:270,drawtext=text={i}:fontsize=40:fontcolor=yellow:borderw=3:x=8:y=8", str(CACHE / f"c{k:02d}.png")], check=True)
        subprocess.run([FF, "-y", "-v", "error", "-framerate", "1", "-i", str(CACHE / "c%02d.png"), "-vf", "tile=5x5", "-frames:v", "1", str(out / "paysages.jpg")], check=True)
        return
    ar, fr = json.loads((ICI / "data/noms.json").read_text())[a.n - 1][:2]
    from PIL import ImageFont, features
    assert features.check("raqm"), "sans raqm la largeur du nom arabe serait fausse"
    x0, y0, x1, y1 = ImageFont.truetype("fonts_coran/ScheherazadeNew-Regular.ttf", 200, layout_engine=ImageFont.Layout.RAQM).getbbox(ar)
    f = ImageFont.truetype("fonts_coran/ScheherazadeNew-Regular.ttf", 200); a1, d1 = f.getmetrics()
    ech = min(820 / (x1 - x0), 330 / (y1 - y0))               # nom arabe : 820 px de large ou 330 px de haut
    taille = int(ech * (a1 + d1))                              # libass : la taille est la hauteur de ligne
    yar = int(275 - ech * ((y0 + y1) / 2 - (a1 + d1) / 2))     # encre centrée à 275
    l = ImageFont.truetype("fonts_coran/EBGaramond-SemiBold.ttf", 100).getlength(f"Sourate {a.n} · {fr}")
    tfr = int(min(128, 128 * 1090 / (l * 1.0)))
    ass = CACHE / f"m{a.n}.ass"
    ass.write_text(f"""[Script Info]
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,Alignment,BorderStyle,Outline,Shadow,MarginL,MarginR,MarginV,Encoding
Style: H,Scheherazade New,{taille},&H00000000,&H50000000,&H00000000,0,5,1,14,0,0,0,0,-1
Style: A,Scheherazade New,{taille},&H00FFFFFF,&H00203040,&H80000000,0,5,1,3,4,0,0,0,-1
Style: G,EB Garamond SemiBold,{tfr},&H008FE3FF,&H00102030,&H80000000,0,5,1,4,3,0,0,0,0
[Events]
Format: Layer,Start,End,Style,Text
Dialogue: 0,0:00:00.00,0:01:00.00,H,{{\\pos(640,{yar})\\blur22}}{ar}
Dialogue: 1,0:00:00.00,0:01:00.00,A,{{\\pos(640,{yar})}}{ar}
Dialogue: 1,0:00:00.00,0:01:00.00,G,{{\\pos(640,590)}}Sourate {a.n} · {fr}
""", encoding="utf-8")
    d = out / f"miniature-{a.n:03d}.jpg"
    subprocess.run([FF, "-y", "-v", "warning", "-ss", a.t, "-i", src(a.fond), "-frames:v", "1", "-update", "1", "-vf",
        "scale=1280:720:force_original_aspect_ratio=increase:flags=lanczos,crop=1280:720,eq=brightness=0.03:contrast=1.06:saturation=1.3,"
        f"ass={ass}:shaping=complex:fontsdir=fonts_coran", "-q:v", "2", str(d)], check=True)
    print(d, d.stat().st_size)

main()
