# Voice library — side storage

Generated Egyptian Arabic voice clips: 30 voices, 8 moods, 2 sentences.

- 480 clips, 16 per voice, one sentence each: `vNN/<mood>/vNN__<mood>__<NN>.opus`
- 8 moods: calm, excited, sad, angry, tired, surprised, playful, serious
- 2 sentences, identical across every voice and mood, so only the delivery differs
- Format: Opus, 24 kbps, mono, 24 kHz source
- `manifest.csv`: file, voice_id, mood, sentence, text, seconds, bytes

Voices are neutral ids v01..v30 on purpose. The mapping from those ids to the
real voice names is kept out of this repository.

Nothing in the app and nothing in training reads this folder. The training
source of truth is the private Kaggle dataset; this copy is storage.

This repository is public, so anyone can download these clips.
