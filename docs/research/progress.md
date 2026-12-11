# Pro upgrade Phase 2: progress

Order approved 2026-12-11. One upgrade per commit, each with tests and a demo in docs/research/demos/ (the MP4s are
not committed: `*.mp4` is gitignored; each demo has a script `demo_NN_*.py` that rebuilds it).

| # | Upgrade | Status | Commit / demo |
|---|---|---|---|
| 1 | Broadcast voice chain + room tone + breath gaps | done | demos/01_voice_chain.mp4 |
| 2 | Automatic best-take selection | done | demos/02_best_take.mp4 |
| 3 | Lip-flap for Stick and Byte | done | demos/03_lipflap.mp4 |
| 4 | Camera rig + easing set + indicate / circumscribe / flash / lagged-start | done | demos/04_motion.mp4 |
| 5 | Path draw-on + shape morphs | done | demos/05_paths.mp4 |
| 6 | Code block: typing, line focus, diff morph | done | demos/06_code.mp4 |
| 7 | Music -14 LUFS + sidechain + cached library + Kenney SFX | done | demos/07_music.mp4 |
| 8 | Known-script word aligner (only if it beats faster-whisper) | next | |
| 9 | Script linter gate | done | demos/09_lint.mp4, demos/09_lint_report.md |
| 10 | Final QC suite | | |
| 11 | Reviewer upgrade | | |
| 12 | Chapter markers + OpenTimelineIO export | | |

## Next step
Upgrade 8: check the wav2vec2 weight licence first (torchaudio WAV2VEC2_ASR_BASE_960H: fairseq MIT, LibriSpeech
CC-BY 4.0), download (~360 MB) into models/, build exposit/align_ctc.py (torchaudio 2.6 forced_align in .venv-tts),
hand-mark word starts on 20 lines and compare against align.py. Keep only if clearly better.
