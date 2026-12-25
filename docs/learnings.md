# How it works and what we learned

## What happens to a line

1. The code writes numbers and titles as words, then splits the line at sentence breaks and at any `|`.
2. It plans the pauses: 770 ms before the last sentence, 1,070 ms if that sentence is a question, and 500 ms at earlier breaks.
3. Qwen3-TTS 0.6B Base renders six takes of each phrase. It copies film clips 07 and 04.
4. The judge rejects a take with a missing letter, an extra sound, a high voice, a smooth voice, a rising ending, a long silence, a different speaker, a cut ending or the wrong pace. If fewer than two pass, it renders six more, up to 18.
5. The best take keeps its speed, give or take 5%. The code adds small gaps after words and commas where the voice already dips.
6. It joins the phrases, exports the MP3 and checks that file again. A failed line gets up to three more attempts, and the best one stays.

[ADR 1](adr/0001-judge-takes-without-a-listener.md) explains the letter check.

## The model

- **It has one good voice and two bad ones.** The good one is a growl with almost no clear pitch. One bad voice sits near 150 Hz and sounds sick. The other is smooth, sits near 107 Hz and sounds like ordinary TTS.
- **It copies the clip it hears last.** The choice of reference decides how often it slips.
- **More than half of all takes are unusable, even with the best reference.** The judge hides this.
- **It ignores written directions.** `qwen-tts` drops the `instruct` text for 0.6B models. The 1.7B VoiceDesign model reads it but can't copy Doom, and it changed the speaker too much in our tests.

We tested ten references on three short new lines, then the best ones on four lines that had broken before. Each line had six takes.

| Reference | No fault, short lines | No fault, broken lines |
| --- | --- | --- |
| Clip 07, then 04 (used now) | 9 of 18 | 10 of 24 |
| Clip 07, then 05 | 10 of 18 | 9 of 24 |
| Clip 04 | 10 of 18 | 8 of 24 |
| Clip 01, then 07 (version 3) | 5 of 18 | 4 of 24 |
| Clip 05, then 07 | 8 of 18 | not tested |
| Clip 02 | 5 of 18 | not tested |
| Clip 03 | 5 of 18 | not tested |
| Clip 05 | 4 of 18 | not tested |
| Clip 07, then 02 | 3 of 18 | not tested |
| Clip 07, then 03 | 1 of 18 | not tested |

Clip 04 alone never gave the smooth voice and sounded darkest and grittiest. It jumped to the high voice on long lines and lost all six takes of "Every empire". Clip 05 slowed new lines only from 3.2 to 2.9 syllables per second.

## Timing

- Slowing every syllable sounds wrong. Natural words with gaps between them work better.
- Slowing the reference clip to 70% made the voice worse. It spent 90% of the time in the high voice, against 80% at normal speed.
- The film pauses more. Its silences add up to 15 seconds over 12 lines, against 3 in version 4.
- The film changes speed more, from 1.4 to 4.0 syllables per second. Ours stays between 2.6 and 3.9.

## The judge

- A speaker score can't replace the other checks. It rated both bad voices as good matches.
- A word needs to fail on its worst letter. An average let "terror" pass for "error".
- Whisper guesses words from context, so it misses slurred ones. wav2vec2 reports only the letters it hears.
- When we planted ten wrong words, the letter check caught all ten. It flagged 2 of 452 words in ordinary recordings.
- A growl has no measurable pitch, so the pitch check sees only part of each clip.
- The judge can't hear emphasis, humor or boredom. Every rule it has came from a fault a person heard first.
