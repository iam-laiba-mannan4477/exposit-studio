# Aligner benchmark (pro upgrade 8)

Error = measured word start - true start. Built by `docs/research/aligner_bench.py`.

| Set | Engine | n | mean abs (ms) | median (ms) | p90 abs (ms) | within 50 ms | within 100 ms | worst (ms) |
|---|---|---|---|---|---|---|---|---|
| A. spliced (every word) | faster-whisper base.en | 121 | 447.3 | -466.2 | 585.8 | 0% | 0% | 799.7 |
| A. spliced (every word) | wav2vec2 CTC (known script) | 121 | 81.0 | 74.4 | 156.1 | 26% | 74% | 200.2 |
| B. real narration (sentence-first words) | faster-whisper base.en | 38 | 108.3 | -80.0 | 271.0 | 29% | 74% | 325.0 |
| B. real narration (sentence-first words) | wav2vec2 CTC (known script) | 38 | 36.1 | 36.0 | 60.9 | 68% | 95% | 142.0 |

## Reading the result (2026-12-11)

- **Set B (real Chatterbox narration) is the decisive one.** CTC: mean 36 ms, 90th percentile 61 ms, 95% within
  100 ms. faster-whisper: 108 ms, 271 ms, 74%. **CTC is clearly better: kept, and now the default.**
- **Set A shows *why*.** faster-whisper puts each word's start at the end of the previous word, so a pause before
  a word is counted as part of that word: median -466 ms on spliced lines with 20-100 ms gaps. Our narration pauses
  on purpose before "aha" words (`pause_before`), which is where sync matters most.
- **CTC reads slightly late:** median +36 ms on real speech, +74 ms on spliced words. This is the known lag of CTC
  spikes behind the true onset. It is inside the land-time window (-0.10..+0.05 s, aimed at -0.025 s), so there is
  no correction. It isn't calibrated on this data, to avoid fitting the test.
- **Caveat:** set B only checks the first word of each sentence (the only words with an unambiguous true onset in
  continuous speech); set A checks every word, but on spliced Kokoro speech.
