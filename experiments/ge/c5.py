"""Round 5: reference cleanup on both controls, and intonation clips on 04+05+09. Writes c5.json."""
import json

lines = ["a-controller", "c-meeting", "ls-one-thing", "m-pizza"]
sets = {
    "dr040509": ["dr04", "dr05", "dr09"], "drl040509": ["drl04", "drl05", "drl09"],
    "dr040802": ["dr04", "dr08", "dr02"], "drl040802": ["drl04", "drl08", "drl02"],
    "04050910": ["04", "05", "09", "10"], "10040509": ["10", "04", "05", "09"],
    "04050911": ["04", "05", "09", "11"], "040905": ["04", "09", "05"],
}
json.dump([dict(run=f"17-ref-{k}", model="1.7b", refs=v, takes=3, seed=101, lines=lines)
           for k, v in sets.items()], open("c5.json", "w"), indent=1)
