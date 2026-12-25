# Listening feedback

The listener decides what is good. The judge only filters out known faults. Add a row after each listening session, in the listener's own words, then turn new problems into entries in [ISSUES.md](ISSUES.md).

## Version 4.1

It keeps each line whole and makes sure sentences are at least 700 ms apart.

| Clip | What the listener heard | What changes |
| --- | --- | --- |
| Latveria | "Great for the deadpan style we have" | New favorite. Keep 700 ms as the default between sentences. |
| Every empire | "The new clip gets darker and it's great, new fave" | New favorite. |
| Film 01 | Not so good. See the notes below. | First test for directions. See issue 3. |

### Film 01 against the real clip

The listener described the difference from the film. The numbers come from our word alignment, which can be off by a few hundredths of a second.

| Part | What the listener asked for | Film | Version 4.1 |
| --- | --- | --- | --- |
| "Something's coming" | A tiny bit slower | 4.5 syllables per second | 4.7 |
| Pause after it | 1.3 times as long, so about 0.9 s | 2.34 s | 0.70 s |
| Second "something" | A gap after it | 0.36 s long, then a 0.08 s gap | 0.46 s long, then a 0.06 s gap |
| "May not be able to deter" | Speed up a tiny bit | 4.3 syllables per second | 4.8 |
| "Deter" | Stress the R without changing the tone | 0.56 s, near 80 Hz | 0.52 s, near 101 Hz |
| Whole second phrase | "Your tone went high" | Too little clear pitch to follow | Climbs from 91 to 101 Hz |

Two notes don't match the numbers. We already say "may not be able to deter" faster than the film, and the film's gap after "something" is short too. Our longer "something" may be what makes the phrase feel slow and unbroken. Try both readings and let the listener choose.

## Blind test: version 4 against unedited whole lines

The listener picked the whole line in 5 of 6 pairs. "All the chosen ones are good btw, please add them to running examples, I love it." Each one is saved as `favorite.mp3` in its folder.

| Clip | Pick | Note |
| --- | --- | --- |
| Film 01 | Version 4 | |
| Film 03 | Whole line | |
| Latveria | Whole line | "Inter-sentence gaps which are needed are lacking" |
| Dr. Banner | Whole line | |
| Doom will remember... this | Whole line | It has no pause at the ellipsis |
| Every empire | Whole line | "Great" |

## Version 4

| Clip | What the listener heard | What changes |
| --- | --- | --- |
| All | The entire pipeline feels very janky, version 4 most of all | Stop adding rules. Follow [the plan](PLAN.md) to version 5. |
| All | We feed in the dialogue with no guidance on how to deliver it. Deadpan with an optional sarcastic pause is only enough in certain cases. | Directions are the main experiment. See issue 3. |
| All | Speeding up, emphasizing more and going low, speaking in the mouth, are basics it should manage | Each one becomes part of a direction and gets tested. See issue 3. |
| All | Compare against the qualities of the film recordings as well as the waveform | See issue 16. |
| All | Slow inference slows down our iteration | First step of the plan. See issue 2. |

## Version 3

| Clip | What the listener heard | What changed |
| --- | --- | --- |
| Every empire | A complete breakdown that turns into a generic TTS voice | The judge rejects a smooth or dull voice. The reference is now clips 07 and 04. |

## Version 2

| Clip | What the listener heard | What changed |
| --- | --- | --- |
| Red controller, Latveria | The slower pace is spread over every syllable. Make the words faster and the pauses between them slightly longer. | Words keep their speed, give or take 5%. Small gaps go between them. |
| "Enjoy this moment" | 3 to 4 seconds of garbage at the end | The judge rejects a silence over 900 ms inside a phrase. |
| Every empire | A few very high tones, as if Doom is losing control or is sick | The judge rejects a high voice. |
| "The rice" | The end goes up. It should always go down, because this is Doom talking. | The judge rejects a rising ending. |
| Film 01 | "Deter" goes on too long | Shorter now, but nothing checks it. See issue 6. |
| Film 02 | No pause between "before this day is done" and "we shall be faced" | Partly fixed. See issue 7. |
| Film 03 | No contempt in the first part, a weak pause, and "stolen lives" isn't faster and softer | Open. See issues 8 to 10. |
| Film 04 | The film is much darker and grittier | Open. See issue 12. |
| Film 05 | As 04, and the film weighs each word | Open. See issues 11 and 12. |
| All | It works in some places and fails strangely in others. It feels unpolished. | Open. See issues 1 and 5. |

## Approved

"Consider your error. Then return." from the first auditions is the only take the listener has approved. It is `tests/recordings/approved.wav`. Its strengths are the slower "consider" and the pause before "Then return."
