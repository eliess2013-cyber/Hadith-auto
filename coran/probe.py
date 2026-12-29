import json,subprocess,re,requests,concurrent.futures as cf
from pathlib import Path
S=requests.Session();S.headers["User-Agent"]="Mozilla/5.0 (hadith-auto; coran)"
R={}
def g(u):
    try:
        r=S.get(u,timeout=60);return r.status_code,r.text
    except Exception as e:return 0,str(e)
c,t=g("https://mp3quran.net/api/v3/ayat_timing/reads")
R["reads_status"]=c
try:
    reads=json.loads(t);R["reads"]=[{k:x.get(k) for k in("id","name","rewaya","folder_url","soar_count")} for x in reads]
except Exception as e:R["reads"]=t[:500]
for x in R["reads"] if isinstance(R["reads"],list) else []:
    if "khamery" in str(x.get("folder_url")) or "الخامري" in str(x.get("name")):
        R["khamiri"]=x;R["timing1"]=g(f"https://mp3quran.net/api/v3/ayat_timing?surah=1&read={x['id']}")[1][:3000]
c,t=g("https://api.mp3quran.net/v4/recitations?per_page=1000");R["v4"]=(c,t[:1500]);i=t.find("khamer");R["v4_k"]=t[max(0,i-800):i+500] if i>=0 else None
def dur(u):
    p=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=width,height","-of","json",u],capture_output=True,text=True)
    try:return json.loads(p.stdout)
    except Exception:return p.stderr[:200]
B="https://server16.mp3quran.net/f_khamery/Rewayat-Hafs-A-n-Assem/%03d.mp3"
ids=re.findall(r"^\d[\d ]+$",Path("backgrounds/mixkit.txt").read_text(),re.M);ids=" ".join(ids).split()
with cf.ThreadPoolExecutor(8) as ex:
    R["dur"]=dict(zip(range(1,115),ex.map(lambda n:dur(B%n),range(1,115))))
    R["mixkit"]=dict(zip(ids,ex.map(lambda i:dur(f"https://assets.mixkit.co/videos/{i}/{i}-1080.mp4"),ids)))
for n in(1,2,112):
    c,t=g(f"https://fr.wikisource.org/w/index.php?title=Le_Koran_(Traduction_de_Kazimirski)/{n}&action=raw");R[f"kaz{n}"]=(c,t[:3000])
Path("coran/probe.json").write_text(json.dumps(R,ensure_ascii=False,indent=1))
