# Pro upgrade Phase 2: progress

Order approved 2026-12-11. One upgrade per commit, each with tests and a demo in docs/research/demos/ (the MP4s are
not committed: `*.mp4` is gitignored; each demo has a script `demo_NN_*.py` that rebuilds it).

| # | Upgrade | Status | Commit / demo |
|---|---|---|---|
| 1 | Broadcast voice chain + room tone + breath gaps | done | demos/01_voice_chain.mp4 |
| 2 | Automatic best-take selection | done | demos/02_best_take.mp4 |
| 3 | Lip-flap for Stick and Byte | done | demos/03_lipflap.mp4 |
| 4 | Camera rig + easing set + indicate / circumscribe / flash / lagged-start | done | demos/04_motion.mp4 |
| 5 | Path draw-on + shape morphs | next | |
| 6 | Code block: typing, line focus, diff morph | | |
| 7 | Music -14 LUFS + sidechain + cached library + Kenney SFX | | |
| 8 | Known-script word aligner (only if it beats faster-whisper) | | |
| 9 | Script linter gate | | |
| 10 | Final QC suite | | |
| 11 | Reviewer upgrade | | |
| 12 | Chapter markers + OpenTimelineIO export | | |

## Next step
Upgrade 5: `motion2.draw_on(path, k)` (PathMeasure segments, Manim Create/Write) and `motion2.morph(a, b, k)`
(resample both outlines to N points, align the start point, lerp).
