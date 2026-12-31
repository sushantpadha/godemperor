import json
from common import LINES
base = dict(model="1.7b", refs=["07", "04"], takes=4, seed=101, lines="dev")
long = [s for s, (c, _) in LINES["dev"].items() if c.startswith("long")]
conds = [
    {**base, "run": "17-base"},
    {**base, "run": "17-xvec", "xvec": True},
    {**base, "run": "17-rep11", "sampling": dict(repetition_penalty=1.15)},
    {**base, "run": "06-xvec-rep11-split", "model": "0.6b", "xvec": True, "split": "comma", "sampling": dict(repetition_penalty=1.1)},
]
json.dump(conds, open("c2.json", "w"), indent=1)
