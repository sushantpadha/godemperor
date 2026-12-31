"""Reference conditioning variants. Each returns (audio, transcript) at 24 kHz."""
import librosa
import numpy as np
from scipy.signal import butter, sosfiltfilt
from common import RATE, ROOT

SOURCES = {
    "S1": (ROOT / "private/runs/Film 2/05/S1 measured.wav", "For I am Doom."),
    "latveria": (ROOT / "examples/latveria-does-not-negotiate-you-have/v4.1.mp3", None),
}


def clip(path, top_db=35):
    y, _ = librosa.load(path, sr=RATE)
    return librosa.effects.trim(y, top_db=top_db)[0]


def film(number):
    folder = ROOT / "movie" / number
    return clip(folder / "film.wav"), (folder / "line.txt").read_text().strip()


def latveria_phrase():
    """The first sentence of the approved v4.1 reading, which carries the name."""
    y, _ = librosa.load(SOURCES["latveria"][0], sr=RATE)
    parts = librosa.effects.split(y, top_db=35, frame_length=2048, hop_length=256)
    end = next(b for (_, b), (c, _) in zip(parts, parts[1:]) if c - b > 0.45 * RATE)
    return clip(SOURCES["latveria"][0])[: end - parts[0][0]], "Latveria does not negotiate."


def build(names, gap=0.5):
    audio, words = [], []
    for name in names:
        if name == "latveria":
            y, text = latveria_phrase()
        elif name == "S1":
            y, text = clip(SOURCES["S1"][0]), SOURCES["S1"][1]
        elif name.startswith("dr"):  # reverb removed by dereverb.py; "drl" also cuts below 80 Hz
            number = name[-2:]
            y = clip(ROOT / "private" / "dereverb" / f"{number}.wav")
            if name.startswith("drl"):
                y = sosfiltfilt(butter(4, 80, "highpass", fs=RATE, output="sos"), y).astype(np.float32)
            text = film(number)[1]
        elif name.startswith("c"):  # music and effects removed by separate.py
            y = clip(ROOT / "private" / "clean" / f"{name[1:]}.wav")
            text = film(name[1:])[1]
        else:
            y, text = film(name)
        audio += [y, np.zeros(int(gap * RATE), np.float32)]
        words.append(" ".join(text.split()))
    return np.concatenate(audio[:-1]), " ".join(words)
