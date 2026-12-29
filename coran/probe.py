import json,requests
from pathlib import Path
S=requests.Session();S.headers["User-Agent"]="Mozilla/5.0"
R={}
def g(u):
    try:
        r=S.get(u,timeout=60);return r.status_code,r.text
    except Exception as e:return 0,str(e)
c,t=g("https://quranenc.com/api/v1/translations/list/fr");R["list"]=(c,t[:4000])
D=Path("coran/data");D.mkdir(exist_ok=True)
tr={}
for key in("french_montada","french_hameedullah","french_rashid"):
    ok=[]
    for n in range(1,115):
        c,t=g(f"https://quranenc.com/api/v1/translation/sura/{key}/{n}")
        if c!=200:break
        ok.append([(int(v["aya"]),v["arabic_text"],v["translation"],v.get("footnotes")) for v in json.loads(t)["result"]])
    tr[key]=len(ok)
    if len(ok)==114:(D/f"{key}.json").write_text(json.dumps(ok,ensure_ascii=False))
R["tr"]=tr
T={}
for n in range(1,115):
    c,t=g(f"https://mp3quran.net/api/v3/ayat_timing?surah={n}&read=293")
    T[n]=[[a["ayah"],a["start_time"],a["end_time"]] for a in json.loads(t)] if c==200 else c
(D/"timings.json").write_text(json.dumps(T))
c,t=g("https://mp3quran.net/api/v3/suwar?language=fr");R["suwar"]=t[:15000]
Path("coran/probe.json").write_text(json.dumps(R,ensure_ascii=False,indent=1))
