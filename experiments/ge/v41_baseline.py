"""Run the frozen v4.1 pipeline on the test lines, writing only into v5."""
import json, sys, time
from common import LINES, line_dir, free_name

import torch
import pipeline  # v4.1

if __name__ == "__main__":
    split = sys.argv[1] if len(sys.argv) > 1 else "dev"
    performer = pipeline.Performer()
    for slug, (_, text) in LINES[split].items():
        folder = line_dir("ge-v41", slug)
        out = free_name(folder, "v41", ".mp3")
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        report = performer.perform(text, out, 0)
        cost = dict(seconds=round(time.monotonic() - start, 1),
                    peak_mb=round(torch.cuda.max_memory_allocated() / 2**20),
                    tried=sum(p["tried"] for p in report["phrases"]))
        out.with_suffix(".cost.json").write_text(json.dumps(cost))
        print(slug, report["passed"], cost, report["faults"], flush=True)
    performer.pool.shutdown()
