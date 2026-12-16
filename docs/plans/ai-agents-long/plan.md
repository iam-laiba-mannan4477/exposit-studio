# ai-agents-long: production plan (pending review)

Brief: `prompts/ai-agents-longform-youtube.md`. 16:9, 1920x1080, 9-10 min, one narrator (Chatterbox, ref_voice.wav).
YouTube long-form only: no Instagram Reel or Short (the brief overrides AGENTS.md section 4).

## G1 (2026-12-16): waiting for the reviewer and the owner
| Item | Where | State |
|---|---|---|
| Script, 1,336 words, ~9.9 min estimated | `script.md` (source: `lines.py`), `code_blocks.md` | done |
| Sources, 42 claims; all quotes found | `sources.md` (from `make_sources.py`) | done |
| Lint | `lint-report.md` | PASS, 0 errors, 7 warnings |
| Claim coverage | `review-tools.md`, `review-input.json` | 0 uncited; 36 lines marked story/opinion/transition/cta for the reviewer to check |
| Independent reviewer | `review-verdict.md` (written by the reviewer session) | pending |
| 3 voice test lines (3 takes each) | `voice-tests/g1_*.wav` + scores (WAVs are not in git) | done, transcripts match |

## For the owner and the reviewer
- The estimate is near the top of the 9-10 min range; narration decides. Chapter 8 is the longest.
- "API" keeps the studio's pronunciation entry ("eh P I"), which makes the voice say the letter A correctly.
- Code blocks 2 and 3 get only one or two spoken lines; line highlights are a G3 risk to check against the narration.
- Code block 3 is 12 lines (the brief asks for about 10).
- Some lines are marked story / opinion (no claim id): listed in `review-tools.md` for checking.
- The "Like. Share." end line failed on Chatterbox in wtd-devops-long: reuse the approved `end-yt.wav`. It is not on
  this machine yet; copy it from the laptop before G2 ends.
- Not started (later gates): narration, storyboard, toolkit table, Blender shots, render.

## Rebuild (in the container, from /app)
`python3 docs/plans/ai-agents-long/make_sources.py` then `/opt/venv/bin/python docs/plans/ai-agents-long/g1.py`.
