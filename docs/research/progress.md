# Pro upgrade Phase 2: progress

Order approved 2026-12-11. One upgrade per commit, each with tests and a demo in docs/research/demos/ (the MP4s are
not committed: `*.mp4` is gitignored; each demo has a script `demo_NN_*.py` that rebuilds it).

| # | Upgrade | Status | Commit / demo |
|---|---|---|---|
| 1 | Broadcast voice chain + room tone + breath gaps | done | demos/01_voice_chain.mp4 |
| 2 | Automatic best-take selection | next | |
| 3 | Lip-flap for Stick and Byte | | |
| 4 | Camera rig + easing set + indicate / circumscribe / flash / lagged-start | | |
| 5 | Path draw-on + shape morphs | | |
| 6 | Code block: typing, line focus, diff morph | | |
| 7 | Music -14 LUFS + sidechain + cached library + Kenney SFX | | |
| 8 | Known-script word aligner (only if it beats faster-whisper) | | |
| 9 | Script linter gate | | |
| 10 | Final QC suite | | |
| 11 | Reviewer upgrade | | |
| 12 | Chapter markers + OpenTimelineIO export | | |

## Next step
Upgrade 2: `exposit/voice_takes.py`. N Chatterbox takes per line; score = ASR word errors vs the script
(faster-whisper) + speech after the last scripted word (artefact) + clipping + long inner silences + pitch rise for
"curious" lines + length outlier; keep the best; write the scores next to the audio.
