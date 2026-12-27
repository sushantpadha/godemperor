"""Compare film reference pairs with identical text and sampling."""

import json
import time
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
import torch
from huggingface_hub import snapshot_download
from qwen_tts import Qwen3TTSModel

ROOT = Path(__file__).resolve().parents[1]
TEXTS = {
    "01": "Something's coming... Something, we may not be able to deter.",
    "03": "All of you... have lived... stolen lives... but now you must give them back.",
    "04": "Hell... answers to me.",
    "05": "For I... am... Doom.",
}
MODEL = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"


def prompt(model, refs):
    audio, transcript = [], []
    for ref in refs:
        folder = ROOT / "movie" / ref
        y, _ = librosa.load(folder / "film.wav", sr=24000)
        y, _ = librosa.effects.trim(y, top_db=35)
        audio.extend([y, np.zeros(12000, np.float32)])
        transcript.append((folder / "line.txt").read_text().strip())
    return model.create_voice_clone_prompt(
        ref_audio=(np.concatenate(audio[:-1]), 24000), ref_text=" ".join(transcript)
    )


def main():
    out = ROOT / "private" / "experiments" / f"film-{time.time_ns()}"
    out.mkdir(parents=True)
    print(out, flush=True)
    weights = snapshot_download(MODEL, local_files_only=True)
    plan = {
        "model": MODEL,
        "revision": Path(weights).name,
        "texts": TEXTS,
        "seeds": [101, 202, 303],
        "hypothesis": "A slower performance reference will increase weight and darkness without sacrificing articulation. Compare 07+04 vs 08+05, replacing a self-reference with 06. Check words, phrase pauses and character separately. Reject the change if it loses clarity or the listener dislikes the acting.",
        "timing": {
            "01": [[2, 2.1], [3, 0.22]],
            "03": [[3, 1.08], [5, 2.31], [7, 1.56]],
            "05": [[2, 0.36], [3, 0.94]],
        },
    }
    (out / "plan.json").write_text(json.dumps(plan, indent=2))
    model = Qwen3TTSModel.from_pretrained(
        weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
    )
    cache = {}
    for line, text in TEXTS.items():
        folder = out / line
        folder.mkdir()
        for style, refs in [("A", ("07", "04")), ("B", ("08", "05"))]:
            refs = tuple("06" if x == line else x for x in refs)
            if refs not in cache:
                cache[refs] = prompt(model, refs)
            for seed in plan["seeds"]:
                torch.manual_seed(seed)
                torch.cuda.reset_peak_memory_stats()
                start = time.monotonic()
                wavs, sr = model.generate_voice_clone(
                    text=text,
                    language="English",
                    voice_clone_prompt=cache[refs],
                    max_new_tokens=180,
                )
                name = f"{style}-{seed}"
                sf.write(folder / f"{name}.wav", wavs[0], sr, subtype="FLOAT")
                meta = {
                    "seed": seed,
                    "refs": refs,
                    "seconds": time.monotonic() - start,
                    "duration": len(wavs[0]) / sr,
                    "peak_mb": torch.cuda.max_memory_allocated() / 2**20,
                }
                (folder / f"{name}.json").write_text(json.dumps(meta))
                print(line, name, round(meta["duration"], 2), flush=True)


if __name__ == "__main__":
    main()
