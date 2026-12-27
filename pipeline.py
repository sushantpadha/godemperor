"""Render a line in Doom's voice with the current v5 recipe. No take is approved yet.

    .venv/bin/python pipeline.py "Bring me the red controller."
    .venv/bin/python pipeline.py --movie 05 --takes 6
    .venv/bin/python pipeline.py --movie all
    .venv/bin/python pipeline.py --temp "Just trying this."

New lines go to examples/<line>/, film lines to private/runs/<run>/<number>/,
and --temp sends either to temp/, which v4.1 shares. The Listening Room indexes all three. Takes are numbered best first by the word check,
which says nothing about character.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "experiments"))

import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from alignment import Aligner, spoken  # noqa: E402
from delivery import SCORES, shape, trim  # noqa: E402
from film import MODEL, Qwen3TTSModel, prompt, snapshot_download  # noqa: E402
from timing import extend  # noqa: E402

RATE = 24000
REFS = ("07", "04")


def breaks(text):
    """Return (word index, seconds) for the pause after each sentence or ellipsis."""
    found, count = [], 0
    for token in re.split(r"[\s\-\u2013\u2014]+", text.strip()):
        if not spoken(token):
            continue
        count += 1
        if re.search(r"(\.\.\.|\u2026)$", token):
            found.append((count, 1.0))
        elif re.search(r"[.!?]$", token):
            found.append((count, 0.7))
    return [(i, gap) for i, gap in found if i < count]


def line_folder(base, text):
    """Name the folder as v4.1 does, so both versions of a line sit side by side."""
    words = re.findall(r"[a-z0-9]+", text.lower().replace("'", ""))
    name, n = "-".join(words[:6]) or "line", 1
    while True:
        path = base / (name if n == 1 else f"{name}-{n}")
        saved = path / "line.txt"
        if not saved.exists() or spoken(saved.read_text()) == spoken(text):
            return path
        n += 1


def save(path, audio, heard):
    audio = audio * (0.92 / max(abs(audio).max(), 1e-9))
    sf.write(path, audio, RATE, subtype="PCM_24")
    path.with_suffix(".review.json").write_text(json.dumps(heard, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("lines", nargs="*")
    parser.add_argument("--movie", help="film line number, or all")
    parser.add_argument("--temp", action="store_true", help="write to temp/")
    parser.add_argument("--takes", type=int, default=3)
    parser.add_argument("--seed", type=int, default=101)
    args = parser.parse_args()
    if bool(args.lines) == bool(args.movie):
        parser.error("give either lines or --movie")

    run = ROOT / "private" / "runs" / f"v5-{time.time_ns()}"
    jobs = []
    if args.movie:
        numbers = (
            sorted(p.parent.name for p in (ROOT / "movie").glob("??/line.txt"))
            if args.movie == "all"
            else [args.movie.zfill(2)]
        )
        for n in numbers:
            text = (ROOT / "movie" / n / "line.txt").read_text().strip()
            jobs.append((n, text, ROOT / "temp" / n if args.temp else run / n))
    else:
        for text in args.lines:
            base = ROOT / ("temp" if args.temp else "examples")
            jobs.append((None, text, line_folder(base, text)))
    for _, text, _folder in jobs:
        if not spoken(text):  # spoken() also rejects digits, before the slow load
            parser.error(f"no words in {text!r}")

    weights = snapshot_download(MODEL, local_files_only=True)
    model = Qwen3TTSModel.from_pretrained(
        weights, device_map="cuda:0", dtype=torch.bfloat16, attn_implementation="sdpa"
    )
    judge = Aligner()
    prompts = {}
    for number, text, folder in jobs:
        # A film line never serves as its own reference.
        refs = tuple("06" if r == number else r for r in REFS)
        if refs not in prompts:
            prompts[refs] = prompt(model, refs)
        torch.manual_seed(args.seed)
        wavs, rate = model.generate_voice_clone(
            text=[text] * args.takes,
            language=["English"] * args.takes,
            voice_clone_prompt=prompts[refs] * args.takes,
            max_new_tokens=max(180, len(text) * 5),
        )
        assert rate == RATE
        takes = []
        for wav in wavs:
            audio = trim(wav)
            takes.append((judge.listen(audio, text), audio))
        takes.sort(key=lambda t: t[0]["error"])

        folder.mkdir(parents=True, exist_ok=True)
        if not (folder / "line.txt").exists():
            (folder / "line.txt").write_text(text + "\n")
        start = len(list(folder.glob("v5-*[0-9].wav"))) + 1
        for i, (heard, audio) in enumerate(takes, start):
            heard.update(model=MODEL, refs=refs, seed=args.seed)
            save(folder / f"v5-{i}.wav", audio, heard)
            # Timing edits keep the raw take beside them.
            paced = None
            if number in SCORES and heard["error"] <= 0.12:
                paced, _ = shape(audio, number, heard["words"], accent=False)
            else:
                longer, edits = extend(
                    audio.copy(), RATE, heard["words"], breaks(text)
                )
                paced = longer if edits else None
            if paced is not None:
                save(folder / f"v5-{i} paced.wav", paced, judge.listen(paced, text))
            print(f"{folder.relative_to(ROOT)}/v5-{i}  error {heard['error']}  {heard['heard']}")


if __name__ == "__main__":
    main()
