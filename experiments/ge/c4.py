import json
lines = ["a-controller", "a-latveria", "c-meeting", "lw-parliamentary", "ls-one-thing", "m-pizza"]
sets = {"0409": ["04", "09"], "040902": ["04", "09", "02"], "040802": ["04", "08", "02"],
        "040908": ["04", "09", "08"], "090504": ["09", "05", "04"], "04050902": ["04", "05", "09", "02"],
        "clean040509": ["c04", "c05", "c09"]}
json.dump([dict(run=f"17-ref-{k}", model="1.7b", refs=v, takes=3, seed=101, lines=lines)
           for k, v in sets.items()], open("c4.json", "w"), indent=1)
