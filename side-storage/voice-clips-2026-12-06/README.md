# Voice clips — side storage

Generated Egyptian Arabic voice clips, kept here as plain storage.

- 1197 clips, one sentence each, `clips/nv-NNNN.opus`
- Sentence for each clip: `transcripts.csv` (`file|text`)
- Format: Opus, 24 kbps, mono, 24 kHz source
- Source: the private voice dataset `nilvo-voice-v1` (1197 clips, 68.9 minutes of audio)
- Generated Dec 6, 2026

Nothing in the app or in training reads this folder. The training source of
truth stays the private Kaggle dataset; this copy is storage only.

This repository is public, so anyone can download these clips.

`flags.csv` lists the 4 clips whose source certification marked MISMATCH
(audio did not match its sentence). They are kept here for completeness and
should not be used as clean training data.
