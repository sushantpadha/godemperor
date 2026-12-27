"""Generate source performances for the articulation experiment."""

import json
import time
from pathlib import Path

import soundfile as sf
import torch
from film import MODEL, ROOT, Qwen3TTSModel, prompt, snapshot_download

LINES = {
    "01": (
        "Something's coming. Something... we may not be able to deter.",
        ["07", "04"],
    ),
    "03": (
        "All of you... have lived... stolen lives. But now, you must give them back.",
        ["07", "05"],
    ),
    "04": ("Hell answers to me.", ["08", "05"]),
    "05": ("For I am... Doom.", ["08", "04"]),
}


def main():
    run = ROOT / "private" / "experiments" / f"reading-{time.time_ns()}"
    run.mkdir(parents=True)
    print(run, flush=True)
    weights = snapshot_download(MODEL, local_files_only=True)
    plan = {
        "model": MODEL,
        "revision": Path(weights).name,
        "lines": LINES,
        "batch_seed": 101,
        "batch_size": 3,
        "hypothesis": "Selective time expansion on stressed sounds and a restrained pitch fall should add authority. Compare trimmed source, measured delivery, then local accents on the same performance. Check words, gaps, held vowels, and listener preference. Reject smeared attacks, lost consonants or a louder generic voice.",
        "control": "Film 1 A-303 opening on 01. No target line in its own speaker prompt.",
    }
    (run / "plan.json").write_text(json.dumps(plan, indent=2))
    model = Qwen3TTSModel.from_pretrained(
        weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
    )
    for line, (text, refs) in LINES.items():
        dest = run / line
        dest.mkdir()
        ref = prompt(model, refs)
        torch.manual_seed(101)
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        wavs, sr = model.generate_voice_clone(
            text=[text] * 3,
            language=["English"] * 3,
            voice_clone_prompt=ref * 3,
            max_new_tokens=180,
        )
        for i, y in enumerate(wavs):
            sf.write(dest / f"take-{i + 1}.wav", y, sr, subtype="FLOAT")
        meta = {
            "seconds": time.monotonic() - start,
            "peak_mib": torch.cuda.max_memory_allocated() / 2**20,
        }
        print(line, meta, flush=True)
        (dest / "batch.json").write_text(json.dumps(meta))


if __name__ == "__main__":
    main()
