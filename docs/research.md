# Research notes

A first pass on December 26, 2026, to shape [the plan](../PLAN.md). We read model pages and paper abstracts, not the full papers, and ran only the 0.6B model we already use. Check details before relying on them.

## Models that take a direction

| Model | What its page says | License | What it means for us |
| --- | --- | --- | --- |
| [Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) | Lists instruction control for the CustomVoice and VoiceDesign models, not for the Base models that clone. Supports fine-tuning. | Apache 2.0 for 1.7B Base | The library has no direction setting for cloning. We passed directions to the 0.6B model anyway, and it ignored them. The 1.7B Base model is untested. |
| [faster-qwen3-tts](https://github.com/andimarafioti/faster-qwen3-tts) | Accepts `instruct` when cloning with a Base model. Calls it experimental, and more predictable when the transcript of the reference is used. | MIT | It can't help our 0.6B model follow directions, because we already tested that with the transcript. |
| [IndexTTS 2.5](https://huggingface.co/indexteam/indextts-2.5) | Clones a voice and controls emotion separately. Takes emotion settings and a duration factor. Needs about 6 GB. | [bilibili model license](https://github.com/index-tts/index-tts/blob/main/LICENSE), with conditions on use | Closest fit to what we want. Memory is tight. Read the license before publishing. |
| [Step-Audio-EditX](https://huggingface.co/stepfun-ai/Step-Audio-EditX) | A 3B model that edits emotion and speaking style in existing speech, in repeated passes. Has a 4-bit version. | Not listed in the metadata | Could fix a take after rendering. May not fit in 6 GB. |
| [Chatterbox](https://huggingface.co/ResembleAI/chatterbox) | Clones a voice. Second-hand sources describe an emotion strength setting. | MIT | A simple backup. One dial is less than we need. |

[TED-TTS](https://arxiv.org/abs/2601.03170) changes emotion and speed inside one sentence without training, which is what film line 03 needs. We haven't looked for its code.

## Speed

`faster-qwen3-tts` publishes numbers for the 0.6B model on an RTX 4060 under Windows: 2.26 seconds of audio per second of computing, against 0.23 for the standard library. We have an RTX 4050 and render six takes at once, so our gain may be much smaller. Six takes of a four-second line already take about 8 seconds, or about 3 seconds of audio per second of computing. The Qwen page also points to vLLM-Omni.

## Knobs and dials

The standard parameter set for voice research is eGeMAPS, available through [openSMILE](https://audeering.github.io/opensmile-python/). These are the features to start with.

| What you hear | What to measure |
| --- | --- |
| Speed and weight | Syllables per second for each phrase, and the length of each word against what is normal for it |
| Drama | Where pauses fall and how long they last |
| Melody | Middle pitch, range, slope over a phrase, and the fall at the end |
| Emphasis | Loudness, length and pitch of a word against its neighbors |
| Softness | Loudness curve over the line |
| Growl and roughness | Harmonics-to-noise ratio, cepstral peak prominence, jitter and shimmer |
| Dark or bright | Alpha ratio (50 to 1000 Hz against 1 to 5 kHz), Hammarberg index and spectral slope |
| Low, kept in the mouth | Our guess: lower first formant, less treble and softer consonants. Test it with the listener. |

Jitter, shimmer and pitch need a steady pitch, and a growl barely has one. Five film clips had no pitch we could measure, so those features may fail on the clips that matter most.

## Can a number replace a listener?

Not yet, and the evidence is mixed.

- [TTSDS2](https://arxiv.org/abs/2506.19441) compared 16 metrics. Only one, its own, correlated above 0.50 with people in every test. It compares sets of recordings, so 12 clips may be too few.
- [ProsodyEval](https://arxiv.org/abs/2509.19928) found that common sound metrics match human hearing poorly. Its own metric, DS-WED, did better. It measures how varied the delivery is.
- [A study from 2025](https://arxiv.org/abs/2511.02104) checks where emphasis and breaks fall and how they are produced. That is close to our word-by-word comparison, and it matched human ratings well.
- [One study of audio models as judges](https://arxiv.org/abs/2506.05984) found Gemini agreed with people about as well as people agreed with each other on speaking style.
- [ParaPairAudioBench](https://arxiv.org/abs/2606.24648) found such judges 32 points behind people on fine details, and bad at calling a tie.

So we test every score against our listener first. An online judge would also mean uploading the clips, so ask before using one.
