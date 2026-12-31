"""Process dry reference-set takes. The base chain is film EQ plus grit; add-ons sit on top of it.

    python addons.py       # writes private/runs/<run>@<chain>/<line>/takeN.wav, skipping existing
"""
import subprocess
from concurrent.futures import ProcessPoolExecutor

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

import fx
from common import RUNS, RATE, line_dir

SETS = ["040509", "040802", "04050902", "dr040509", "drl040509", "dr040802", "drl040802",
        "04050910", "10040509", "04050911", "040905"]
CHAINS = ["base", "deep1", "chest2", "body", "growl", "breath", "growlbreath",
          "bodygrowl", "full", "fullbig", "fulldeep"]


def pitch(y, semitones, formant):
    """Shift pitch without changing length. Shifted formants sound like a bigger body."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-af",
         f"rubberband=pitch={2 ** (semitones / 12):.4f}:formant={formant}:pitchq=quality",
         "-f", "f32le", "-"], input=y.astype("<f4").tobytes(), capture_output=True, check=True).stdout
    z = np.frombuffer(out, "<f4").astype(float)
    return np.pad(z, (0, max(0, len(y) - len(z))))[: len(y)]


def growl(y):
    """A quiet octave-down layer under the voice."""
    low = sosfiltfilt(butter(4, 350, "lowpass", fs=RATE, output="sos"), pitch(y, -12, "preserved"))
    return y + low * fx.rms(y) / (fx.rms(low) + 1e-12) * 10 ** (-9 / 20)


def breath(y, level_db=-22):
    """Air shaped by the voice's own resonances, only while the voice sounds. Stationary
    filtered noise, the first attempt, read as static behind the speech."""
    S = librosa.stft(y.astype(np.float32), n_fft=1024, hop_length=120)
    mag = np.abs(S)
    cep = np.fft.irfft(np.log(mag + 1e-6), axis=0)
    cep[30:-30] = 0
    shape = np.exp(np.fft.rfft(cep, axis=0).real)
    phase = np.exp(2j * np.pi * np.random.default_rng(0).random(S.shape))
    energy = mag.sum(0)
    gate = np.clip(energy / (np.percentile(energy, 90) + 1e-9), 0, 1) ** 1.5
    air = librosa.istft(shape * phase * gate, hop_length=120, length=len(y))
    air = sosfiltfilt(butter(2, [1500, 8000], "bandpass", fs=RATE, output="sos"), air)
    return y + air * fx.rms(y) / (fx.rms(air) + 1e-12) * 10 ** (level_db / 20)


def body(y, semitones=1.5):
    """Lower the formants and keep the pitch: the same note from a bigger chest."""
    return pitch(pitch(y, -semitones, "shifted"), semitones, "preserved")


def chest2(y):
    """The chest lift alone. The saturated harmonics of the first version buzzed."""
    return y + 0.5 * sosfiltfilt(butter(2, [80, 220], "bandpass", fs=RATE, output="sos"), y)


def full(y, formants=1.0):
    """Everything that worked, layered: body, chest, growl and quieter breath."""
    return breath(growl(chest2(body(y, formants))), -24)


ADD = {"base": lambda y: y, "deep1": lambda y: pitch(y, -1, "shifted"), "body": body,
       "growl": growl, "breath": breath, "growlbreath": lambda y: breath(growl(y)), "chest2": chest2,
       "bodygrowl": lambda y: growl(body(y, 1.0)), "full": full, "fullbig": lambda y: full(y, 1.5),
       "fulldeep": lambda y: breath(growl(chest2(pitch(y, -1, "shifted"))), -24)}


def render(source):
    run, slug = source.parent.parent.name, source.parent.name
    todo = [c for c in CHAINS if not (RUNS / f"{run}@{c}" / slug / source.name).exists()]
    if not todo:
        return 0
    y, _ = librosa.load(source, sr=RATE)
    base = fx.VARIANTS["grit"](y.astype(float), fx.film_spectrum())
    for chain in todo:
        z = ADD[chain](base)
        z = z * min(0.1 / fx.rms(z), 0.95 / np.abs(z).max())
        sf.write(line_dir(f"{run}@{chain}", slug) / source.name, z, RATE, subtype="PCM_24")
    return len(todo)


if __name__ == "__main__":
    lines = set(fx.LINES)
    files = [p for k in SETS for p in sorted((RUNS / f"ge-17-ref-{k}").glob("*/take[1234].wav")) if p.parent.name in lines]
    with ProcessPoolExecutor(8) as pool:
        print("wrote", sum(pool.map(render, files)), "from", len(files), "dry takes")
