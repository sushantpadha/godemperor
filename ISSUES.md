# Issues

Start with the two surveys. They may replace the model or the steps that the later issues try to fix. Version 4 is current. [FEEDBACK.md](FEEDBACK.md) has the listener's words, and the measurements here only describe the sound.

| Issue | Concern | State |
| --- | --- | --- |
| [1](#1-survey-the-whole-pipeline) | Is this the right model and the right set of steps? | Open, do first |
| [2](#2-survey-the-inference-setup) | Is there a faster, lighter way to run the model? | Open, do with 1 |
| [3](#3-the-input-has-no-direction) | We send words and nothing about how to say them | Open, blocks 8 to 11 |
| [4](#4-the-model-falls-into-a-generic-voice) | "Every empire" turned into ordinary TTS | Caught by the judge, needs a verdict |
| [5](#5-quality-is-uneven) | Some lines work and others fail strangely | Open |
| [6](#6-a-word-can-drag) | "Deter" went on too long in film 01 | Better, not checked |
| [7](#7-commas-get-one-fixed-pause) | Film 02 needs a longer wait after "done" | Partly fixed |
| [8](#8-pauses-ignore-the-drama) | Weak pauses in film 03 | Open |
| [9](#9-no-contempt-in-the-melody) | The voice doesn't rise in contempt in film 03 | Open |
| [10](#10-stolen-lives-is-not-thrown-away) | "Stolen lives" isn't faster and softer in film 03 | Open |
| [11](#11-short-lines-are-too-light) | Film 05 doesn't weigh each word | Open |
| [12](#12-the-tone-is-not-dark-or-gritty-enough) | Film 04 and 05 aren't dark or gritty enough | Open |
| [13](#13-learn-from-the-listener) | Feedback becomes rules by hand | Open |
| [14](#14-the-pace-limit-rejects-the-film) | Film 08 fails, and the original would too | Open |
| [15](#15-deployment) | Sharing, soundboard and bots | On hold |

## 1. Survey the whole pipeline

We built outward from the first model that ran, and added a rule for each fault someone heard. Step back and compare whole approaches before adding more rules.

**Model.** More than half of all takes are unusable today. The candidates below come from memory, so check each model's page and license first.

- Qwen3-TTS 1.7B Base takes the same inputs, so it is the quickest test.
- IndexTTS2 takes the speaker and the emotion from separate clips.
- CosyVoice, Chatterbox, Fish Speech and Higgs Audio offer some control over delivery.
- Voice conversion, such as Seed-VC or RVC, changes the voice of a performance. A person or another model could supply the acting.
- Fine-tuning on the film clips. There is about a minute of them, so check how much each method needs.

**Prompting.** Try written directions, emotion tags, a reference chosen by mood, several references, spelling and punctuation tricks, and context lines before the target line.

**Steps.** Compare whole lines with separate phrases. Consider planning the delivery with a language model, editing pitch and length directly, and replacing the rules with one learned score.

**After rendering.** Consider matching the film's tone with a filter, adding grit, the mask effect, compression, room sound, and cleaning the reference clips first.

Test on film lines 01 to 05 and the lines in `examples/`, six takes each. Play them to the listener blind, at equal loudness. Done when we have a short comparison with sources, a listening page and one recommendation. Each new model should need only a small adapter.

## 2. Survey the inference setup

We run `qwen-tts` on PyTorch with SDPA attention and bfloat16, on a 6 GB RTX 4050. Six takes run as one batch, because eight ran out of memory. A hard line needs 18 takes or more, so speed limits how many we can choose from. Every command also loads the models again.

Measure first: load time, seconds per take, peak memory, and how the time splits between the model, the decoder and the judge. Then compare:

- FlashAttention, `torch.compile`, a static cache and lower precision
- other runtimes that support the chosen model, such as vLLM, SGLang, ONNX Runtime, TensorRT or a GGUF port
- stopping a take early once it has clearly failed
- keeping the models loaded between commands
- a rented GPU for models that don't fit in 6 GB

Finish issue 1's model shortlist first, because support differs by model. Done when we have measured numbers for each option on the same lines, and the output still sounds the same.

## 3. The input has no direction

Every line comes out deadpan with a pause before the end. The listener asked for dialogue plus a description of the delivery.

Accept something like "contempt, rising, then throw away 'stolen lives'". Turn it into a plan for each phrase: reference, pace, loudness, pause and melody. The judge then checks the take against that plan and not against fixed limits.

Changing only the reference isn't enough. It moved the tone in our test and barely moved the pace. [The test results](docs/learnings.md#the-model) have the numbers.

## 4. The model falls into a generic voice

In version 3 the whole of "Every empire" was smooth, near 107 Hz, with a clear pitch 69% of the time. The film clips stay at 30% or less. The high-voice check starts at 115 Hz, so it missed this.

The judge now rejects a take with a clear pitch over 45% of the time, or with treble more than 20 dB below the total. The model still does it: 18 of 42 test takes were smooth with the current reference. The new "Every empire" needed 18 takes and still has a clear pitch 41% of the time.

Done when the listener accepts "Every empire" and nine other long lines.

## 5. Quality is uneven

- The model switches voices between takes.
- A take can pass every rule and still sound wrong.
- Phrases are rendered separately, so the voice can change between them.

Next: compare neighboring phrases for pitch and tone, and score takes by distance from the film clips. Done when the listener accepts nine of ten new lines on the first try.

## 6. A word can drag

"Deter" lasted 0.92 s in version 2, 0.48 s now and 0.56 s in the film. Nothing limits the length of one word, so this can come back.

Next: reject a take if a word lasts much longer than its syllables call for. Done when `movie/01/v2.mp3` fails and the film clip passes.

## 7. Commas get one fixed pause

The film waits 1.21 s after "done" in line 02. Version 4 waits 0.31 s, because every comma gets at least 0.3 s and no more.

Next: wait longer at a comma between two clauses than at one in a list. Done when line 02 waits about a second and "Heroes, Avengers, Fantastic Four" keeps its short pauses.

## 8. Pauses ignore the drama

In line 03 the film pauses for 1.08, 2.31 and 1.56 s, after "you", "lived" and "lives". Ours pauses once, for 0.30 s. The text doesn't say where the first two belong, so they need a direction. Until then, `|` forces a break by hand. Depends on issue 3.

## 9. No contempt in the melody

The film voice rises through the first part of line 03. The judge rewards the opposite, because it rejects a high voice to keep Doom low. A planned rise and the model's high voice need separate checks.

The listener thinks this may be beyond the current model. Using clip 03 as the reference gave a smooth voice in 10 of 18 takes, so it isn't a safe shortcut. Depends on issues 1 and 3.

## 10. "Stolen lives" is not thrown away

In the film these words are 5 to 9 dB quieter than the loudest parts of the line. Ours are no quieter. A soft voice also has a different tone, so turning the volume down may not be enough. Depends on issue 3.

## 11. Short lines are too light

"For I am Doom" takes 4 seconds in the film, with pauses of 0.36 and 0.94 s. "Doom" lasts 0.60 s there and 0.24 s in ours. The film runs at 1.4 syllables per second and ours at 3.2, because every line has the same target.

Next: allow a slow, weighted delivery for short statements. Depends on issue 3.

## 12. The tone is not dark or gritty enough

Levels are relative to the total, so closer to zero means more of that sound.

| Line | Sound | Film | Version 4 |
| --- | --- | --- | --- |
| 04 | Dark, 60 to 150 Hz | -2.4 dB | -8.0 dB |
| 04 | Gritty, 2 to 8 kHz | -11.5 dB | -17.8 dB |
| 05 | Dark, 60 to 150 Hz | -2.8 dB | -5.3 dB |
| 05 | Gritty, 2 to 8 kHz | -11.3 dB | -17.0 dB |

Next: try a tone filter matched to the film. Music and noise in the film clips add energy too, so compare by ear at equal loudness. Done when the listener can't pick ours out by tone alone.

## 13. Learn from the listener

The listener is the final judge, and `examples/` holds the lines to learn from. Today each comment turns into one more rule, written by hand.

Next: ask for a verdict on two takes of the same line and store the answers. Then check whether the score agrees with them, and tune it where it doesn't. Keep every approved and rejected take as a test. Done when the score picks the listener's favorite on most pairs it hasn't seen.

## 14. The pace limit rejects the film

"You shall all kneel before doom" fails at 2.6 syllables per second, because the limit for a phrase that long is 3.1. The film runs at 2.3. Loosen the limit for slow lines or replace it as part of issue 3.

## 15. Deployment

On hold until the audio is good enough. Making clips by hand with `pipeline.py` covers it for now. The old soundboard, Wi-Fi room, Discord bot and phone page never reached the repository.
