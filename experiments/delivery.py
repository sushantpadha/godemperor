"""Compare timing and expressive accents on the same recording."""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from alignment import Aligner
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from stretch import stretch

SR = 24000
# Word weights, pitch changes in semitones and gain changes in dB.
SCORES = {
    "01": (
        [1, 1, 1.06, 1.14, 1.14, 1.14, 1.14, 1.14, 1.36, 1.26],
        [-0.4, -0.7, 0.1, -0.5, -0.4, -0.5, -0.6, -0.7, -1, -2],
        [0, 0, 1, 0, 0, 0, 0, 0, 0, 0.4],
    ),
    "03": (
        [
            1.65,
            1.16,
            1.16,
            1.18,
            1.32,
            0.88,
            0.88,
            1.08,
            1.19,
            1.08,
            1.23,
            1.1,
            1.1,
            1.34,
        ],
        [
            0.6,
            -0.6,
            -1.6,
            -0.7,
            1.1,
            -0.4,
            -0.8,
            -0.6,
            -0.4,
            -0.9,
            0.3,
            -0.4,
            -0.7,
            -1.6,
        ],
        [2.2, -0.5, -1, 0, 1, -4, -4, 0, 0.4, 0, 1.6, 0, 0, 1.1],
    ),
    "04": ([1.26, 1.25, 1.19, 1.4], [0.1, -0.6, -0.9, -2.2], [2, 0, 0, 0.3]),
    "05": ([1.23, 1.32, 1.35, 1.5], [-0.4, -0.2, -0.6, -1.3], [0, 0.5, 0.4, 1.4]),
}
GAPS = {
    "01": {2: 2.35, 3: 0.19},
    "03": {3: 1.05, 5: 2.25, 7: 1.52},
    "04": {1: 0.28},
    "05": {3: 0.52},
}


def trim(y):
    rms = np.sqrt(np.mean(y[: len(y) // 240 * 240].reshape(-1, 240) ** 2, axis=1))
    active = np.flatnonzero(rms > rms.max() * 0.027)
    start = max(0, (active[0] - 7) * 240)
    return y[start : (active[-1] + 14) * 240]


def shape(y, line, words, accent):
    length, pitch, gain = SCORES[line]
    ends = np.array([[w["start"], w["end"]] for w in words])
    centers = ends.mean(axis=1)
    t = np.arange(len(y)) / SR
    rates = np.interp(t, centers, length)
    if line == "01":
        rates[t < ends[2, 0]] = 1
    if line == "05":
        rates[t > ends[-1, 0]] = np.clip(0.62 / max(0.18, np.ptp(ends[-1])), 1.08, 1.85)
    for i in GAPS[line]:
        rates[(t > ends[i - 1, 1] + 0.09) & (t < ends[i, 0] - 0.05)] = 1
    anchors = np.unique(np.r_[0, np.arange(2400, len(y) - 1200, 2400), len(y)])
    target = np.rint(np.r_[0, rates.cumsum()][anchors]).astype(int)
    audio = stretch(y, SR, anchors, target)
    clock = np.interp(np.arange(len(audio)), target, anchors) / SR
    if accent:

        def curve(levels):
            return PchipInterpolator(centers, levels)(
                clock.clip(centers[0], centers[-1])
            )

        audio = audio * 10 ** (curve(gain) / 20)
        speed = 2 ** (curve(pitch) / 12)
        ticks = np.cumsum(1 / speed)
        pos = np.interp(np.arange(1, ticks[-1]), ticks, np.arange(len(audio)))
        audio = map_coordinates(audio, [pos], order=3)
        clock = np.interp(pos, np.arange(len(clock)), clock)
    applied = {}
    for i, gap in reversed(GAPS[line].items()):
        a, b = np.searchsorted(clock, [ends[i - 1, 1], ends[i, 0]])
        size = 120
        section = audio[a:b]
        if len(section) < size * 6:
            continue
        rms = np.sqrt(
            np.mean(
                section[: len(section) // size * size].reshape(-1, size) ** 2, axis=1
            )
        )
        quiet = rms < 0.044 * np.max(abs(audio))
        runs = np.flatnonzero(np.diff(np.r_[False, quiet, False])).reshape(-1, 2)
        if not len(runs):
            continue
        left, right = max(runs, key=lambda x: x[1] - x[0])
        if right - left < 6:
            continue
        extra = int(gap * SR) - (right - left) * size
        if extra < 480:
            continue
        mid = a + int((left + right) / 2 * size)
        fade = 240
        audio[mid - fade : mid] *= np.linspace(1, 0, fade)
        audio[mid : mid + fade] *= np.linspace(0, 1, fade)
        audio = np.insert(audio, mid, np.zeros(extra))
        applied[i] = extra / SR
    return audio, applied


def main():
    torch.set_num_threads(4)
    judge = Aligner()
    dest = Path(sys.argv[1])
    dest.mkdir()
    for j, run in enumerate(sys.argv[2:]):
        for p in sorted(Path(run).glob("??/*.wav")):
            line = p.parent.name
            text = (Path("movie") / line / "line.txt").read_text()
            y, sr = sf.read(p, dtype="float32")
            assert sr == SR
            y = trim(y)
            base = judge.listen(y, text)
            name = (
                ("R" if j == 0 else "S") + p.stem[-1] if p.stem != "opening" else "A303"
            )
            folder = dest / line
            folder.mkdir(exist_ok=True)
            for version in ("source", "measured", "accent"):
                edits = {}
                if version == "source":
                    audio = y
                elif base["error"] > 0.12 or len(y) > 12 * SR:
                    break
                else:
                    audio, edits = shape(y, line, base["words"], version == "accent")
                audio = trim(audio)
                audio *= 0.92 / np.max(abs(audio))
                file = folder / f"{name} {version}.wav"
                sf.write(file, audio, SR, subtype="PCM_24")
                result = judge.listen(audio, text)
                result.update(
                    film=True,
                    source=str(p),
                    extra_seconds=edits,
                    duration=len(audio) / SR,
                )
                file.with_suffix(".review.json").write_text(
                    json.dumps(result, indent=2)
                )
                print(
                    line,
                    file.stem,
                    result["error"],
                    round(len(audio) / SR, 2),
                    list(edits),
                    result["heard"],
                    flush=True,
                )


if __name__ == "__main__":
    main()
