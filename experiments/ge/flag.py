"""Flag takes likely to be the generic voice: a short high burst (the listener's rule), median pitch
above 105 Hz, or mostly clear pitch. All are hints."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import librosa, numpy as np
from burst import bursts
from common import RUNS

def one(p):
    y, sr = librosa.load(p, sr=24000)
    f0, _, _ = librosa.pyin(y, fmin=50, fmax=300, sr=sr, hop_length=240)
    f0 = float(np.nanmedian(f0)) if np.isfinite(f0).any() else 0
    score = json.loads(p.with_suffix(".score.json").read_text())
    review = p.with_suffix(".review.json")
    data = json.loads(review.read_text())
    bad = f0 > 105 or score["clear_share"] > 0.45
    found = bursts(y, sr)
    data["note"] = (f"high burst at {', '.join(f'{t:.1f}' for t in found[:3])} s" if found
                    else f"likely generic voice ({f0:.0f} Hz)" if bad else "")
    bad = bad or bool(found)
    review.write_text(json.dumps(data))
    return p.parent.parent.name, bad

if __name__ == "__main__":
    files = [p for run in sys.argv[1:] for p in (RUNS / run).glob("*/*.wav") if p.with_suffix(".score.json").exists()]
    count = {}
    with ProcessPoolExecutor(8) as pool:
        for run, bad in pool.map(one, files):
            a = count.setdefault(run, [0, 0]); a[0] += bad; a[1] += 1
    for run, (b, n) in sorted(count.items()):
        print(f"{run:28s} likely generic {b}/{n}")
