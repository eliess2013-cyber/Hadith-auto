"""Vérifie licence, taille et image de chaque vidéo Mixkit candidate (à lancer à la main)."""
import json, re, subprocess, time
from pathlib import Path
import requests
o = Path("verif"); o.mkdir(exist_ok=True); res = []; bons = []
s = requests.Session(); s.headers["User-Agent"] = "Mozilla/5.0 (hadith-auto)"
for slug in Path("outils/candidats.txt").read_text().split():
    i = slug.rsplit("-", 1)[1]; r = {"slug": slug, "id": i}
    try:
        page = s.get(f"https://mixkit.co/free-stock-video/{slug}/", timeout=30)
        t = re.sub(r"<[^>]+>", " ", page.text)
        r["code"] = page.status_code
        r["libre"] = bool(re.search(r"under the\s+Mixkit Stock Video Free License", t))
        r["restreint"] = bool(re.search(r"personal use only|under the\s+Mixkit Restricted", t, re.I))
        if not r["libre"]:
            m = re.search(r".{60}licen[sc]e.{60}", re.sub(r"\s+", " ", t), re.I); r["extrait"] = m and m.group(0)
        for q in (1080, 720):
            u = f"https://assets.mixkit.co/videos/{i}/{i}-{q}.mp4"
            h = s.head(u, timeout=20)
            if h.ok:
                r["url"], r["mo"] = u, round(int(h.headers.get("content-length", 0)) / 1e6, 1); break
        if r.get("url") and r["libre"] and not r["restreint"]:
            p = subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height:format=duration","-of","csv=p=0",r["url"]],capture_output=True,text=True,timeout=60).stdout.split()
            r["infos"] = p
            subprocess.run(["ffmpeg","-nostdin","-y","-loglevel","error","-ss","2","-i",r["url"],"-frames:v","1","-vf",f"scale=216:384:force_original_aspect_ratio=increase,crop=216:384,drawtext=text={i}:fontsize=34:fontcolor=yellow:box=1:boxcolor=black:x=6:y=6",f"{o}/t{len(bons):03d}.jpg"],timeout=90,check=True)
            bons.append(i)
    except Exception as e: r["err"] = str(e)[:150]
    res.append(r); time.sleep(.5)
(o/"fonds.json").write_text(json.dumps(res, indent=0))
subprocess.run(["ffmpeg","-nostdin","-y","-loglevel","error","-i",f"{o}/t%03d.jpg","-vf","tile=12x8",f"{o}/planche.jpg"])
for r in res[:8]: print("DBG", json.dumps(r)[:400])
t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s.get("https://mixkit.co/free-stock-video/waterfall-in-forest-2213/", timeout=30).text))
print("DBG", len(t), [t[max(0,m.start()-120):m.end()+80] for m in re.finditer("Licen", t)][:5])
