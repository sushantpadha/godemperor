"""Controlled Qwen3-TTS voice-design probe for actor controllability."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import torch
from qwen_tts import Qwen3TTSModel

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path("/mnt/data/models/Qwen3-TTS-12Hz-1.7B-VoiceDesign")
OUT = ROOT / "private" / "runs" / f"actor-{time.time_ns()}"
SEEDS = (101, 202, 303)
STYLES = {
    "deadpan": "A deep masked gritty male actor, restrained and deadpan, emotionally flat, controlled, with dry menace; speak clearly and naturally.",
    "threatening": "A deep masked gritty male actor, openly threatening and intimidating, deliberate, cold, with rising menace; speak clearly and naturally.",
}


def revision(path: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(path.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(path)).encode())
            with p.open("rb") as f:
                for chunk in iter(lambda: f.read(1048576), b""):
                    h.update(chunk)
    return h.hexdigest()


def main() -> int:
    OUT.mkdir(parents=True)
    hypothesis = (
        "Hypothesis (recorded before rendering): with the same deep masked gritty male actor "
        "description and seed, threatening instruction will produce reliably greater perceived "
        "menace than deadpan instruction, while actor identity/timbre remains broadly stable. "
        "This is an actor-controllability probe only, not a cloning claim."
    )
    (OUT / "hypothesis.md").write_text(hypothesis + "\n", encoding="utf-8")
    manifest = {
        "hypothesis": hypothesis,
        "model": str(MODEL),
        "model_sha256": revision(MODEL),
        "python": sys.executable,
        "platform": platform.platform(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "settings": {
            "device": "cuda:0",
            "dtype": "bfloat16",
            "attn_implementation": "sdpa",
            "one_at_a_time": True,
        },
        "trials": [],
    }
    json.dump(manifest, (OUT / "manifest.json").open("w"), indent=2)
    model = Qwen3TTSModel.from_pretrained(
        str(MODEL),
        device_map="cuda:0",
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
    )
    for movie in ("01", "03"):
        text = (ROOT / "movie" / movie / "line.txt").read_text(encoding="utf-8").strip()
        for style, instruct in STYLES.items():
            for seed in SEEDS:
                trial = {
                    "movie": movie,
                    "style": style,
                    "seed": seed,
                    "text": text,
                    "instruct": instruct,
                    "started": time.time(),
                }
                wav = OUT / movie / f"{style}-{seed}.wav"
                meta = wav.with_suffix(".json")
                wav.parent.mkdir(parents=True, exist_ok=True)
                try:
                    torch.manual_seed(seed)
                    if torch.cuda.is_available():
                        torch.cuda.manual_seed_all(seed)
                        torch.cuda.reset_peak_memory_stats()
                    audio, sr = model.generate_voice_design(
                        text, instruct=instruct, language="English"
                    )
                    arr = np.asarray(audio[0])
                    import soundfile as sf

                    sf.write(wav, arr, sr)
                    trial.update(
                        {
                            "status": "ok",
                            "sample_rate": sr,
                            "samples": int(arr.size),
                            "duration_sec": float(arr.size / sr),
                        }
                    )
                    if torch.cuda.is_available():
                        trial["peak_memory_mb"] = round(
                            torch.cuda.max_memory_allocated() / 2**20, 2
                        )
                except (RuntimeError, ValueError, OSError, TypeError) as exc:
                    trial.update({"status": "failed", "error": repr(exc)})
                trial["finished"] = time.time()
                meta.write_text(json.dumps(trial, indent=2) + "\n", encoding="utf-8")
                manifest["trials"].append(trial)
                (OUT / "manifest.json").write_text(
                    json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
                )
    return int(any(t["status"] != "ok" for t in manifest["trials"]))


if __name__ == "__main__":
    raise SystemExit(main())
