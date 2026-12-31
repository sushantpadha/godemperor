import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V41 = ROOT.parent / "v4.1"
RUNS = ROOT / "private" / "runs"
LINES = json.loads((Path(__file__).parent / "lines.json").read_text())
RATE = 24000
MODELS = {"0.6b": "/mnt/data/models/Qwen3-TTS-12Hz-0.6B-Base",
          "1.7b": "/mnt/data/models/Qwen3-TTS-12Hz-1.7B-Base"}
sys.dont_write_bytecode = True  # keep v4.1 untouched
sys.path.append(str(V41))


def all_lines():
    return {**LINES["dev"], **LINES["holdout"]}


def line_dir(run, slug, text=None):
    folder = RUNS / run / slug
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "line.txt").exists():
        (folder / "line.txt").write_text((text or all_lines()[slug][1]) + "\n")
    return folder


def free_name(folder, stem, suffix=".wav"):
    """Never overwrite a recording."""
    path, n = folder / f"{stem}{suffix}", 1
    while path.exists():
        n += 1
        path = folder / f"{stem}-r{n}{suffix}"
    return path
