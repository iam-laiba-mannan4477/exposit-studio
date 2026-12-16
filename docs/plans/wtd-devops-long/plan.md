# wtd-devops-long: production plan (pending review)

Spec: `prompts/wtd-longform-youtube.md`. Script: `script.md` (built from `lines.py` by `g1.py`). Sources: `sources.md`.
Order (fixed): A script -> B independent review -> C owner approval -> D narration + measured timings -> E board and
scenes -> F Blender (owner renders) -> G chapter renders + e2e sync -> H export. No 3D re-render for a later script change.

## Format
- 16:9, 1920x1080, 30 fps. Key text above the bottom 12% (player bar). Last 20 s: bottom-right ~20% kept free (end screen).
- Paper-explainer template in landscape: stage centre-left (diagrams, 3D), Stick on the right, Byte on the left in
  dialogue moments.
- Persistent chapter HUD at the top: `1 Containers vs VMs · 2 Docker vs Kubernetes · 3 Scaling · 4 Load balancer vs API
  gateway · 5 AuthN vs AuthZ · 6 Latency vs Throughput`. The current chapter glows; a thin progress line runs across the video.
- No burned-in subtitles; `subtitles.srt` from the measured word timings, proofread.

## Characters and voices
| | Look | Voice | Tone |
|---|---|---|---|
| Stick (teacher) | as approved: mortarboard, lab coat, glasses, pointer | Chatterbox, reference `docs/plans/voice-samples/ref_voice.wav` (our Kokoro am_michael narration) | warm, calm, mature |
| Byte (student) | new original stick figure: younger, hoodie, laptop under one arm, backpack, big curious eyes | Chatterbox, reference `voice-tests/ref_byte_am_puck.wav` (our Kokoro am_puck; lighter, younger; no real person). Alternative on file: af_nova | curious, enthusiastic |

Byte's poses: raise hand, think, head-scratch, "ohh!" lightbulb, typing, nodding, thumbs-up. Both talk with
`render/lipsync.Mouth` built from their own lines. One best take of "What's the difference?" (emotion curious) is reused
in every chapter. Emotions per line are in the script (curious / mature / confident + emphasis pause / warm).
Takes: 3 per line, `voice_takes.pick` keeps the best (scores in `<line>.takes.json`).

## Blender hero shots (max 5; the owner renders; 720p 3D layer upscaled in the compositor; labels in skia, no text in 3D)
| # | Chapter | Shot | Reuse |
|---|---|---|---|
| 1 | ch1 | VM/container stack orbit | wtd-devops-1 stack model |
| 2 | ch2 | cluster pull-back, a node fails and its pod restarts on a healthy node | wtd-devops-1 cluster model |
| 3 | ch2 | rolling update, pods swap v1 -> v2 one by one | cluster model |
| 4 | ch6 | highway with cars (latency vs throughput) | new |
| 5 | ch5 | airport gate (optional; 2D fallback: passport scanner + lounge door) | new |
Commands are given at G3, after narration, with the frame cues anchored to measured words.

## Edit and motion (every scene; AGENTS.md section 6)
- Camera: orbits on 3D; push-ins on key words; pull-backs to reveal architecture; 2.5D parallax in 2D; speed ramps; a
  camera move at least every 20-30 s.
- Transitions, one per chapter: ch1 paper tear, ch2 page flip, ch3 zoom-through, ch4 whip pan, ch5 ink-splat mask, ch6
  match cut (highway lane -> recap grid line). Chapter title cards with the number and a short sting (`music_lib.cue`).
- Kinetic text at most 4 words, on its spoken word; highlighter on key terms; myth/fact stamps; "Interview answer" card
  at the end of every chapter. Comment bubbles are labelled "illustrative viewer question", with no usernames.
- Diagrams build in sync with the voice (land-time rule); arrows draw on; nothing static for over 1.5 s.
- Sound: lo-fi bed >= 28 dB under the voice, swelling slightly between chapters; effects >= 18 dB under (pen scribble,
  pop, whoosh, ding on "ohh!", paper tear, click; Kenney CC0). Master -14 LUFS / -1 dBTP.
- Original visuals only: no logos (Docker, Kubernetes, AWS ...), no stock photos.

