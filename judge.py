"""Score a recording against the words it should contain, with no listener."""
import json
import os
import re
import subprocess
from pathlib import Path

import numpy as np

RATE = 24000
CTC_MODEL = os.getenv("JUDGE_MODEL", "/mnt/data/models/wav2vec2-base-960h")
CTC_FALLBACK = "facebook/wav2vec2-base-960h"
PAUSE_DB = -26  # A frame this far below the loud passages counts as silence.


def read(path):
    data = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ar", str(RATE), "-ac", "1", "-f", "f32le", "-"],
        capture_output=True, check=True).stdout
    return np.frombuffer(data, "<f4")


def spoken(text):
    if re.search(r"\d", text):
        raise ValueError("Spell out numbers so the judge knows how they should sound")
    text = text.replace("\u2019", "'").upper()
    words = [re.sub(r"[^A-Z']", "", w).strip("'") for w in re.split(r"[\s\-\u2013\u2014]+", text)]
    return [w for w in words if w]


def syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())
    count = len(re.findall(r"[aeiouy]+", word))
    count += len(re.findall(r"i(?:ous|um|a(?!l|n)|or)|eous", word)) if len(word) > 4 else 0
    count -= len(re.findall(r"(?:tion|sion|cious|tious|geous|gious)", word)) and bool(
        re.search(r"[ct]ious|geous|gious", word))
    if re.search(r"[^aeiouyl]e$|[^aeiouytd]ed$|[^aeiouysxzcg]es$|[aeiouy]le$", word):
        count -= 1
    return max(count, 1)


