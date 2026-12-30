import re,json,requests
from pathlib import Path
S=requests.Session();S.headers["User-Agent"]="Mozilla/5.0"
pays=Path("coran/data/paysages.txt").read_text().split()
had=[x for l in Path("backgrounds/mixkit.txt").read_text().splitlines() if not l.startswith("#") for x in re.findall(r"\b\d{3,6}\b",l)]
oig="43042 9409 14482 30813 24899 22815 26660 17142 9382 20245 26663 21198 22817 17225 15513".split()
out={}
for i in dict.fromkeys(pays+had+oig):
    u=f"https://mixkit.co/free-stock-video/{i}/";r=S.get(u,timeout=40)
    t=r.text
    out[i]={"code":r.status_code,"url":r.url,"titre":(re.search(r"<title>(.*?)</title>",t,re.S) or [0,""])[1].strip()[:90],
      "restreinte":bool(re.search(r"Restricted License|personal use only",t)),"libre":bool(re.search(r"Stock Video Free License",t)),
      "extrait":[re.sub(r"\s+"," ",re.sub("<[^>]+>"," ",t[max(0,m.start()-120):m.end()+120])) for m in re.finditer(r"Restricted License|personal use only|Free License",t)][:2],
      "groupe":"pays" if i in pays else "had" if i in had else "oignon"}
Path("outils/licences.json").write_text(json.dumps(out,ensure_ascii=False,indent=0))
