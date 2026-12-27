# Issues

[PLAN.md](PLAN.md) has the order of work. It starts with issues 2 and 16, then 1 and 3 together. Issues 4 to 14 are faults of versions 2 to 4. Use them as test cases, and don't patch them one by one. [FEEDBACK.md](FEEDBACK.md) has the listener's words.

| Issue | Concern | State |
| --- | --- | --- |
| [1](#1-survey-the-whole-pipeline) | Is this the right model and the right set of steps? | First pass done, step 3 of the plan |
| [2](#2-survey-the-inference-setup) | Rendering is too slow to experiment with | Open, step 1 |
| [3](#3-the-input-has-no-direction) | We send words and nothing about how to say them | Open, step 3, blocks 8 to 11 |
| [4](#4-the-model-falls-into-a-generic-voice) | "Every empire" turned into ordinary TTS | Caught by the judge, not cured |
| [5](#5-quality-is-uneven) | Some lines work and others fail strangely | Open |
| [6](#6-a-word-can-drag) | "Deter" went on too long in film 01 | Better, not checked |
| [7](#7-commas-get-no-planned-pause) | Film 02 needs a longer wait after "done" | Open |
| [8](#8-pauses-ignore-the-drama) | Weak pauses in film 03 | Open |
| [9](#9-no-contempt-in-the-melody) | The voice doesn't rise in contempt in film 03 | Open |
| [10](#10-stolen-lives-is-not-thrown-away) | "Stolen lives" isn't faster and softer in film 03 | Open |
| [11](#11-short-lines-are-too-light) | Film 05 doesn't weigh each word | Open |
| [12](#12-the-tone-is-not-dark-or-gritty-enough) | Film 04 and 05 aren't dark or gritty enough | Open |
| [13](#13-learn-from-the-listener) | Feedback becomes rules by hand | Open |
| [14](#14-the-pace-limit-rejects-the-film) | Film 08 fails, and the original would too | Fixed in 4.1 |
| [15](#15-deployment) | Sharing, soundboard and bots | On hold |
| [16](#16-we-dont-know-what-makes-the-film-sound-right) | We measure faults and not the qualities of the film voice | Open, step 2 |
| [17](#17-the-code-isnt-ready-to-publish) | Rules, limits and one model are tangled together | Open, step 4 |
| [18](#18-the-pitch-climbs-within-the-limit) | The tone goes high in film 01 and every check passes | Open, step 2 |

## 1. Survey the whole pipeline

We built outward from the first model that ran and added a rule for each fault someone heard. More than half of all takes are still unusable.

[The research notes](docs/research.md) cover a first pass over models, prompting and evaluation. Three things are left:

- Try the routes in [step 3 of the plan](PLAN.md#step-3-compare-ways-to-give-directions) on our lines and our GPU.
- Look at voice converters for route D, such as Seed-VC and RVC, and at what fine-tuning needs. The 12 clips add up to 61 seconds.
- Look at finishing steps: tone matching, grit, the mask effect, compression, room sound and cleaner reference clips.

Done when one route wins the blind test in step 3, or we know why none did.

## 2. Survey the inference setup

We run `qwen-tts` on PyTorch with a 6 GB RTX 4050. Six takes run as one batch, because eight ran out of memory. A hard line needs 18 takes or more, and every command loads the models again.

Measure version 4 first: load time, seconds of audio per second of computing, peak memory, time per usable take, and how the time splits between the model, the decoder and the judge. Then try, in this order:

1. Keeping the models loaded between commands. Loading takes about 11 seconds.
2. Fewer retries. A line that keeps failing can use 72 takes for each phrase.
3. `faster-qwen3-tts`, if it can still render several takes at once. A batch of six took about 8 seconds for a four-second line.
4. vLLM-Omni, lower precision or a rented GPU, if the first three aren't enough.

Done when we have numbers for each option on the same lines, and the output still sounds the same.

## 3. The input has no direction

Every line comes out deadpan with a pause before the end. That suits a few lines and fails the rest.

A direction has to reach the basics first: speed up, slow down, stress a word, go soft, pause, let the pitch rise or fall, and go low with the voice kept in the mouth. Moods such as contempt are combinations of these.

1. Write a direction for each development line, from the film's feature card and the listener's description.
2. Test each basic alone on one neutral line. Ask for "faster" and "slower", and check that the listener and the measurements both notice.
3. Test full directions, starting with film line 01 and then 03. The listener's notes on [film 01](FEEDBACK.md#film-01-against-the-real-clip) are the first complete direction we have.
4. Compare with the same line rendered without a direction, using the same seeds.

The 0.6B model ignores written directions, even when we pass them past the library. Changing only the reference clip isn't enough either. It moved the tone in our test and barely moved the pace. [The test results](docs/learnings.md#the-model) have the numbers.

Done when the listener can tell which direction a clip was given, and prefers it to the undirected one.

## 4. The model falls into a generic voice

In version 3 the whole of "Every empire" was smooth, near 107 Hz, with a clear pitch 69% of the time. The film clips stay at 30% or less. The high-voice check starts at 115 Hz, so it missed this.

The judge now rejects a take with a clear pitch over 45% of the time, or with treble more than 20 dB below the total. The model still does it: 18 of 42 test takes were smooth with the current reference. The new "Every empire" needed 18 takes and still has a clear pitch 41% of the time.

Done when the listener accepts "Every empire" and nine other long lines.

## 5. Quality is uneven

- The model switches voices between takes.
- A take can pass every rule and still sound wrong.
- Phrases are rendered separately, so the voice can change between them. Fixed in version 4.1, which keeps lines whole. The listener preferred that in 5 of 6 blind pairs.

Next: compare neighboring phrases for pitch and tone, and score takes by distance from the film clips. Done when the listener accepts nine of ten new lines on the first try.

## 6. A word can drag

"Deter" lasted 0.92 s in version 2, 0.48 s now and 0.56 s in the film. Nothing limits the length of one word, so this can come back.

Next: reject a take if a word lasts much longer than its syllables call for. Done when `movie/01/v2.mp3` fails and the film clip passes. The listener also wants the R in "deter" stressed, so a longer R is fine when a direction asks for it.

## 7. Commas get no planned pause

The film waits 1.21 s after "done" in line 02. Version 4.1 leaves commas to the model and only makes sure that sentences are 700 ms apart.

Next: let a direction ask for a longer wait at a comma between two clauses. "Heroes, Avengers, Fantastic Four" should keep its short pauses. Depends on issue 3.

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

"You shall all kneel before doom" and "Doom is smiling" failed in version 4 for being slow, and the film's own reading would have failed too. Version 4.1 accepts anything from half to 1.25 times the target pace. Issue 3 should replace the shared target.

## 15. Deployment

On hold until the audio is good enough. Making clips by hand with `pipeline.py` covers it for now. The old soundboard, Wi-Fi room, Discord bot and phone page never reached the repository.

## 16. We don't know what makes the film sound right

The judge only knows faults. It can say a take has the wrong pitch, and nothing about whether it sounds like a performance.

Build a feature card for each clip, for the whole line and for each word. [The research notes](docs/research.md#knobs-and-dials) list what to measure. Add the listener's description, because some qualities have no reliable number yet.

- For film lines, line up our words with the film's and compare the curves.
- For new lines, compare with the spread across the film clips.
- Plot waveform, pitch and loudness together, so a person can see where two readings differ.

Then test each feature against faults people already heard: "deter" too long in 01, no pause in 02, "stolen lives" not softer in 03, weak growl and tone in 04 and 05, and the smooth voice in "Every empire". Twelve clips is a small sample, so more clean film dialogue would help.

Done when we have a short list of features that agree with the listener, and a list of the ones we dropped.

## 17. The code isn't ready to publish

`pipeline.py` mixes planning, the model, editing, scoring and the command line. Every line gets the same limits from `voice.json`.

Wait until step 3 picks a route. Then split it into a direction, a plan, a voice model behind one interface, an edit step and an evaluation that also runs alone. Add pinned dependencies, a saved record for each experiment, a license for our code, and notes on the model licenses and on cloning a real person's voice.

Done when a new model needs one small adapter and a clean checkout can repeat the published numbers.

## 18. The pitch climbs within the limit

In film 01, version 4.1 climbs from 91 to 101 Hz over "we may not be able to deter", and the listener heard the tone go high. The film ends near 80 Hz. Our checks look for pitch above 115 Hz and a last word above 115 Hz, so this passed.

Next: measure the slope over each phrase and compare the last word with the start of its phrase. Growls have no clear pitch, so skip phrases with too few pitched frames. Done when this take fails, the favorites pass, and a direction can still ask for a rise (issue 9).
