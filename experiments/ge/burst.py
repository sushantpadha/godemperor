"""A short loud jump to high pitch, or a squeak above the pitch tracker's range."""
import librosa
import numpy as np


def bursts(y, sr=24000, high=160, over=3, above_hz=700, share=0.6):
    """Start times of the bursts in a take."""
    f0, _, _ = librosa.pyin(y, fmin=50, fmax=350, sr=sr, hop_length=240)
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=240))[:, : len(f0)]
    db = 20 * np.log10(librosa.feature.rms(y=y, hop_length=240)[0][: len(f0)] + 1e-9)
    loud = db > db.max() - 12
    low = loud & (f0 < 120)
    jump = (f0 > high) & (db > np.median(db[low]) + over) if low.any() else np.zeros(len(f0), bool)
    # A squeak is one narrow tone, which keeps sibilants and other noise out.
    power = S**2
    peak = S.argmax(0)
    narrow = sum(power[np.clip(peak + k, 0, len(S) - 1), np.arange(S.shape[1])] for k in range(-2, 3))
    hz = librosa.fft_frequencies(sr=sr, n_fft=1024)[peak]
    squeak = (db > db.max() - 18) & (hz > above_hz) & (narrow > share * power.sum(0))
    found = []
    for mask, frames in ((jump, 4), (squeak, 2)):
        edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
        found += [a / 100 for a, b in zip(edges[::2], edges[1::2]) if b - a >= frames]
    return sorted(found)
