"""Doom effects on existing dry takes. CPU only. Dry files are never touched.

    python fx.py        # writes private/runs/ge-fx-<source>-<variant>/<line>/take1.wav
"""
import json

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, firwin2, fftconvolve, resample_poly, sosfiltfilt

from common import ROOT, RUNS, RATE, free_name, line_dir
from screen import faults

LINES = ["a-controller", "a-latveria", "c-meeting", "lw-parliamentary", "ls-one-thing", "m-pizza"]
SOURCES = {"v41": "ge-v41", "17": "ge-17-base", "17c": "ge-17-ref-040509"}
TARGET = ("04", "05", "09")
NFFT = 2048


def spectrum(y):
    """Average power of the loud frames, smoothed over about a third of an octave."""
    S = np.abs(librosa.stft(y, n_fft=NFFT, hop_length=240)) ** 2
    e = S.sum(0)
    p = S[:, e > np.percentile(e, 95) * 0.02].mean(1)
    p /= p.sum()
    out = p.copy()
    for k in range(1, len(p)):
        out[k] = p[int(k / 1.12): int(k * 1.12) + 1].mean()
    return out


def film_spectrum():
    return np.mean([spectrum(librosa.load(ROOT / f"movie/{n}/film.wav", sr=RATE)[0]) for n in TARGET], axis=0)


def match_eq(y, target, strength):
    f = librosa.fft_frequencies(sr=RATE, n_fft=NFFT)
    db = 10 * np.log10((target + 1e-12) / (spectrum(y) + 1e-12))
    db = np.clip(db * strength, -8, 10)
    db[f < 45] = -12
    return fftconvolve(y, firwin2(1023, f, 10 ** (db / 20), fs=RATE), mode="same")


def breath(y, level_db, seed=0):
    """Add air that follows the voice, strongest where a syllable starts."""
    noise = np.random.default_rng(seed).standard_normal(len(y))
    noise = sosfiltfilt(butter(2, [900, 7000], "bandpass", fs=RATE, output="sos"), noise)
    env = sosfiltfilt(butter(2, 18, fs=RATE, output="sos"), np.abs(y)).clip(0)
    rise = np.maximum(np.gradient(env), 0)
    env = env + 0.6 * env.max() * rise / (rise.max() + 1e-12)
    air = noise * env
    return y + air * (rms(y) / (rms(air) + 1e-12)) * 10 ** (level_db / 20)


def grit(y, mix):
    """Saturate the body of the voice, unevenly, and blend it under the clean signal."""
    body = sosfiltfilt(butter(2, [120, 2500], "bandpass", fs=RATE, output="sos"), y)
    x = body / (np.abs(body).max() + 1e-12) * 5
    hot = np.tanh(x + 0.4) - np.tanh(0.4)
    hot = sosfiltfilt(butter(2, [200, 5000], "bandpass", fs=RATE, output="sos"), hot)
    return y + mix * hot * rms(y) / (rms(hot) + 1e-12)


def deeper(y):
    """Play 6% slower: about one semitone lower, formants included, with no phase vocoder."""
    return resample_poly(y, 100, 94)


def rms(y):
    return float(np.sqrt(np.mean(y[np.abs(y) > 0.015] ** 2))) if (np.abs(y) > 0.015).any() else 1e-9


VARIANTS = {
    "eq": lambda y, t: match_eq(y, t, 0.7),
    "breath": lambda y, t: breath(match_eq(y, t, 0.7), -20),
    "air": lambda y, t: breath(grit(match_eq(deeper(y), t, 0.7), 0.25), -13),
    "grit": lambda y, t: grit(match_eq(y, t, 0.7), 0.3),
    "full": lambda y, t: breath(grit(match_eq(deeper(y), t, 0.7), 0.25), -21),
}


def pick(folder):
    """The first take without an automated fault, or else the first take."""
    takes = sorted(p for p in folder.glob("*") if p.suffix in (".wav", ".mp3"))
    for p in takes:
        score = p.with_suffix(".score.json")
        if score.exists() and not faults(json.loads(score.read_text())):
            return p
    return takes[0]


if __name__ == "__main__":
    target = film_spectrum()
    for short, run in SOURCES.items():
        for slug in LINES:
            source = pick(RUNS / run / slug)
            y, _ = librosa.load(source, sr=RATE)
            for name, effect in VARIANTS.items():
                out = free_name(line_dir(f"ge-fx-{short}-{name}", slug), "take1")
                z = effect(y.astype(float), target)
                z *= min(0.1 / rms(z), 0.95 / np.abs(z).max())
                sf.write(out, z, RATE, subtype="PCM_24")
                out.with_suffix(".meta.json").write_text(json.dumps(
                    dict(source=str(source.relative_to(RUNS)), effect=name, target=TARGET)))
    print("done")
