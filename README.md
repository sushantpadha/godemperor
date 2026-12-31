# godemperor

I use this to make and compare takes of a film villain's lines. [Read the evaluation workflow](docs/evaluation.md) for how I judge a take.

Run `python3 room.py` and open [Listening Room](http://127.0.0.1:8765) on this computer. The desktop viewer uses Python's standard library. To try it, put a WAV you can use at `examples/demo/take-01.wav` and reload the page. Add `examples/demo/line.txt` if you want a transcript. The viewer also reads MP3, FLAC, M4A and Ogg files.

Drag lines into priority order. Select a recording to play it. Compare hides the two labels while you vote. With my local film recordings, I compare deadpan and threatening takes with the same number on lines 01 and 03. Use the star to save a copy for yourself.

Edit draft requirements before approving them. Clear a rule to retire it or enter multiple lines to split it. Drag over the waveform to loop a phrase or attach a note. Space toggles playback. Use the arrow keys to seek.

## Make a line

Rendering needs the CUDA environment, cached models and reference WAVs described below.

```sh
.venv/bin/python pipeline.py "Bring me the red controller."
.venv/bin/python pipeline.py --movie 05 --takes 6
.venv/bin/python pipeline.py --temp "Just trying this."
```

This is the current v5 recipe, and no take from it is approved yet. New lines go to `examples/`, film lines to `private/runs/`. `--temp` writes to `temp/`, which v4.1 shares. Film lines 01, 03, 04 and 05 use their hand-tuned timing in the paced copy.

## Keep the model loaded

Loading takes about 8 seconds. To pay that once, load a version, render through it and unload it:

```sh
python3 worker.py load v5           # or v4.1
python3 worker.py run v5 --temp "Just trying this."
python3 worker.py unload all
```

`run` passes its arguments to that version's `pipeline.py`. Each loaded version holds its own copy of the model on the GPU, so load one at a time on 6 GB.

## Setup on this machine

v4.1 sits beside this folder in `../v4.1`. Both use `../.venv`, which borrows torch from the `aiml` venv. Models are in `/mnt/data/models/`.

`experiments/bench.py` measured these speeds on an RTX 4050 6 GB, in seconds of audio per second:

| Model | SDPA, one take | faster-qwen3-tts, one take | SDPA, six takes |
| --- | --- | --- | --- |
| 0.6B Base | 0.94 | 2.04 | 3.86 |
| 1.7B VoiceDesign | 0.83 | 1.64 | not measured |

Render takes in batches where you can, and use `faster-qwen3-tts` for single takes. Loading takes 7 to 15 seconds.

## Local data

The viewer indexes audio under `movie/`, `examples/`, `temp/`, `tests/recordings/` and `private/runs/<experiment>/<film number>/`. Refresh after adding recordings. A sibling `line.txt` supplies the transcript. Keep file paths stable because recording IDs include the path and audio bytes.

Back up `private/` along with the original audio. The SQLite database holds review revisions. Export saves the current catalog and grades as JSON. The [history index](http://127.0.0.1:8765/history) lists revision numbers. Open `/history/NUMBER` for older grades against the current catalog.

## Experiments

The research scripts use the local ML environment. Run `.venv/bin/python experiments/calibrate.py .` for the pitch check. Run `.venv/bin/python experiments/actor.py` for a new set of 12 VoiceDesign readings on the GPU. This tests acting directions before voice conversion. See the [evaluation workflow](docs/evaluation.md) for acceptance criteria and [legacy feedback](docs/legacy/FEEDBACK.md) for earlier listening notes.
