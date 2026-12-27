"""Index each whole take and its timing variant in the local Listening Room."""

import json
import shutil
import sys
from pathlib import Path


def main():
    run = Path(sys.argv[1])
    plan = json.loads((run / "plan.json").read_text())
    rows = sorted(run.glob("[0-9][0-9]/*.analysis.json"))
    if len(rows) != len(plan["seeds"]) * len(plan["texts"]) * 2:
        raise SystemExit("Incomplete analysis")
    out = run.parents[1] / "runs" / sys.argv[2]
    out.mkdir()
    for report in rows:
        info = json.loads(report.read_text())
        line = report.parent.name
        base = report.name.split(".")[0]
        folder = out / line
        folder.mkdir(exist_ok=True)
        for variant in ["raw", "paced"]:
            if variant == "paced" and not info["edits"]:
                continue
            src = run if variant == "raw" else run / "paced"
            dest = folder / f"{base} {variant}.wav"
            shutil.copyfile(src / line / f"{base}.wav", dest)
            words = []
            for n, w in enumerate(info["words"]):
                delay = (
                    sum(e["added"] for e in info["edits"] if e["after"] <= n)
                    if variant == "paced"
                    else 0
                )
                words.append(
                    {
                        "word": w["word"],
                        "start": w["start"] + delay,
                        "end": w["end"] + delay,
                    }
                )
            dest.with_suffix(".review.json").write_text(
                json.dumps({"film": True, "words": words, "source": run.name})
            )


if __name__ == "__main__":
    main()
