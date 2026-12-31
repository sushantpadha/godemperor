"""Round 6: intonation on control B (04+08+02). Writes c6.json."""
import json

lines = ["a-controller", "c-meeting", "ls-one-thing", "m-pizza"]
sets = {"04080205": ["04", "08", "02", "05"], "05040802": ["05", "04", "08", "02"],
        "040805": ["04", "08", "05"], "040801": ["04", "08", "01"]}
conditions = [dict(run=f"17-ref-{k}", model="1.7b", refs=v, takes=3, seed=101, lines=lines) for k, v in sets.items()]
# B itself with more random sampling (the default temperature is 0.9).
conditions.append(dict(run="17-ref-040802t", model="1.7b", refs=["04", "08", "02"], takes=3, seed=101,
                       lines=lines, sampling={"temperature": 1.15}))
json.dump(conditions, open("c6.json", "w"), indent=1)