def levels(audio, rate=RATE):
    """Loudness of each 10 ms frame, in dB relative to the loud passages."""
    hop, size = rate // 100, rate // 25
    padded = np.pad(np.asarray(audio, dtype=float), (size // 2, size))
    frames = np.lib.stride_tricks.sliding_window_view(padded, size)[::hop][:len(audio) // hop + 1]
    db = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-9)
    return db - np.percentile(db, 95)


def speech(audio, rate=RATE):
    """Return speech start, speech end and pauses of 150 ms or longer, in seconds."""
    active = np.flatnonzero(levels(audio, rate) > PAUSE_DB)
    if not active.size:
        raise ValueError("Silent recording")
    jumps = np.flatnonzero(np.diff(active) > 15)
    pauses = [(float(active[i] / 100 + .01), float(active[i + 1] / 100)) for i in jumps]
    return active[0] / 100, active[-1] / 100 + .01, pauses


def pace(audio, words, rate=RATE):
    start, end, pauses = speech(audio, rate)
    return sum(map(syllables, words)) / (end - start - sum(b - a for a, b in pauses))


def pitch(audio, rate=RATE):
    """Pitch in Hz every 20 ms. Frames without a clear pitch, such as growls, are NaN."""
    import librosa

    x = librosa.resample(np.pad(np.asarray(audio, np.float32), rate // 10), orig_sr=rate, target_sr=16000)
    f0, voiced, sure = librosa.pyin(x, fmin=55, fmax=400, sr=16000, frame_length=1024,
                                    hop_length=320, resolution=.2)
    return np.where(voiced & (sure > .1), f0, np.nan)[5:]


def register(audio, limit, last_word, rate=RATE):
    """Return the share of pitched time above the limit, how far the last word rises,
    and the share of loud time with a clear pitch.

    The rise is the last word's pitch divided by the limit. Growls have no pitch,
    so a voice that ends in a growl returns zero. A high clear share means a smooth
    voice: the film clips stay at 30% or less.
    """
    f0 = pitch(audio, rate)
    loud = levels(audio, rate)[::2][:len(f0)] > -20
    clear = ~np.isnan(f0[:len(loud)]) & loud
    voiced = f0[~np.isnan(f0)]
    ending = f0[int(last_word * 50):]
    ending = ending[~np.isnan(ending)]
    return (float((voiced > limit).mean()) if len(voiced) >= 5 else 0.0,
            float(np.median(ending) / limit) if len(ending) >= 3 else 0.0,
            float(clear.sum() / max(loud.sum(), 1)))


def brightness(audio, rate=RATE):
    """Energy from 2 to 8 kHz against everything above 60 Hz, in dB. Growl adds to it."""
    frames = np.lib.stride_tricks.sliding_window_view(np.asarray(audio, float), 1024)[::rate // 100]
    power = (np.abs(np.fft.rfft(frames * np.hanning(1024), axis=1)) ** 2).mean(0)
    freq = np.fft.rfftfreq(1024, 1 / rate)
    return float(10 * np.log10(power[(freq >= 2000) & (freq < 8000)].sum() / power[freq >= 60].sum() + 1e-9))


def align(logp, tokens, blank=0):
    """Viterbi path through the CTC lattice. Returns the frames assigned to each token."""
    states = np.full(2 * len(tokens) + 1, blank)
    states[1::2] = tokens
    if len(logp) < len(tokens):
        raise ValueError("Recording is too short for its words")
    skip = np.zeros(len(states), bool)
    skip[2:] = (states[2:] != blank) & (states[2:] != states[:-2])
    score = np.full(len(states), -np.inf)
    score[:2] = logp[0, states[:2]]
    back = np.zeros((len(logp), len(states)), np.int8)
    for t in range(1, len(logp)):
        options = np.stack([score, np.r_[-np.inf, score[:-1]],
                            np.where(skip, np.r_[-np.inf, -np.inf, score[:-2]], -np.inf)])
        back[t] = options.argmax(0)
        score = options.max(0) + logp[t, states]
    state = len(states) - 1 if score[-1] >= score[-2] else len(states) - 2
    spans = [[] for _ in tokens]
    for t in range(len(logp) - 1, -1, -1):
        if state % 2:
            spans[state // 2].append(t)
        state -= int(back[t, state])
    return [span[::-1] for span in spans]


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (x != y))
    return row[-1]


class Judge:
    def __init__(self):
        import torch
        from transformers import Wav2Vec2ForCTC

        source = CTC_MODEL if Path(CTC_MODEL).is_dir() else CTC_FALLBACK
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = Wav2Vec2ForCTC.from_pretrained(source).eval().to(self.device)
        vocab = Path(source) / "vocab.json"
        if not vocab.is_file():
            from huggingface_hub import hf_hub_download
            vocab = hf_hub_download(source, "vocab.json")
        self.vocab = json.loads(Path(vocab).read_text())
        self.letters = {v: k for k, v in self.vocab.items()}

    def listen(self, audio, text, rate=RATE):
        """Score every word by how well its letters stand out in the audio alone.

        Each letter gets its log probability margin against the best rival.
        Zero means the letter won. Clarity is the mean over a word. There is no language model, so a slurred word
        scores badly even when the sentence makes it easy to guess.
        """
        import torch
        from scipy.signal import resample_poly

        words = spoken(text)
        x = resample_poly(np.asarray(audio, dtype=np.float32), 16000, rate)
        x = np.pad((x - x.mean()) / (x.std() + 1e-7), 1600)
        with torch.inference_mode():
            logits = self.model(torch.tensor(x, dtype=torch.float32, device=self.device)[None]).logits[0]
        logp = torch.log_softmax(logits.float(), -1).cpu().numpy()
        best = [int(k) for k in logp.argmax(1)]
        heard = "".join(self.letters[k] for i, k in enumerate(best)
                        if k and (i == 0 or k != best[i - 1])).replace("|", " ").split()
        joined = "|" + "|".join(words) + "|"  # The model also marks the outer word boundaries.
        spans = align(logp, [self.vocab[c] for c in joined])
        inside = {t for c, span in enumerate(spans) if joined[c] != "|" for t in span}
        # A letter that wins a frame the words don't need is a sound that should not be there.
        extra = [(float(logp[t].max() - logp[t, [0, 4]].max()), self.letters[best[t]])
                 for t in range(len(best)) if t not in inside and best[t] > 4]
        rows, at = [], 1
        for word in words:
            chars = range(at, at + len(word))
            # The blank symbol counts as a rival, or a missing letter would score as clear.
            margin = [max(logp[t, self.vocab[joined[c]]] - logp[t].max() for t in spans[c]) for c in chars]
            rows.append(dict(word=word, start=round(spans[at][0] * .02 - .1, 2),
                             end=round(spans[at + len(word) - 1][-1] * .02 - .08, 2),
                             clarity=round(float(np.mean(margin)), 2),
                             letters=[round(float(m), 1) for m in margin]))
            at += len(word) + 1
        return dict(heard=" ".join(heard), words=rows,
                    # A perfect transcript overrules one stray frame.
                    extra=[letter for margin, letter in extra if margin > 3 and heard != words],
                    error=round(distance(" ".join(heard), " ".join(words)) / len(" ".join(words)), 3),
                    clarity=round(float(np.mean([r["clarity"] for r in rows])), 2),
                    weakest=min(rows, key=lambda r: r["clarity"]))
