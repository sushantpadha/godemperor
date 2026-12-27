"""Seconds of audio per second of wall time, for each model and backend.

    .venv/bin/python experiments/bench.py base  sdpa
    .venv/bin/python experiments/bench.py base  fast
    .venv/bin/python experiments/bench.py design fast
"""

import json
import sys
import time
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "base": "/mnt/data/models/Qwen3-TTS-12Hz-0.6B-Base",
    "design": "/mnt/data/models/Qwen3-TTS-12Hz-1.7B-VoiceDesign",
}
INSTRUCT = "A deep masked gritty male actor, restrained and deadpan, with dry menace."
LINES = [(ROOT / "movie" / n / "line.txt").read_text().strip() for n in ("01", "03", "05")]
REF = ROOT / "movie" / "07"


def main(kind: str, backend: str) -> None:
    start = time.perf_counter()
    if backend == "fast":
        from faster_qwen3_tts import FasterQwen3TTS

        model = FasterQwen3TTS.from_pretrained(
            MODELS[kind], device="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
        )
    else:
        from qwen_tts import Qwen3TTSModel

        model = Qwen3TTSModel.from_pretrained(
            MODELS[kind], device_map="cuda:0", dtype=torch.bfloat16, attn_implementation=backend
        )
    loaded = time.perf_counter() - start

    def run(text, count):
        args = {"language": "English"}
        if kind == "design":
            args["instruct"] = INSTRUCT
            method = "generate_voice_design"
        else:
            args["ref_audio"] = str(REF / "film.wav")
            args["ref_text"] = (REF / "line.txt").read_text().strip()
            method = "generate_voice_clone"
        if count > 1:
            text = [text] * count
            args = {k: [v] * count for k, v in args.items()}
        audio, rate = getattr(model, method)(text=text, **args)
        return sum(len(a) for a in audio) / rate

    torch.manual_seed(0)
    start = time.perf_counter()
    run(LINES[0], 1)
    result = {"model": kind, "backend": backend, "load_s": round(loaded, 1),
              "warmup_s": round(time.perf_counter() - start, 1)}
    # The fast path renders one take per call; the stock path can batch.
    for count in (1,) if backend == "fast" else (1, 6) if kind == "base" else (1,):
        audio = wall = 0.0
        for seed, line in enumerate(LINES * 2):
            torch.manual_seed(seed)
            torch.cuda.synchronize()
            start = time.perf_counter()
            audio += run(line, count)
            torch.cuda.synchronize()
            wall += time.perf_counter() - start
        result[f"x_realtime_batch{count}"] = round(audio / wall, 2)
    result["peak_gb"] = round(torch.cuda.max_memory_allocated() / 2**30, 2)
    print("RESULT", json.dumps(result), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
