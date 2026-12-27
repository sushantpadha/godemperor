# Plan

Goal: you write a line and say how to deliver it, and the recording follows that direction in Doom's voice. Every claim that it got better has a measurement and a blind listening test behind it.

Version 4.1 is the baseline. It takes words only, slips out of character in more than half its takes, and hides that with rules. We stop adding rules to it. Version 4.1 came from a blind test: whole lines beat the cut and spliced version 4 in 5 of 6 pairs, so prefer methods that leave a take alone.

[docs/research.md](docs/research.md) has the sources behind this plan. [ISSUES.md](ISSUES.md) has the details of each problem.

## How we work

- **One question per experiment.** Write down the question, the lines, the seeds and what would count as success before rendering.
- **Fixed lines.** Film lines 01, 02, 03, 05, 06 and 08 are for development. Lines 09 to 12 are held out until step 5. Lines 04 and 07 are the current voice reference, so they never count as results.
- **Same number of takes for every system.** Report the share of usable takes as well as the best take, because picking from 18 hides a weak model.
- **The listener decides.** Listening is blind, at equal loudness and in random order. A measurement counts only after it agrees with the listener.
- **Everything can be repeated.** Each result saves its model version, settings, seed, runtime and code version.

## Step 1. Make experiments fast

Waiting limits everything after it, so measure where the time goes and fix that first (issue 2). A first look says the model isn't the main problem: six takes of a four-second line took about 8 seconds, and loading took 11.

1. Record load time, seconds of audio per second of computing, peak memory and time per usable take for version 4.1.
2. Keep the models loaded between commands, and stop retrying lines that keep failing. One hard line can use 72 takes today.
3. Try `faster-qwen3-tts`. Its published gain is for one take at a time, and we already render six together, so expect less.

**Done when** we have before and after numbers on this laptop and the output still sounds the same. If nothing is at least twice as fast, move on and use fewer lines.

## Step 2. Describe how the film sounds

Build a feature card for every film clip and every one of ours (issue 16). It covers timing, pitch, loudness, emphasis, voice quality and tone, for the whole line and for each word.

- **Same words:** line up our version with the film word by word, then compare the curves for pitch, loudness and speed.
- **New lines:** no original exists, so compare with the range of the film clips.
- **Raw waveforms:** show them to people, but don't score them. Two good readings of one line never match sample by sample.

Start with film 01, where the listener has already compared both clips. Write the listener's description beside the numbers, such as "contempt, rising, then throws away 'stolen lives'". The film card and that description become the first directions in step 3.

**Test the card before trusting it.** It has to find the faults in [FEEDBACK.md](FEEDBACK.md) that a person already heard, prefer each `favorite.mp3` to the take it beat, and it has to place film clips closer to each other than to ours. Drop any feature that fails. Music, noise and the mask effect are in the film clips too, so check which features they distort.

Measure how the pitch moves across a phrase, and not only how high it is. Film 01 passed every check while its pitch climbed (issue 18).

**Done when** each film line has a card and a direction the listener agrees with, and we know which features to believe.

## Step 3. Compare ways to give directions

This is the main experiment (issues 1 and 3). Each direction covers pace, emphasis, pauses, loudness, pitch movement and how the voice is placed, such as low and kept in the mouth.

| Route | How the direction gets in | Main risk |
| --- | --- | --- |
| Baseline | Version 4.1, words only | |
| A. Qwen3-TTS 1.7B Base with a written direction | Text, passed as `instruct_ids` | The 0.6B model ignored directions in our test, and this one doesn't promise to follow them |
| B. IndexTTS 2.5 | A second clip or emotion settings, plus a speed setting | Lists about 6 GB of GPU memory, which is all we have |
| C. Edit the sound after rendering | Change length, pitch and loudness of single words | Can sound processed, and the listener already disliked version 4's edits |
| D. Perform it, then convert the voice | A person acts the line and a converter makes it Doom | Needs a person for every line |

Start with two lines on every route:

1. **Film 01**, for the basics. The listener has given exact directions for it: start slower, wait longer, break after "something", then stress the R in "deter" without the pitch going up. [The notes](FEEDBACK.md#film-01-against-the-real-clip) have the numbers.
2. **Film 03**, for drama. It needs a rise, two long pauses and a soft, fast phrase.

Drop routes that clearly fail, then run the rest on all the development lines, with and without the direction.

**Score three things separately:** did it follow the direction, does it still sound like Doom, and are the words clear?

**Done when** one route wins at least 17 of 24 blind pairs against version 4.1. Chance alone would do that about 3 times in 100. If none does, consider fine-tuning or a rented GPU before building anything.

## Step 4. Build version 5

Build it only around the winner (issue 17).

- `pipeline.py "Line." --direction "Contempt. Rise, then throw away the end."`
- A direction becomes a plan with targets for each phrase. You can read and edit that plan.
- The voice model sits behind one small interface, so we can swap it.
- The judge checks the plan. Fixed limits stay only for real defects, such as wrong words, garbage or a cut ending.
- Finish the tone last (issue 12): match it to the film, then set the loudness.

**Done when** it reproduces step 3's results from a clean checkout and the old rules it replaces are gone.

## Step 5. Prove it

1. Render the held-out film lines and at least ten new lines once, with settings frozen.
2. Run a blind test of the film, version 4.1 and version 5. Use the main listener and, for any public claim, several more people.
3. Remove one part at a time to show what each adds.
4. Write a report with the method, results with uncertainty, failures, limits and licenses.

**Done when** someone else can follow the report and repeat the numbers with their own clips. Film audio and cloned recordings stay out of the public repository.

## Where to stop and ask

Stop for the listener after step 2 (are the directions right?), after film 01 and 03 in step 3 (which routes sound promising?) and at the end of step 3 (which one do we build?).
