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
| 8 | Known-script word aligner (only if it beats faster-whisper) | done: kept (36 vs 108 ms mean error) | demos/08_aligner.mp4, aligner-bench.md |
| 9 | Script linter gate | done | demos/09_lint.mp4, demos/09_lint_report.md |
| 10 | Final QC suite | done | demos/10_qc.mp4, demos/10_qc_report.md |
| 11 | Reviewer upgrade | next | |
| 12 | Chapter markers + OpenTimelineIO export | | |

## Next step
Upgrade 11: exposit/review_tools.py: source tiers in sources.md, claim coverage report (lines -> claim ids -> quote +
URL), cached source snapshots (data/sources/<sha>.txt), and a 1-5 engagement rubric added to the reviewer task schema.

## Findings to look at (not fixed here: production work)
- pbefe34368b (a pre-upgrade Short): -15.8 LUFS (the old -16 target) and CAMBI banding 16.9 in its dark gradients
  (`docs/research/demos/10_qc_report.md`). New renders: add dither/grain to large gradients.
- wtd-devops-long G1 script: the linter reports 4 errors and 8 warnings (`docs/research/demos/09_lint_report.md`).
