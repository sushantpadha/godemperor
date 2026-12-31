# Voice research

The [illustrated report](voice-cloning-report.html) covers the December 28 experiments. Open it in a browser from your checkout to hear the takes and see the plots. The report traces how one line becomes audio, compares reference sets and describes how the automatic screen can misread a take.

## What we found

- The listener preferred the 1.7B clone with clips 04, 05 and 09. Switching clips changed the accent by ear. The automatic pass count moved from 29 to 31 out of 68.
- F5-TTS passed the screen on 52 of 68 takes at speed 0.85. The listener rejected its joins and accent.
- Qwen VoiceDesign could generate contrasting directions. The readings sounded generic and hurried to the listener, with too little room for pauses.
- In six blind comparisons, the listener chose whole lines over cut and spliced takes five times. Use whole lines as the starting point for reference tuning.

These figures describe a small development set and one listener. The screen measures faults, and the listener decides whether the delivery works. v5.1 now uses the 1.7B recipe as the default. The [evaluation workflow](../evaluation.md) describes how to compare the next set.

## Experiment index

| Experiment | Where to start | What it tests |
| --- | --- | --- |
| VoiceDesign | [actor.py](../../experiments/actor.py), [reading.py](../../experiments/reading.py) | Use text directions to shape a performance before cloning. |
| Qwen Base | [gen.py](../../experiments/ge/gen.py), [refs.py](../../experiments/ge/refs.py), [film.py](../../experiments/film.py) | Compare 0.6B and 1.7B, reference clips, x-vector-only conditioning and sampling. |
| F5-TTS and alternatives | [alt.py](../../experiments/ge/alt.py) | Compare another cloning method and playback speeds. |
| Timing and delivery | [timing.py](../../experiments/timing.py), [delivery.py](../../experiments/delivery.py), [inflection.py](../../experiments/inflection.py) | Compare edits to pauses, emphasis and texture on the same take. |
| Reference cleanup and effects | [separate.py](../../experiments/ge/separate.py), [dereverb.py](../../experiments/ge/dereverb.py), [addons.py](../../experiments/ge/addons.py), [fx.py](../../experiments/ge/fx.py) | Test quieter references, EQ, grit, growl and breath. |
| Fault screening | [score.py](../../experiments/ge/score.py), [screen.py](../../experiments/ge/screen.py), [alignment.py](../../experiments/alignment.py) | Measure intelligibility, similarity, pitch and pauses. |
| Baseline and speed | [v41_baseline.py](../../experiments/ge/v41_baseline.py), [bench.py](../../experiments/bench.py) | Compare v4.1 retries and the cost of different batch sizes and inference methods. |

The [development and holdout lines](../../experiments/ge/lines.json) are fixed across runs. The numbered JSON files and scripts in [experiments/ge](../../experiments/ge/) record the conditions used for experiment batches. They expect local model weights, references and, for some runs, earlier generated takes.
