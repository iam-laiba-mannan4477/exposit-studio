# ai-agents-long: production plan (final video APPROVED)

Brief: `prompts/ai-agents-longform-youtube.md`. 16:9, 1920x1080, 9-10 min, one narrator (Chatterbox, ref_voice.wav).
YouTube long-form only: no Instagram Reel or Short (the brief overrides AGENTS.md section 4).

## G1 (2026-12-16): review history
| Item | Where | State |
|---|---|---|
| Script, 1,350 words, ~10.0 min estimated | `script.md` (source: `lines.py`), `code_blocks.md` | done |
| Sources, 43 claims; 63/63 quotes found | `sources.md` (from `make_sources.py`) | done |
| Lint | `lint-report.md` | PASS, 0 errors |
| Claim coverage | `review-tools.md`, `review-input.json` | PASS |
| Independent reviewer | `review-verdict.md` | PASS on f57602f (verdict commit 5ea5beb) |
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
- The "interview answer" card texts are written (storyboard.md) and go to the reviewer; pending review.
- **End line:** `end-yt.wav` (approved, from the PQC production; 6.71 s; not in git) is used WHOLE and never regenerated.
  G2 narration skips `lines.END_LINE`. The end-screen text appears on the measured words (`end-yt.timing.json`, from
  `end_slide.py`): "If you want tech" 0.04, "to make sense to you" 0.78, "Like" 2.49, "Share" 3.67, "Subscribe" 4.89,
  "Tech with Laiba" 5.71 s after the file starts.
- Not started (later gates): narration, storyboard, toolkit table, Blender shots, render.

## G1: APPROVED by the owner (2026-12-16)
After the review: the owner's edits to lines 26, 53, 89, 90+91 (merged) and 92+93 (merged), same claims and notes
(115 lines now). Lint PASS, 63/63 quotes, coverage PASS. Passive-voice warnings accepted. Voice tests approved.

## G2 narration: ready, the owner starts it
`narrate.py`: one take per line, CTC tail trim, one retake only for a wrong/missing/extra word, `end-yt.wav` whole.
```
tmux new -s agents "docker exec -it -w /app exposit-studio-studio-1 /opt/venv/bin/python docs/plans/ai-agents-long/narrate.py; exec bash"
```
Result: `audio/report.md`. Re-running the command resumes.

## Rebuild (in the container, from /app)
`python3 docs/plans/ai-agents-long/make_sources.py` then `/opt/venv/bin/python docs/plans/ai-agents-long/g1.py`.

## G2 narration: APPROVED by the owner (2026-12-17)
115 of 115 lines recorded (`audio/report.md`). `ch8_07` re-recorded with PRON GPUs = "G P Use"; the owner says it sounds right and approved the narration as a whole.
The three lines the report flagged (`cold_03`, `ch8_13`, `ch9_05`: the aligner mis-hears AI/P99/cue, a transcript issue) are covered by that approval; nothing is re-recorded.
WAVs are not in git; the reports and per-line state are.

## G3 (2026-12-17): storyboard + preview of the cold open and chapters 1-2: READY FOR THE OWNER (pending review)
| Item | Where |
|---|---|
| **Preview video** (cold open + chapters 1-2, 130 s, 1080p30, voice + music + SFX) | `docs/plans/ai-agents-long/preview-g3.mp4` (not in git, like every mp4) |
| Storyboard for the whole video, the fixed diagram layout, the build order by chapter, pattern interrupts, the 9 interview-answer card texts for review | `storyboard.md` |
| Table "studio tool -> where it is used", with a reason for each unused tool | `toolkit.md` |
| QA report: problems found and fixed, QC suite, sync table (87 word cues, 0 outside -0.10..+0.05 s; 62 structure cues exempt with reasons) | `qa-report.md` |
| Stills sheet of the preview | `stills/qa-stills-sheet.png` |
| Word times for all 114 narrated lines (CTC) | `audio/lines/*.timing.json` (from `measure.py`) |

Open points for the owner: the 3D loop orbit is a labelled 2D stand-in; CAMBI/VMAF cannot run here (no libvmaf in the container's ffmpeg);
the interview-answer card texts still need the reviewer; the centre box says "Model" in chapters 1-2 and "Agent" in the montage.
Render and rebuild: `render_g3.sh` (tmux command in its header). Not started: G4 (full render, Blender shots as commands, e2e sync, QA, final QC), G5.

## G4 pipeline (2026-12-18, pending review): `run_all.sh` (not run yet)
One resumable script, in the container, one heavy job at a time (2 CPUs, 8 GB, no GPU): preflight, measure, G3 preview
(path printed when done), 5 Blender shots one by one, full audio + sync fit, render per chapter, join, full sync check, QA stills,
export (1080p, CRF 23), subtitles.srt, thumbnails A/B, youtube-long.txt (chapter times from the timeline), full QC.
Progress: `~/run_all.log`; per-step logs in `logs/run_all/`; markers in `out/run_all/`.
**Blocker:** `scenes.py` has scenes only for the cold open and chapters 1-2 (`Preview`). Chapters 3-10 and the outro (about 85 of
the 115 lines) have no scene code yet (`scenes.Full`). `full.py check` stops the run before the render with that message.

## Final video: APPROVED by the owner (2026-12-28)
`export/video-youtube-long.mp4` (not in git), sha256 `6043298e6ed915a1407cc02b0c55997f92703f74751f593dfb62834808059ffc`.
Earlier "pending review" notes above are history.

## Thumbnail: APPROVED by the owner (2026-12-28)
`export/thumbnail-final.png` (variant A of `thumbnails.json`, not in git).
