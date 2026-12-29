"""Contrôles ponctuels : même enregistrement que le Complexe ? planche des paysages, minutages."""
import json,subprocess,requests,numpy as np
from pathlib import Path
S=requests.Session();R={}
def pcm(u):
    return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",u,"-ac","1","-ar","4000","-f","f32le","-"],capture_output=True).stdout,dtype=np.float32)
for s,a in((1,2),(112,1),(114,3)):
    x=pcm(f"https://cdn.mp3quran.net/audio/ali-hudhaifi/r1/{s:03d}.mp3");y=pcm(f"https://everyayah.com/data/Hudhaify_64kbps/{s:03d}{a:03d}.mp3")
    if len(x)and len(y):
        y=y[len(y)//4:len(y)//4+6000];N=len(x)+len(y);c=np.fft.irfft(np.fft.rfft(x,N)*np.conj(np.fft.rfft(y,N)),N)[:len(x)-len(y)]
        e=np.sqrt(np.convolve(x**2,np.ones(len(y)),"valid")[:len(c)]*np.sum(y**2))+1e-9;R[f"corr{s}"]=(float(np.max(c/e)),int(np.argmax(c/e))/4000)
    else:R[f"corr{s}"]=(len(x),len(y))
pb={}
exp=[len(s) for s in json.load(open("coran/data/french_rashid.json"))]
for n in range(1,115):
    t=S.get("https://mp3quran.net/api/v3/ayat_timing",params={"surah":n,"read":74}).json();k=[x["ayah"] for x in t if x["ayah"]>0]
    err=[]
    if k!=list(range(1,exp[n-1]+1)):err.append(("n",len(k),exp[n-1]))
    v=[x for x in t if x["ayah"]>0]
    err+=[("ordre",b["ayah"]) for a,b in zip(v,v[1:]) if b["start_time"]<a["end_time"]-300][:3]+[("neg",x["ayah"]) for x in v if x["end_time"]<=x["start_time"]][:3]
    p=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"https://cdn.mp3quran.net/audio/ali-hudhaifi/r1/{n:03d}.mp3"],capture_output=True,text=True).stdout.strip()
    if p and abs(float(p)-v[-1]["end_time"]/1000)>8:err.append(("fin",v[-1]["end_time"]/1000,float(p)))
    R.setdefault("dur",{})[n]=p;R.setdefault("t1",{})[n]=v[0]["start_time"]
    if err:pb[n]=err
R["pb"]=pb
Path("coran/verif.json").write_text(json.dumps(R))
ids=Path("coran/data/paysages.txt").read_text().split()
for i,c in enumerate(ids):subprocess.run(["ffmpeg","-y","-v","error","-ss","4","-i",f"https://assets.mixkit.co/videos/{c}/{c}-1080.mp4","-frames:v","1","-vf",f"scale=380:-2,drawtext=text={c}:fontsize=30:fontcolor=yellow:x=8:y=8",f"/tmp/p{i:02d}.png"])
subprocess.run("ffmpeg -y -v error -framerate 1 -i /tmp/p%02d.png -vf tile=5x6 -frames:v 1 coran/planche.jpg",shell=True)
