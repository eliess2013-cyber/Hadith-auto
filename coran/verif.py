"""Que dit le récitateur avant le verset 1 ? Et où finit la sourate 9 ?"""
import json,subprocess,re
from pathlib import Path
from faster_whisper import WhisperModel
m=WhisperModel("small",compute_type="int8");R={}
def ecoute(n,ss,t):
    f="/tmp/x.wav";subprocess.run(["ffmpeg","-y","-v","error","-ss",str(ss),"-t",str(t),"-i",f"https://cdn.mp3quran.net/audio/ali-hudhaifi/r1/{n:03d}.mp3","-ac","1","-ar","16000",f])
    return " ".join(f"[{s.start+ss:.1f}-{s.end+ss:.1f}] {s.text}" for s in m.transcribe(f,language="ar")[0])
for n in range(1,115):R[n]=ecoute(n,0,16 if n==1 else 8)
R["9fin"]=ecoute(9,3285,64)
Path("coran/verif.json").write_text(json.dumps(R,ensure_ascii=False,indent=0))
