# godemperor

I use this to make and compare takes of a film villain's lines. The first goal is a deep, deliberate voice that can deliver dry sarcasm on dialogue it has never seen.

**v5.1 is the current stable pipeline and the voice is still a work in progress.** It uses Qwen3-TTS 1.7B Base and three reference clips for new dialogue. My existing takes and reviews are still in the local Listening Room.

## Hear the voice

These are generated takes of original dialogue. All three use the 1.7B model and the default reference set.

- [Bring me the red controller, in order.](demos/red-controller.mp3)
- [Did you try turning it off and on again?](demos/turning-it-off.mp3)
- [I am not angry. I am merely disappointed in all of you.](demos/disappointed.mp3)

## Quickstart

Clone the repo and run the Listening Room with Python 3.10 or newer. The viewer uses the standard library and runs without a GPU.

```sh
git clone https://github.com/sushantpadha/godemperor.git
cd godemperor
python3 room.py
```

Open the [Listening Room](http://127.0.0.1:8765). Copy the demo MP3s into `examples/demo/` and reload to hear them there. For your own recordings, add a `line.txt` beside the takes to show the transcript. The viewer reads WAV, MP3, FLAC, M4A and Ogg.

The Listening Room lets you drag lines into priority order, compare takes with their labels hidden, loop a phrase, grade requirements and leave notes. Use the star to save a copy for yourself. On the [experiment matrix](http://127.0.0.1:8765/matrix), compare batches of the same line across settings.

## Generate a line

Install the [CUDA environment and model weights](docs/development.md) and add your local reference recordings first.

```sh
.venv/bin/python pipeline.py "Bring me the red controller."
.venv/bin/python pipeline.py run --movie 05 --takes 6
```

Both forms use the loaded version or default to v5.1. Use `|` for a 700 ms pause between phrases. New dialogue goes to `examples/` and film runs go to `private/runs/`. Use `--temp` for scratch output and `-f wav` for 24-bit WAV. The pipeline defaults to MP3 and sorts takes by the word aligner's error count.

Load a version to reuse its model for several renders. Loading prints the recipe, reference clips, model path, GPU and process ID.

```sh
.venv/bin/python pipeline.py load
.venv/bin/python pipeline.py run "Oh, good. Another meeting."
.venv/bin/python pipeline.py status
.venv/bin/python pipeline.py unload
```

## Research and experiments

Start with the [research guide](docs/research/README.md). The [December 28 report](docs/research/voice-cloning-report.html) walks through a render, with model diagrams, acoustic plots, reference comparisons and the limits of automatic screening. Open the HTML file in a browser from your checkout.

Experiments cover Qwen VoiceDesign for acting directions, 0.6B and 1.7B reference cloning, F5-TTS, x-vector-only cloning, sampling, pause timing, pitch, grit and breath. The guide links each approach to its scripts and results.

## Next

1. Tune the reference clips for deadpan delivery. Compare clip choice, order and trimming against the same lines, then try the recipe on unseen dialogue.
2. Develop a separate film mode with more control over timing, emphasis and shifts in emotion. Work toward the depth and weight of a film performance.

## Install and develop

The [development guide](docs/development.md) covers dependencies, models, local data and tests. The [docs index](docs/README.md) links the evaluation workflow, terms, and archived v4.1 notes.
