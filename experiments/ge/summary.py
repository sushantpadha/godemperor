"""Summarise scored runs: rate of clean first takes and fault counts, by category."""
import json, sys
from collections import Counter

from common import LINES, RUNS
from screen import faults as screen

cats = {s: c for split in LINES.values() for s, (c, _) in split.items()}
for run in sys.argv[1:]:
    rows = [(p.parent.name, json.loads(p.read_text())) for p in sorted((RUNS / run).glob("*/*.score.json"))]
    for _, r in rows:
        r["faults"] = screen(r)
    if not rows:
        continue
    clean = [s for s, r in rows if not r["faults"]]
    faults = Counter(f for _, r in rows for f in r["faults"])
    by = {}
    for s, r in rows:
        a = by.setdefault(cats.get(s, "?"), [0, 0])
        a[0] += not r["faults"]
        a[1] += 1
    lines = {s for s, _ in rows}
    print(f"{run:24s} clean {len(clean)}/{len(rows)}  lines with a clean take {len(set(clean))}/{len(lines)}  "
          f"sim {sum(r['similarity'] for _, r in rows) / len(rows):.4f}  wer {sum(r['wer'] for _, r in rows) / len(rows):.3f}  "
          f"{dict(faults)}  " + " ".join(f"{k}:{a}/{b}" for k, (a, b) in sorted(by.items())))
