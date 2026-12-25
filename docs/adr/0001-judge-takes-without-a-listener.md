# Judge takes automatically, letter by letter

The pipeline has to run without a person choosing takes. We render several takes of each phrase and score them with wav2vec2 CTC, which reports each letter from the sound alone. Whisper guesses words from context, and it passed all ten clips of the first pack, two of them with no pause before the punchline.

We considered asking a language model to choose pauses. In our trial it gave six of the seven eligible lines nearly the same pause, so fixed beats from the approved takes do the same job and can be tested.

The judge can't hear humor or emphasis. We accept that. The listener's verdict always wins over a score, and approved recordings become tests.
