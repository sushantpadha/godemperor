import json
base = dict(takes=4, seed=101, lines="dev", refs=["04", "05", "09"])
conds = [
    {**base, "run": "06-ref-040509", "model": "0.6b"},
    {**base, "run": "17-ref-040509", "model": "1.7b"},
]
json.dump(conds, open("c3.json", "w"), indent=1)
