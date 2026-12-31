import json
from common import LINES
base = dict(model="0.6b", refs=["07", "04"], takes=4, seed=101, lines="dev")
long = [s for s, (c, _) in LINES["dev"].items() if c.startswith("long")]
low = dict(temperature=0.7, top_p=0.9, subtalker_temperature=0.7, subtalker_top_p=0.9)
conds = [
    {**base, "run": "06-base"},
    {**base, "run": "06-t07", "sampling": low},
    {**base, "run": "06-t05", "sampling": dict(temperature=0.5, top_p=0.85, subtalker_temperature=0.5, subtalker_top_p=0.85)},
    {**base, "run": "06-subt05", "sampling": dict(subtalker_temperature=0.5, subtalker_top_k=20)},
    {**base, "run": "06-rep11", "sampling": dict(repetition_penalty=1.15)},
    {**base, "run": "06-ref-074S1", "refs": ["07", "04", "S1"]},
    {**base, "run": "06-ref-longer", "refs": ["07", "04", "01", "08"]},
    {**base, "run": "06-xvec", "xvec": True},
    {**base, "run": "06-split", "split": "comma", "lines": long},
]
json.dump(conds, open("c1.json", "w"), indent=1)
