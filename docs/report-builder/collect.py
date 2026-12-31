import json,sys,os
os.environ["CUDA_VISIBLE_DEVICES"]=""
sys.path.insert(0,".")
import numpy as np
from pathlib import Path
from judge import *
from pipeline import normalise
j=Judge(); rows=[]
def one(path,text):
    a=read(path); s,e,p=speech(a); h=j.listen(a,text); f0=pitch(a)
    cut=a[int(max(0,s-.05)*RATE):int((e+.1)*RATE)]; n=len(cut)//240; off=max(0,s-.05)
    return dict(shown=len(cut)/RATE,pace=pace(a,spoken(text)),pauses=[round((y-x)*1000) for x,y in p],peaks=[round(float(v),3) for v in np.abs(cut[:n*240].reshape(240,n)).max(1)],
        words=[[w["word"],round(w["start"]-off,2),round(w["end"]-off,2)] for w in h["words"]],heard=h["heard"],error=h["error"],
        pitch=[[round(i*.02-off,2),round(float(v))] for i,v in enumerate(f0) if v==v],clear=round(register(a,115,0)[2],2),bright=round(brightness(a),1))
for d in sorted(Path("movie").glob("[01]*")):
    t=(d/"line.txt").read_text().strip(); r=json.loads((d/"v4.1.json").read_text())
    rows.append(dict(id=d.name,text=t,passed=r["passed"],faults=r["faults"],film=one(d/"film.wav",normalise(t)),ours=one(d/"v4.1.mp3",normalise(t))))
Path("docs/report-builder/film.json").write_text(json.dumps(rows))
for r in rows: print(r["id"],r["passed"],r["faults"],*[(round(r[k]["pace"],1),r[k]["pauses"],r[k]["clear"],r[k]["bright"],round(r[k]["error"],2)) for k in("film","ours")])
for k in("film","ours"): print(k,sum(sum(r[k]["pauses"]) for r in rows),min(r[k]["pace"] for r in rows),max(r[k]["pace"] for r in rows),np.median([r[k]["bright"] for r in rows]))
