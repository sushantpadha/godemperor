"""Pitch movement in each film clip: range, and how far the last stretch sits from the middle."""
import librosa
import numpy as np
from common import ROOT

for folder in sorted((ROOT / "movie").glob("[0-9]*")):
    y, sr = librosa.load(folder / "film.wav", sr=24000)
    y = librosa.effects.trim(y, top_db=35)[0]
    f0, voiced, _ = librosa.pyin(y, fmin=45, fmax=300, sr=sr, hop_length=240, frame_length=2048)
    if np.isnan(f0).all():
        print(folder.name, "no pitch found")
        continue
    st = 12 * np.log2(f0[~np.isnan(f0)] / np.nanmedian(f0))
    end = np.median(st[-25:])
    print(f"{folder.name} {len(y)/sr:4.1f}s median {np.nanmedian(f0):4.0f} Hz  range {np.percentile(st, 90) - np.percentile(st, 10):4.1f} st  "
          f"end {end:+5.1f} st  voiced {len(st):3d}  {(folder / 'line.txt').read_text().strip()}")
