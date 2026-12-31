# Install and develop

Run `python3 room.py` for the Listening Room. For synthesis, use Linux with an NVIDIA GPU, working CUDA and Python 3.12. The existing setup uses an RTX 4050 with 6 GB of VRAM.

## Model setup

Create a virtual environment and install a CUDA build of PyTorch using the [PyTorch installer](https://pytorch.org/get-started/locally/). Then install the audio and model libraries.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install qwen-tts==0.1.1 transformers==4.57.3 'soundfile>=0.14' librosa scipy
.venv/bin/hf download Qwen/Qwen3-TTS-12Hz-1.7B-Base
.venv/bin/hf download facebook/wav2vec2-base-960h --local-dir .models/wav2vec2-base-960h
export JUDGE_MODEL="$PWD/.models/wav2vec2-base-960h"
```

The pipeline picks up Qwen weights from `/mnt/data/models/Qwen3-TTS-12Hz-1.7B-Base` or the Hugging Face cache. The aligner reads `JUDGE_MODEL` or defaults to `/mnt/data/models/wav2vec2-base-960h`. On the original machine, `.venv` and `temp/` link to their shared directories one level up.

Supply voice references you can use as `movie/NN/film.wav`, with the actual spoken words in the sibling `line.txt`. New dialogue uses 04, 05 and 09. Film lines 04, 05 and 09 have their own sets. See `REFS` and `FILM_REFS` in [pipeline.py](../pipeline.py). Make transcripts match any replacements.

Load one version at a time. Use `pipeline.py unload` before switching versions or to apply changes to code and references for a new loaded session. Load failures print the path to the session log.

## Local data

The Listening Room indexes `movie/`, `examples/`, `temp/`, `tests/recordings/` and `private/runs/<experiment>/<line>/`. Refresh after adding a take. Recording IDs include file paths and audio bytes, so keep both intact when preserving reviews. Back up the audio with `private/`, which holds the SQLite review history and favorites. Export the catalog and grades as JSON from the room. The [history index](http://127.0.0.1:8765/history) lists saved revisions.

## Check changes

```sh
python3 -m unittest test_room
python3 pipeline.py --help
python3 pipeline.py status
```

For synthesis changes, render one take with `--temp --takes 1` and inspect its audio and review JSON. Exercise both one-shot and loaded rendering if the entry point changed.

## Frozen baseline

The v4.1 source lives on `legacy/v4.1`. On the original machine, its local snapshot and recordings are at `../v4.1`. On a new machine, clone the legacy branch beside this checkout as `v4.1` and supply its local references. See that branch's README for the dependencies. The current pipeline can select it with `load v4.1` or `run v4.1`.
