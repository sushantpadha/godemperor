import json
import os
import re
from pathlib import Path

import numpy as np

RATE = 24000
CTC_MODEL = os.getenv("JUDGE_MODEL", "/mnt/data/models/wav2vec2-base-960h")


def spoken(text):
    if re.search(r"\d", text):
        raise ValueError("Spell out numbers so the judge knows how they should sound")
    text = text.replace("\u2019", "'").upper()
    words = [
        re.sub(r"[^A-Z']", "", w).strip("'")
        for w in re.split(r"[\s\-\u2013\u2014]+", text)
    ]
    return [w for w in words if w]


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
        options = np.stack(
            [
                score,
                np.r_[-np.inf, score[:-1]],
                np.where(skip, np.r_[-np.inf, -np.inf, score[:-2]], -np.inf),
            ]
        )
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
            previous, row[j] = (
                row[j],
                min(row[j] + 1, row[j - 1] + 1, previous + (x != y)),
            )
    return row[-1]


class Aligner:
    def __init__(self):
        from transformers import Wav2Vec2ForCTC

        source = CTC_MODEL
        self.device = "cpu"
        self.model = Wav2Vec2ForCTC.from_pretrained(source).eval().to(self.device)
        vocab = Path(source) / "vocab.json"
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
            logits = self.model(
                torch.tensor(x, dtype=torch.float32, device=self.device)[None]
            ).logits[0]
        logp = torch.log_softmax(logits.float(), -1).cpu().numpy()
        best = [int(k) for k in logp.argmax(1)]
        heard = (
            "".join(
                self.letters[k]
                for i, k in enumerate(best)
                if k and (i == 0 or k != best[i - 1])
            )
            .replace("|", " ")
            .split()
        )
        joined = (
            "|" + "|".join(words) + "|"
        )  # The model also marks the outer word boundaries.
        spans = align(logp, [self.vocab[c] for c in joined])
        inside = {t for c, span in enumerate(spans) if joined[c] != "|" for t in span}
        # A letter that wins a frame the words don't need is a sound that should not be there.
        extra = [
            (float(logp[t].max() - logp[t, [0, 4]].max()), self.letters[best[t]])
            for t in range(len(best))
            if t not in inside and best[t] > 4
        ]
        rows, at = [], 1
        for word in words:
            chars = range(at, at + len(word))
            # The blank symbol counts as a rival, or a missing letter would score as clear.
            margin = [
                max(logp[t, self.vocab[joined[c]]] - logp[t].max() for t in spans[c])
                for c in chars
            ]
            rows.append(
                {
                    "word": word,
                    "start": round(spans[at][0] * 0.02 - 0.1, 2),
                    "end": round(spans[at + len(word) - 1][-1] * 0.02 - 0.08, 2),
                    "clarity": round(float(np.mean(margin)), 2),
                    "letters": [round(float(m), 1) for m in margin],
                }
            )
            at += len(word) + 1
        return {
            "heard": " ".join(heard),
            "words": rows,
            # A perfect transcript overrules one stray frame.
            "extra": [
                letter for margin, letter in extra if margin > 3 and heard != words
            ],
            "error": round(
                distance(" ".join(heard), " ".join(words)) / len(" ".join(words)), 3
            ),
            "clarity": round(float(np.mean([r["clarity"] for r in rows])), 2),
            "weakest": min(rows, key=lambda r: r["clarity"]),
        }
