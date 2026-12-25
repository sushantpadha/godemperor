<img src="assets/icon.svg" width="64" height="64" alt="">

# godemperor

Type a line and get a recording in the voice of the film's Doctor Doom. Everything runs on one laptop with a 6 GB NVIDIA GPU.

## What Doom sounds like

Listen to [Doctor Doom Isolated Dialogue](https://www.youtube.com/watch?v=2pLcgvrzRrQ) on YouTube. This is the sound we're after, and we'll add more references here.

## Make a line

```sh
.venv/bin/python pipeline.py "Bring me the red controller."
```

The recording lands in `examples/bring-me-the-red-controller/v4.1.mp3`. The JSON beside it lists the settings, measurements and faults. Run the command again for another take, saved as `v4.1-2.mp3`. Nothing gets overwritten.

| Option | What it does |
| --- | --- |
| `"First line." "Second line."` | Renders several lines and loads the models once |
| `"You may leave \| through the window."` | Splits the line there and pauses |
| `--movie 05` or `--movie all` | Renders film lines, to compare with the original |
| `--temp "Any line."` | Writes to `temp/`, which you can empty at any time |

The script prints `ok` or `FAIL` for each line and exits with code 1 if any line fails. `ok` means no known fault. It doesn't mean the clip sounds good, so listen to it.

## Set up

You need an NVIDIA driver, FFmpeg and uv.

```sh
uv venv --python 3.12
uv pip install --torch-backend auto -r requirements.txt
```

The models download on first use. The judge uses `facebook/wav2vec2-base-960h`. Set `JUDGE_MODEL` to use a local copy.

The repository has no audio. To make the voice, add your own clips as `movie/01/film.wav` to `movie/09/film.wav`. Each `line.txt` has the words that go with its clip. `voice.json` says which clips to use.

## Where things are

| Path | What it holds |
| --- | --- |
| `pipeline.py`, `judge.py`, `voice.json` | The pipeline, the checks and the settings |
| `movie/NN/` | A film clip, its words and our attempt from each version |
| `examples/` | New lines with no original to copy, for learning from feedback. `favorite.mp3` is a take the listener loved |
| `temp/` | Scratch space |
| [FEEDBACK.md](FEEDBACK.md) | What the listener said about each version |
| [PLAN.md](PLAN.md) | The steps to version 5 |
| [ISSUES.md](ISSUES.md) | Each problem in detail |
| [docs/research.md](docs/research.md) | Models, voice features and ways to evaluate them, with sources |
| [docs/learnings.md](docs/learnings.md) | How it works and what we found out |
| [docs/glossary.md](docs/glossary.md) | Terms |

Git ignores all audio and everything in `examples/` and `temp/`.

## Change the pipeline

Raise `VERSION` in `pipeline.py` when a change affects the sound, so the new recordings sit beside the old ones. Then run the tests, which take about 20 seconds. Tests that need local recordings are skipped without them.

```sh
.venv/bin/python -m unittest
```
