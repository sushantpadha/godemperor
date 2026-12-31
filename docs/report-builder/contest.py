import json,sys
sys.path.insert(0,".")
from pathlib import Path
from pipeline import Performer,rank,normalise
def main():
    p=Performer(); t=normalise(Path("examples/every-empire-begins-with-a-man/line.txt").read_text())
    k=list(p.takes(dict(text=t,pace=p.config["pace"]),0)); o=rank(k,p.config)
    keys=("pace","similarity","high_share","clear_share","bright","ending","faults","cost")
    Path("docs/report-builder/contest.json").write_text(json.dumps(dict(text=t,takes=[{x:c[x] for x in keys}|dict(chosen=c is o[0]) for c in k]),default=float)); p.pool.shutdown()
    for c in k: print("T",c["faults"],round(c["clear_share"],2),round(c["bright"]),round(c["cost"],2),c is o[0],c["heard"]["heard"])
if __name__=="__main__": main()
