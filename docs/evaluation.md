# Evaluation workflow for the rebuild

Use the Listening Room for all six phases. Keep the main checkout independent of the legacy pipeline. Reuse method-independent tooling. Choose models and local tools autonomously. Use low-cost agents for small tasks and share findings through private reports. Keep review data easy to query during iteration.

## Preserve the starting point

Before replacing 4.1, create an independently restorable local archive. Include Git history, ignored files, recordings, reports and their builders, experiments and dependencies. Verify a restore without access to the original checkout. Keep the legacy worktree for testing. A worktree shares Git history and cannot serve as the archive.

## Build the viewer before experiments

Use a desktop-only local web app with a database and no cloud dependency. Use one page with reorderable line rows that expand for grading. Pin the original and show recent versions. Keep every older version and variant playable through history. Index new attempts from separate immutable experiment folders. Keep audio out of Git.

Let the listener edit requirements, grade takes and reorder lines. Autosave those changes and verbatim comments. Export portable JSON for agents. Verify that a restart and a new batch preserve earlier reviews and priorities.

Use one listening workflow. Show playback, ratings, the checklist and written notes together. Skip separate review modes, staged reveals and microphone input. Let the listener switch takes, match playback loudness and loop a selection on the waveform. Put slower playback, original levels, shortcuts, reliable word alignment and pitch, loudness and timing plots under optional controls. Leave audio files unchanged.

Saving a favorite copies the recording to a separate private folder for personal listening. Ignore favorite status when selecting examples, grading, calibrating checks or training models.

## Set the target

Give each recording one review keyed by recording ID. The intended delivery belongs to the recording. Use deadpan sarcasm as the default for new lines. Judge threats through restraint and deliberate emphasis. A louder voice alone misses the character.

## Define requirements

1. Basics has two checks, naturalness and technical integrity.
2. Character includes the listener's cadence and regal delivery rules. Keep the voice slow, calculated, deep and dark. Give pauses room without stretching every word.
3. Film Line Reproduction applies to originals and attempts to reproduce them. Store film directions here. Use the recording's comment for feedback on a take.

The initial deadpan and threatening actor tests cover delivery before voice conversion. Compare the 101 readings for direction. The listener found the voices generic, hurried and short on pauses. Use the existing 4.1 reviews before requesting more baseline grades.

Draft one audible test per requirement. Cite the evidence and link timestamped positive and negative examples when available. Let the listener approve, reject, rewrite, split or add requirements. Only approved requirements count. Let the listener pass a group in one click or expand it to grade individual requirements.

Keep an open text box available throughout experimentation for the listener to describe or revise qualities in their own words. Support comments on the whole recording, a timestamp or a loopable range. Allow links to requirements. Preserve the original observation separately from hypotheses and evidence for or against each explanation.

## Keep reviews interpretable

Version both recordings and requirements. Keep each review tied to the versions heard and assessed. Show recent versions by default and make older history available on demand. Preserve historical approval alongside current eligibility. Carry forward unchanged grades on the same recording and flag affected requirements for reassessment.

## Review takes

Originals and saved recordings can be graded like any take. Let the listener reject a take immediately with an optional reason. Leave unanswered items ungraded.

Screen for technical faults and propose qualitative grades with evidence. Offer a short resumable review queue. Keep every excluded take accessible. Only the listener assigns the two ratings and gives [final approval](adr/0002-listener-approval.md).

Grade each approved general and line-specific requirement as pass, fail or ungraded. Before a measurement can veto a take, spot-check it against known faults, listener-approved takes and film clips. Record misses and false rejections. Keep unreliable checks advisory or drop them.

| Rating | Doom likeness | Personal satisfaction |
| --- | --- | --- |
| 1 | Completely different speaker | Terrible |
| 2 | Slight resemblance | Dislike |
| 3 | Recognizable impression | Acceptable |
| 4 | Very convincing Doom | Really good |
| 5 | Could pass for a movie recording | Exactly what I wanted |

Approval requires every applicable requirement to pass and both ratings to equal 5. An ungraded requirement leaves the review incomplete. Report progress using individual grades and both ratings. Never average away a failure.

## Choose the next experiment

Work on the listener's highest-priority line first. Periodically check a small, varied set of other lines for regressions. Reserve a separate untouched set to test generalization.

## Run controlled comparisons

Trim unintended leading silence from new listening copies. Preserve breaths and raw takes. Measure cadence from speech onset and report word duration separately from pauses. Check the final audio after each edit.

Before rendering, record the hypothesis, predicted outcome, baseline, controls, changed variable, lines, targets, attempt budget and criteria for success and failure. Compare the same lines under both conditions with equal budgets. Save model revisions, settings, seeds and every outcome. For a causal claim, isolate the change or remove one component at a time.

Use [side-by-side listening](https://research.google/pubs/png-bert-augmented-bert-on-phonemes-and-graphemes-for-neural-tts/) for consequential decisions. Present anonymous A and B in the same viewer. Offer A, B, either or neither. Balance playback order across pairs and match overall loudness without flattening within-line dynamics. Keep [quality and speaker similarity](https://arxiv.org/abs/2008.12527) distinct. Record whether identities were visible.

Freeze settings before testing unseen lines. Report first attempts separately from selected takes. Count rejected and unreviewed takes separately. Summarize results by line. Repeated takes from one listener do not establish population preferences.

## Scale experiments with the evidence

Start feasibility tests with two lines and three takes per line per condition. Expand promising approaches to six lines and five takes each. Adjust budgets for cost and uncertainty before each experiment. Validate on held-out film lines and ten unseen original lines.

Research, implement, render and measure independently between reviews. Send short batches when listener judgment could change the next decision. Retire an approach after a demonstrated limitation or repeated failures to improve the target fault. Preserve the evidence and all attempts for reconsideration.

Keep a separate experiment report with requirement results, both listener ratings, first-attempt and best-of-several success, generation time, peak memory and recurring faults.

## Track provisional product goals

Record the goals used for each run. When evidence changes a goal, date the revision and explain why. Preserve earlier results against their original goals. Changes to product goals leave individual take approval unchanged.

- Obtain an approved reproduction of every development film line.
- On ten unseen original lines, aim for seven approvals on the first take and nine within three takes.
- Check whether the listener can reliably identify the requested delivery in contrasting readings.
- Set a latency goal after measuring viable models locally.
