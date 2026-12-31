"""The short effect list, on control A only: EQ and grit led by bass, and three lighter full mixes.

    python mix.py [run ...]   # writes private/runs/<run>@<chain>/..., skipping existing; default control A
"""
import sys

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, firwin2, sosfiltfilt

import fx
from addons import body, breath, pitch
from common import RATE, RUNS, line_dir

SOURCE = "ge-17-ref-040509"
LINES = ["a-controller", "c-meeting", "ls-one-thing", "m-pizza"]


def eq(y, target, bass_db):
    """A light film match for the air, then a bass lift."""
    y = fx.match_eq(y, target, 0.25)
    f = [0, 45, 65, 200, 350, 600, RATE / 2]
    db = [-8, 0, bass_db, bass_db, bass_db / 3, 0, 0]
    return fftconvolve(y, firwin2(2047, f, 10 ** (np.array(db) / 20), fs=RATE), mode="same")


def growl(y, level_db=-15):
    low = sosfiltfilt(butter(4, 350, "lowpass", fs=RATE, output="sos"), pitch(y, -12, "preserved"))
    return y + low * fx.rms(y) / (fx.rms(low) + 1e-12) * 10 ** (level_db / 20)


def base(y, target, bass_db=5):
    # Grit first and lighter than before: at 0.3 it added 4-8 dB from 200 Hz to 4 kHz.
    return eq(fx.grit(y, 0.15), target, bass_db)


CHAINS = {
    "bass": lambda y, t: base(y, t),
    "mixA": lambda y, t: breath(growl(body(base(y, t), 0.5)), -24),
    "mixB": lambda y, t: breath(growl(pitch(base(y, t), -0.5, "shifted")), -24),
    "mixC": lambda y, t: breath(growl(body(base(y, t, 8), 0.5), -17), -24),
}

if __name__ == "__main__":
    target = fx.film_spectrum()
    bands = [(50, 100), (100, 200), (200, 500), (500, 1500), (1500, 4000), (4000, 10000)]
    freqs = librosa.fft_frequencies(sr=RATE, n_fft=fx.NFFT)
    energy = lambda y: np.array([fx.spectrum(y)[(freqs >= a) & (freqs < b)].sum() for a, b in bands])
    change = {name: [] for name in CHAINS}
    for run in sys.argv[1:] or [SOURCE]:
        for slug in LINES:
            for source in sorted((RUNS / run / slug).glob("take[1234].wav")):
                y = librosa.load(source, sr=RATE)[0].astype(float)
                for name, effect in CHAINS.items():
                    z = effect(y, target)
                    z = z * min(0.1 / fx.rms(z), 0.95 / np.abs(z).max())
                    change[name].append(10 * np.log10(energy(z * fx.rms(y) / fx.rms(z)) / energy(y)))
                    out = line_dir(f"{run}@{name}", slug) / source.name
                    if not out.exists():
                        sf.write(out, z, RATE, subtype="PCM_24")
    print("change from dry, dB, in", bands)
    for name, rows in change.items():
        print(f"{name:5s}", np.round(np.mean(rows, 0), 1), len(rows), "takes")
