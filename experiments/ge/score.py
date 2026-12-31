"""Automated screen for takes. These are estimates, never listener grades.

    python score.py ge-v41 ge-raw06 ...      # scores every recording without a .score.json
"""
import difflib, json, re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import librosa
import numpy as np

from common import MODELS, RATE, ROOT, RUNS
import judge  # v4.1
import screen

NAMES = ("latveria", "richards", "doom")


def norm(text):
    words = re.findall(r"[a-z]+", text.lower().replace("\u2019", "'").replace("'", ""))
    out = []
    for w in words:
        out.append(next((n for n in NAMES if difflib.SequenceMatcher(None, w, n).ratio() >= 0.7), w))
    return out


def wer(said, heard):
    a, b = norm(said), norm(heard)
    if "".join(a) == "".join(b):
        return 0.0
    return judge.distance(a, b) / max(len(a), 1)


def acoustics(path):
    y = judge.read(path)
    start, end, pauses = judge.speech(y)
    high, _, clear = judge.register(y, 115, max(0, end - 0.6))
    return dict(duration=round(len(y) / RATE, 2), speech=round(end - start, 2),
                longest_pause=round(max((b - a for a, b in pauses), default=0), 2),
                high_share=round(high, 2), clear_share=round(clear, 2), bright=round(judge.brightness(y), 1))


def main():
    files = [p for run in sys.argv[1:] for p in sorted((RUNS / run).glob("*/*"))
             if p.suffix in (".wav", ".mp3") and not p.name.startswith(".")
             and not p.with_suffix(".score.json").exists()]
    if not files:
        return print("nothing to score")
    text = {p: (p.parent / "line.txt").read_text().strip() for p in files}
    import torch
    from faster_whisper import WhisperModel

    asr = WhisperModel("/mnt/data/models/faster-whisper-large-v3-turbo", device="cuda", compute_type="int8_float16")
    heard = {}
    for p in files:
        segments, _ = asr.transcribe(librosa.resample(judge.read(p), orig_sr=RATE, target_sr=16000), language="en", beam_size=5, condition_on_previous_text=False,
                                     vad_filter=False)
        heard[p] = " ".join(s.text.strip() for s in segments)
    del asr

    ctc = judge.Judge()
    aligned = {}
    for p in files:
        try:
            aligned[p] = ctc.listen(judge.read(p), text[p])
        except ValueError as error:
            aligned[p] = dict(error=1.0, heard=str(error), words=[], clarity=-20)
    del ctc
    torch.cuda.empty_cache()

    with ProcessPoolExecutor(6, get_context("spawn")) as pool:
        measured = dict(zip(files, pool.map(acoustics, files)))

    from qwen_tts import Qwen3TTSModel
    model = Qwen3TTSModel.from_pretrained(MODELS["0.6b"], device_map="cuda:0", dtype=torch.bfloat16,
                                          attn_implementation="sdpa")

    def voice(y):
        v = model.model.extract_speaker_embedding(audio=np.array(y, np.float32), sr=RATE)
        v = v.float().flatten().cpu().numpy()
        return v / np.linalg.norm(v)

    anchor = sum(voice(librosa.effects.trim(judge.read(ROOT / "movie" / n / "film.wav"), top_db=35)[0])
                 for n in ("01", "02", "03", "04", "05", "06", "07", "08", "09"))
    anchor /= np.linalg.norm(anchor)
    for p in files:
        y = judge.read(p)
        y = librosa.effects.trim(y, top_db=35)[0]
        sim = float(voice(y) @ anchor)
        # Drift: the weakest 3 s window of a longer take.
        windows = [float(voice(y[i:i + 3 * RATE]) @ anchor)
                   for i in range(0, max(1, len(y) - 3 * RATE + 1), RATE)] if len(y) > 4 * RATE else [sim]
        m = measured[p]
        w = wer(text[p], heard[p])
        syl = sum(map(judge.syllables, judge.spoken(text[p])))
        row = dict(text=text[p], whisper=heard[p], wer=round(w, 3), ctc_heard=aligned[p]["heard"],
                   cer=aligned[p]["error"], similarity=round(sim, 4), min_window=round(min(windows), 4),
                   sec_per_syllable=round(m["speech"] / syl, 3), **m)
        faults = screen.faults(row)
        row["faults"] = faults
        p.with_suffix(".score.json").write_text(json.dumps(row, indent=1))
        review = p.with_suffix(".review.json")
        if not review.exists():
            review.write_text(json.dumps(dict(words=aligned[p]["words"])))
    print(f"scored {len(files)}")


if __name__ == "__main__":
    main()
