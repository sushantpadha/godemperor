# Voice performance

How a written line becomes a recording, and how we decide it is good enough.

## Language

**God-emperor mode**:
You give Doom a **Line** and he delivers it with deadpan sarcasm by default.

**Film mode**:
You give Doom a **Line** and cues for how to perform it in a scene. The cues can include sound or video.

**Accent**:
How Doom pronounces words, including which syllables he stresses. You can recognize his voice even when he gets the accent wrong.

**Line**:
The complete text the character says in one recording.
_Avoid_: prompt, script

**Phrase**:
A part of a line performed in one breath, between two beats.
_Avoid_: chunk, segment

**Beat**:
The planned silence between two phrases.
_Avoid_: gap, hold

**Take**:
One recorded attempt at a line or phrase.
_Avoid_: sample, candidate

**Reference**:
The recording the voice imitates.
_Avoid_: voice prompt

**Anchor**:
The recordings that every take's speaker is compared with.

**High voice**:
The model's second voice, near 150 Hz, which does not sound like Doom.
_Avoid_: high register, high tones

**Pace**:
Syllables per second, with silences left out.
_Avoid_: speed, tempo

**Judge**:
The automatic evaluator that screens a **Take** for faults.

**Fault**:
A specific defect the **Judge** flags in a **Take**.

**Excused letter**:
A letter most takes appear to miss, which we blame on the judge and not the voice.
_Avoid_: blind spot

**Smooth voice**:
The model's ordinary TTS voice, with a clear low pitch and no growl.
_Avoid_: generic voice

**Listener**:
The person who decides whether a recording is good.

**Target**:
The intended sound and delivery of a **Line**, including the **Listener**'s corrections.

**Requirement**:
One audible property a **Take** must have to meet its **Target**.

**Grade**:
The verdict on one **Requirement** for one **Take**.

**Rating**:
The **Listener**'s score for Doom likeness or personal satisfaction.

**Stylistic default**:
A usual delivery choice that an explicit direction can override.

**Observation**:
What the **Listener** heard, in their own words.

**Hypothesis**:
A possible explanation for an **Observation**.
