"""Test a short change of texture on the accusation and closing command."""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from alignment import Aligner
from scipy.signal import butter, sosfiltfilt


def main():
    torch.set_num_threads(4)
    folder = Path(sys.argv[1]) / "03"
    src = folder / "R1 accent.wav"
    y, sr = sf.read(src)
    data = json.loads(src.with_suffix(".review.json").read_text())
    words = data["words"]
    t = np.arange(len(y)) / sr
    for idx in [4, 13]:
        w = words[idx]
        mask = np.interp(
            t,
            [w["start"] - 0.04, w["start"] + 0.06, w["end"], w["end"] + 0.07],
            [0, 1, 1, 0],
        )
        harmonics = sosfiltfilt(
            butter(2, [450, 4400], fs=sr, btype="bandpass", output="sos"),
            np.tanh(4 * y),
        )
        y += 0.14 * mask * harmonics
    # Taper the tail of "you" at the level dip before "have".
    end = round(words[3]["start"] * sr)
    mid = end - round(0.04 * sr)
    n = round(0.06 * sr)
    y[mid - n : mid] *= np.linspace(1, 0, n) ** 2
    y[mid:end] *= np.linspace(0, 1, end - mid)
    y = np.insert(y, mid, np.zeros(sr))
    y *= 0.92 / max(abs(y))
    result = Aligner().listen(y, (Path("movie/03/line.txt")).read_text())
    result.update(film=True, source=src.name, duration=len(y) / sr)
    print(result["heard"], result["error"])
    sf.write(folder / "R1 command.wav", y, sr, subtype="PCM_24")
    (folder / "R1 command.review.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
