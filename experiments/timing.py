"""Check whole takes and test extending existing quiet breaks."""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from alignment import Aligner


def extend(y, sr, words, targets):
    edits = []
    for i, seconds in reversed(targets):
        lo, hi = [round(t * sr) for t in (words[i - 1]["end"], words[i]["start"])]
        if lo < 0 or hi - lo < sr * 0.10:
            continue
        step = sr // 100
        frames = y[lo:hi][: ((hi - lo) // step) * step].reshape(-1, step)
        rms = np.sqrt(np.mean(frames**2, axis=1))
        quiet = rms < np.max(np.abs(y)) * 0.013
        runs = np.flatnonzero(np.diff(np.r_[False, quiet, False])).reshape(-1, 2)
        if len(runs) == 0:
            continue
        a, b = max(runs, key=lambda x: x[1] - x[0])
        gap = (b - a) * step / sr
        extra = round((seconds - gap) * sr)
        if gap < 0.07 or extra < 0.05 * sr:
            continue
        at = int(lo + (a + b) // 2 * step)
        fade = sr // 200
        y[at - fade : at] *= np.linspace(1, 0, fade)
        y[at : at + fade] *= np.linspace(0, 1, fade)
        y = np.insert(y, at, np.zeros(extra))
        edits.append({"after": i, "original": gap, "added": extra / sr})
    return y, edits


def main():
    torch.set_num_threads(4)
    run = Path(sys.argv[1])
    plan = json.loads((run / "plan.json").read_text())
    aligner = Aligner()
    for wav in sorted(run.glob("[0-9][0-9]/*.wav")):
        line = wav.parent.name
        report = wav.with_suffix(".analysis.json")
        if report.exists():
            continue
        y, sr = sf.read(wav, dtype="float32")
        result = aligner.listen(y, plan["texts"][line], sr)
        edited, edits = extend(
            y.copy(), sr, result["words"], plan["timing"].get(line, [])
        )
        if edits:
            dest = run / "paced" / line
            dest.mkdir(exist_ok=True, parents=True)
            sf.write(dest / wav.name, edited, sr, subtype="FLOAT")
        result["edits"] = edits
        result["peak"] = float(np.max(np.abs(y)))
        report.write_text(json.dumps(result, indent=2))
        print(line, wav.stem, result["heard"], result["error"], edits, flush=True)


if __name__ == "__main__":
    main()
