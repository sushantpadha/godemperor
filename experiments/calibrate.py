"""Small CPU-only acoustic calibration for the film-01 phrase.

Usage: python experiments/calibrate.py /path/to/godemperor
"""

import argparse
import json
from pathlib import Path

import librosa
import numpy as np


def measure(path: Path):
    y, sr = librosa.load(path, sr=None, mono=True)
    f0, voiced, _ = librosa.pyin(
        y, fmin=70, fmax=500, sr=sr, frame_length=1024, hop_length=256, fill_na=np.nan
    )
    hz = f0[np.isfinite(f0) & voiced]
    if len(hz) < 4:
        return {
            "file": str(path),
            "voiced_frames": len(hz),
            "rise_semitones": None,
        }
    # Compare the medians of the first and last fifth of voiced frames. This is
    # intentionally a coarse descriptive check, not a pass/fail gate.
    n = max(2, len(hz) // 5)
    start, end = np.median(hz[:n]), np.median(hz[-n:])
    return {
        "file": str(path),
        "duration_s": round(len(y) / sr, 3),
        "voiced_frames": len(hz),
        "median_hz": round(float(np.median(hz)), 1),
        "rise_semitones": round(float(12 * np.log2(end / start)), 2),
        "rms_db": round(
            float(librosa.amplitude_to_db(np.sqrt(np.mean(y * y)) + 1e-12)), 1
        ),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "root", type=Path, help="project root containing movie/ and tests/recordings/"
    )
    args = ap.parse_args()
    files = [
        args.root / "movie/01/film.wav",
        args.root / "movie/01/v4.1.mp3",
        args.root / "tests/recordings/approved.wav",
    ]
    files += sorted((args.root / "tests/recordings").glob("*.mp3"))
    missing = [str(p) for p in files if not p.exists()]
    if missing:
        raise SystemExit("missing calibration inputs: " + ", ".join(missing))
    results = [measure(p) for p in files]
    print(
        json.dumps(
            {
                "method": "librosa.pyin; CPU; coarse first/last fifth pitch rise",
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