## Deliverables (YouTube long-form ONLY: no Instagram Reel, no Short; the spec overrides AGENTS.md section 4 here)
- `video-youtube-long.mp4`: 1080p, under ~1 GB, MP4 chapters (`compose.add_chapters`, `check_chapters`).
- `subtitles.srt` (measured timings, proofread).
- `thumbnail-a.png`, `thumbnail-b.png`: 1280x720, "6 DIFFERENCES" + a "Container vs VM" split, Stick and Byte
  reacting, high contrast, readable small, "Tech with Laiba" small. Checked with `qc_final` (thumbnail legibility).
  - a: Stick pointing at the split, Byte head-scratching; b: Byte "ohh!" lightbulb, big "6", Stick nodding.
- `youtube-long.txt`: title under 70 characters (+ 2 alternatives), description with a summary, chapter timestamps
  (0:00 format, from the real cut points, `compose.youtube_timestamps`), sources, "Illustrative viewer comments are not
  real users.", 3-5 hashtags (no #Shorts), tags.
- `wtd-devops-long.otio` next to the export.
- Final checks: e2e sync on the final MP4 with 0 failures, QA pass (section 5), proofread, levels, `qc_final`.

## Gates (the owner approves each)
| Gate | Contents | Status |
|---|---|---|
| G1 | full script (emotions, characters, claim ids, length per chapter), lint, voice test clips | in progress (2026-12-12) |
| G2 | independent reviewer verdict (`review-verdict.md`, written by the reviewer session) | PASS (re-check 2026-12-12: lines 37, 49, 72, 96 fixed; lint 0 warnings; 59/59 quotes) |
| G3 | narration, measured timings, board, stills of every chapter, Blender commands | - |
| G4 | 960x540 preview of the cold open + ch1 with the e2e sync table | - |
| G5 | final export and deliverables | - |

## Known differences from the spec (deliberate; the reviewer and the owner see them)
- ch1 "VM boot in minutes": no source gives a figure, so the script says "slow to boot" (sources.md, "Not sourced").
- ch3 "may need a restart" and "databases often scale up first": not in the sources; the script says "one path".
- Voice tests: 4 lines per character (the owner's G1 request), not 3.
- Cold open uses "virtual machine" in Byte's line instead of "VM" (plainer for the first seconds).

## Build status (2026-12-12, "go straight to the finished video")
| Step | State |
|---|---|
| A script, B review (FAIL minor), fixes 1-7 applied | done; lint PASS; 59/59 quotes; reviewer re-check of old lines 36, 48, 71, 95 (now 37, 49, 72, 96): PASS |
| Pitch rule: only YES/NO questions must rise; wh-questions (what/why/how/which/who) may fall, no retake for pitch (`voice_takes.is_wh_question`) | done |
| D narration (`narrate_long.py`: one take per line, tail trim, retakes only on failure, resumable) | written; **owner runs it** (`audio/report.md` afterwards) |
| Byte (student costume in `render/stick.py`: hoodie, backpack, laptop, big eyes; poses raise-hand, scratch, think, aha + lightbulb, nod, typing, thumbs-up) | done, see `characters.png` |
| 16:9 scene toolkit (HUD with progress line, kinetic text, stamp and comment cards, chapter cards, transitions, diagram scenes per chapter) | next; no audio needed |
| Blender shots (5) | scripts are written once the narration is measured: their frame cues anchor to measured words, so the commands come with the timings, not before |
| Word alignment, sync to measured times, e2e sync, export, QC, subtitles, thumbnails, youtube-long.txt | after the narration |

## PAUSED (2026-12-16, owner: start the AI-agents video instead). Pending review.
Resume here:
1. **Clipped tail cuts:** the narration was trimmed before the CTC weights were in the container, so whisper's word ends
   were used. `check_cuts.py` found 34 of 95 checked lines cut early (e.g. ch6_07 "throughput", recap_02 "servers").
   The weights are now in `/models/torch`. Run `narrate_long.py --reapply` (no recording), then `check_cuts.py` again.
   A `--reapply` run was started and stopped before it wrote anything.
2. `outro_03_p2`/`p3` ("Like.", "Share.") are empty: reuse the approved `end-yt.wav`, which is not on EC2 yet.
3. Then: chapter assembly + alignment, 16:9 scenes, Blender commands, export.
