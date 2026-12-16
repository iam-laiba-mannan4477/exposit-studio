# ai-agents-long: production plan (pending review)

Brief: `prompts/ai-agents-longform-youtube.md`. 16:9, 1920x1080, 9-10 min, one narrator (Chatterbox, ref_voice.wav).
YouTube long-form only: no Instagram Reel or Short (the brief overrides AGENTS.md section 4).

## G1 (2026-12-16): re-submitted to the reviewer after fixes; waiting for the verdict and the owner
| Item | Where | State |
|---|---|---|
| Script, 1,356 words, ~10.0 min estimated | `script.md` (source: `lines.py`), `code_blocks.md` | done |
| Sources, 43 claims; 63/63 quotes found | `sources.md` (from `make_sources.py`) | done |
| Lint | `lint-report.md` | PASS, 0 errors |
| Claim coverage | `review-tools.md`, `review-input.json` | PASS |
| Independent reviewer | `review-verdict.md` | first verdict FAIL (fixable); re-review pending |
| 3 voice test lines | `voice-tests/g1_*.wav` (not in git) | see `voice-tests/*.takes.json` |

## Changes after the first review
- All 8 required fixes; owner's wording for lines 3, 4, 110, 112, 114.
- OWASP cited from the Top 10 for LLM Applications 2026 (released 4 Aug 2026): LLM01:2026 Prompt Injection,
  LLM03:2026 Excessive Agency. Embeddings "(classic)" page replaced; moved pages cited at current addresses.
- **Layer colours:** the refund cap and the human approval are the green TOOLS layer everywhere (chapters 4, 6, 10).
  Red (guardrails) is untrusted-content marking, filters, allow-list, rate limit, sandbox, audit log.
- Not applied: the reviewer's "recommended, not blocking" items.

## For the owner
- The estimate is at the top of the 9-10 min range; narration decides.
- "API" keeps the studio's pronunciation entry ("eh P I"), which makes the voice say the letter A correctly.
- "OWASP" is read "Oh-wasp" (added by the writer).
- Code blocks 2 and 3 get only one or two spoken lines; line highlights are a G3 risk. Code 3 is 12 lines.
- The "interview answer" card texts are not written yet; they go to review before G3.
- Reuse the approved `end-yt.wav` for the end line; it is not on this machine yet.
- Not started (later gates): narration, storyboard, toolkit table, Blender shots, render.

## Rebuild (in the container, from /app)
`python3 docs/plans/ai-agents-long/make_sources.py` then `/opt/venv/bin/python docs/plans/ai-agents-long/g1.py`.
