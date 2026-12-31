"""Long-term spectrum, pitch and periodicity of voiced-loud audio, per group of recordings."""
import librosa
import numpy as np
from common import ROOT, RUNS

BANDS = [(40, 90), (90, 180), (180, 500), (500, 1500), (1500, 3000), (3000, 6000), (6000, 11000)]


def measure(path):
    y, sr = librosa.load(path, sr=24000)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=240)) ** 2
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    e = S.sum(0)
    loud = e > np.percentile(e, 95) * 0.02
    P = S[:, loud].mean(1)
    total = P[f >= 40].sum()
    bands = [10 * np.log10(P[(f >= a) & (f < b)].sum() / total + 1e-12) for a, b in BANDS]
    f0, voiced, _ = librosa.pyin(y, fmin=50, fmax=300, sr=sr, frame_length=2048, hop_length=240)
    frames = librosa.util.frame(np.pad(y, 1024), frame_length=2048, hop_length=240).T
    peak = []
    for x, on in zip(frames, loud):
        if on:
            x = x - x.mean()
            a = np.fft.irfft(np.abs(np.fft.rfft(x, 4096)) ** 2)
            peak.append(a[80:480].max() / (a[0] + 1e-12))  # 50-300 Hz periodicity
    return bands + [np.nanmedian(f0) if np.isfinite(f0).any() else np.nan, float(np.mean(peak))]


if __name__ == "__main__":
    groups = {f"film {n}": [ROOT / f"movie/{n}/film.wav"] for n in ("04", "05", "09", "07")}
    groups["v4.1 (0.6B)"] = sorted((RUNS / "ge-v41").glob("*/*.mp3"))
    for run in ("ge-17-base", "ge-17-ref-040509", "ge-06-base"):
        groups[run] = sorted((RUNS / run).glob("*/take1.wav"))
    print("group".ljust(18), "  ".join(f"{a}-{b}" for a, b in BANDS), " f0  periodicity")
    for name, files in groups.items():
        m = np.nanmean([measure(p) for p in files], axis=0)
        print(name.ljust(18), "  ".join(f"{v:6.1f}" for v in m[:7]), f" {m[7]:5.0f}  {m[8]:.2f}")
    print()
    for run in ("ge-fx-17c-eq", "ge-fx-17c-breath", "ge-fx-17c-grit", "ge-fx-17c-full", "ge-fx-v41-full"):
        m = np.nanmean([measure(p) for p in sorted((RUNS / run).glob("*/take1.wav"))], axis=0)
        print(run.ljust(18), "  ".join(f"{v:6.1f}" for v in m[:7]), f" {m[7]:5.0f}  {m[8]:.2f}")
