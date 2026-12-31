# Instructions for coding agents working in this repository

Exposit Studio is a local video production studio (Python/FastAPI backend in `exposit/`, React UI in `web/src/`).
This file covers two jobs: **answering role tasks** for a production, and **changing the code**.

## 1. Answering Exposit role tasks (the "agent bridge")

When the studio's AI provider is set to **Agent bridge** (the default, no API cost), each role in a production
(Researcher, Creative Director, Storyteller, Visual Planner, Animation Producer, Quality Reviewer) writes a task file
and waits for an answer.

If the user asks you to "answer the Exposit tasks" (or similar):

1. List the open tasks: `data/bridge/tasks/*.json` (or run `python -m exposit.cli bridge`).
2. For each task file, read it. It contains:
   - `role`: which role you are acting as;
   - `system`: that role's full instructions and the JSON shape it must return;
   - `user`: the input (brief, facts, strategy, ...) as JSON;
   - `result_path`: where your answer goes.
3. Do the work the `system` text describes, for the input in `user`. For the Researcher, verify technical claims
   against official documentation and cite real URLs you have checked; never invent a source.
4. Write **only one JSON object** (no prose, no code fences) to `result_path`, as UTF-8.
   Alternatively: save it to a file and run `python -m exposit.cli bridge answer <task-id> <file.json>`.
5. The studio validates your JSON against the role's schema. If it does not fit, a new task appears for the same role
   with the validation errors appended to `user`; answer that one too.

Rules while answering tasks:
- Do not edit any other file, start or stop the studio, or run anything other than the commands above.
- Do not install anything a task mentions. Tool recommendations are recorded for the user to approve.
- Answer tasks one at a time, in the order they were created; later roles depend on earlier answers.

Treatments include an optional `blender3d` (render/blender3d.py builds the scene in Blender from primitives;
render/shot3d.py composites the frames and draws the labels). Offer it only when the task's `three_d.available` is
true, at most 2-3 shots per 60 s, and never put readable text in the 3D scene.

## 2. Changing the code

- Run the tests before and after a change: `python -m pytest -m "not slow"` (fast), `python -m pytest` (full, ~3 min:
  really narrates and renders at 540p).
- UI: `cd web; npm run dev` serves on http://127.0.0.1:5173 and proxies `/api` to the studio on port 8600.
  Rebuild with `npm run build`; the studio serves `web/dist`.
- Keep the rules in `docs/FEATURE-STATUS.md` true: nothing is shown as working unless it works; planned features are
  labelled "Planned"; no paid service runs without the user's budget; no secret goes into source code.
- Hardware target: 8 GB RAM, integrated graphics, no CUDA. One job at a time (`exposit/app.py` worker).

## 3. Commit and push after every change (standing rule from the channel owner)

- `docker` is the main working branch: work on it, not on `pro-visuals` or `main`.
- After EVERY change, commit and push to `origin/docker`, whether the owner has approved it yet or not. The
  commit message says plainly whether the work is "approved" or "pending review".
- Never commit secrets (`.env`), the render cache, `data/` (productions and their media), or large MP4/WAV/PNG render
  outputs (`docs/plans/*/out/`, `*.mp4`, `*.wav` are in `.gitignore`). Source code, specs, prompts, docs, tests and
  small files under `assets/` are committed.

## 4. Two exports per production (standing rule from the channel owner)

Every production exports TWO videos with identical content, differing only in the end slide. The content is
rendered once; only the end slide is rendered twice, and each video is joined from the same clips
(`director.VARIANTS`, `director.youtube_end`, `director.assemble`).

1. **Instagram Reel** -> `export/video-instagram.mp4` (the TechHub end slide, from the `end_slide_*` settings;
   also copied to `video.mp4` for the studio's player) + `cover.png` (TechHub badge; design in section 7) + `caption-instagram.txt`.
2. **YouTube Short** -> `export/video-youtube-short.mp4`:
   - end slide narrated (same voice, 0.55 s pauses): "If you want tech to make sense to you," / "Like." / "Share." /
     "And subscribe to Tech with Laiba." On screen, line by line as spoken: "If you want tech" / "to make sense to
     you" / "Like" / "Share" / "Subscribe" / "Tech with Laiba" (`youtube_end_slide_*` settings);
   - "Laiba" is pronounced LAI-bah (pronunciation table: "Lye-bah");
   - 9:16, 1080x1920, under 3 minutes; end-slide text inside `youtube_safe_area` (clear of the right-side buttons
     and the bottom title area);
   - `thumbnail-youtube.png` with "Tech with Laiba" branding instead of the TechHub badge (section 7);
   - `youtube.txt`: title under 70 characters, description, sources, disclaimers, 3-5 hashtags including #Shorts.
     A brief may set `youtube_title`, `youtube_description`, `caption_instagram`, `disclaimers`, `hashtags`.

Length of a short story video (owner, 2026-12-31): clarity beats brevity. About 65-75 s of narration plus the end
slide is fine for Shorts and Reels; do not compress or cut a script to get under a minute.

Both videos must pass all final checks (narrated end slide, under 80 MB, ...); the YouTube Short's checks are listed
with the prefix "YouTube Short:" in the final gate.

## 5. QA pass before every gate (standing rule from the channel owner)

Applies to this and every future video. Before every gate, do a full proofread and visual QA pass yourself and fix
everything you find:

- **Visual:** sample stills every 0.5 s across the whole video and check for:
  - empty or half-empty panels or boxes;
  - text touching or overlapping graphics (keep at least 60 px);
  - cut-off or clipped text;
  - elements outside the safe zones (Instagram and YouTube);
  - the presenter's hands, cap or pointer overlapping text;
  - the pointer missing its target;
  - misaligned or uneven boxes;
  - inconsistent sizes between pairs;
  - the wrong HUD chip highlighted;
  - frames where nothing moves for over 1 s.
- **Text:** proofread every on-screen word, label, caption, cover, thumbnail, youtube.txt and caption file:
  spelling, grammar, consistent capitalisation ("Kubernetes", "API gateway"), missing "a/an", punctuation, and the
  same wording as the narration.
- **Audio:** every spoken line matches the script, pronunciations are correct (play them back), no clipped words,
  and the music stays under the voice.
- **Sync:** anchor every visual cue to the CURRENT, MEASURED word timings of the latest narration (never to times
  copied from an older narration, never to estimates). `tts.narrate_scene` measures every word's real start by
  default (`exposit/align.py`: faster-whisper, one sentence at a time); the sync check fails a cue whose word was not
  measured. Cues to anchor: label slams, kinetic text, the presenter's poses and pointing, diagram actions (fade,
  split, restart, scale-out, door, stopwatch, counters), highlighter strokes, sound effects, and the frame cues inside
  Blender shots. Write cues as word anchors (`{"word", "offset", "occurrence"}`), not fixed seconds.
  - Each action starts ON its spoken word: from 0.10 s before to 0.05 s after the word starts. Poses and pointing may
    lead by 0.10 s (at most 0.15 s), so the presenter is already pointing when the word lands. A label slam lands on the term's
    own word ("container"), not on "This is".
  - Only scene structure may use fixed times (transitions, a hook element already built on frame 1, music); mark
    them as exempt with the reason.
  - J-cut: the voice may start at most 0.15 s before its picture is clear (incoming transitions included); music
    section changes lead the cut by 0.15 s.
  - Run a sync check (e.g. `docs/plans/wtd-devops-1/sync_check.py`, called by `qa.py`) that prints, for every cue,
    the word, its time and the action's time, and FAILS on anything outside the rule. Put the full table in
    `qa-report.md`.
- List every problem found and how it was fixed in `docs/plans/<video>/qa-report.md`.
- Commit and push after EVERY fix (small commits, clear messages, "pending review"), not just at the end.
- Then show the owner the stills sheet, the preview and the QA report.

## 6. Pro defaults (pro upgrade, 2026-12; docs/research/pro-upgrade-report.md, docs/research/progress.md)

Every production uses these by default; do not turn them off without the owner's OK.
- **Voice:** `tts.narrate_scene` polishes every scene (`exposit/voice.py`). It runs the broadcast chain (high-pass,
  presence EQ, de-esser, compressor, limiter, -16 LUFS voice stem), adds room tone under the gaps, and uses breath gaps
  by punctuation (`gap="auto"`). The chain does not move sound in time, so measured word times stay valid.
  Chatterbox is pinned (retired upstream; every file carries the Perth watermark); Kokoro is the fallback.
- **Takes:** generate several Chatterbox takes per line (`voice_takes.make_takes`, one model load) and keep the
  best with `voice_takes.pick(takes, text, emotion, out=...)`. Never pick takes by ear alone; the scores are saved
  next to the audio (`<line>.takes.json`). For Byte's single reused "What's the difference?" take, use emotion "curious".
- **Lip-flap:** every talking character uses `render/lipsync.Mouth` (measured words + the audio loudness). Stick talks
  by default in paper-explainer scenes; give any new character (Byte) a `talk` Mouth too, built from its own lines only.
- **Motion:** new scene animation uses `render/motion2.py`. Entrances lag (`lagged`, about 0.2-0.4 lag ratio) with
  `ease_out_back` or `ease_out_cubic`. Emphasis is `indicate_wrap` / `circumscribe` / `flash` on the spoken word, and
  there is at least one camera move (`Camera`) per 20-30 s for long-form. Never use linear fades for key reveals.
  The land-time sync rule still applies: map pointer targets through `Camera.to_screen`.
- **Paths:** arrows and connectors draw on (`motion2.draw_on`); key titles are written on (`write_on` + `text_path`);
  when one thing becomes another (server -> pod, one box -> many), morph it (`morph`) instead of a cut.
- **Code on screen:** use `render/codeblock.py`, not screenshots or static text. Type it in (`cps` 30-50) timed to the
  narration (`typing_done` gives the end time for cues), focus the line being talked about, and show changes with
  `draw_morph`, never a hard cut.
- **Mix:** `sound.mix` masters to -14 LUFS / -1 dBTP (two-pass) and ducks the bed with FFmpeg sidechain; take
  intro / chapter sting / thinking / outro from `music_lib.cue` (cached), not new one-off synthesis; effects come
  from the Kenney CC0 packs (`music_lib.KENNEY`). Music stays >= 28 dB under the voice, effects >= 18 dB under.
- **Script gate:** run `script_lint.lint(lines, glossary)` before asking for script approval and put `report_md`
  in the script document. Errors block the gate. A waiver needs a written reason on the line (`waive`), and the
  independent reviewer must check every waiver.
- **Word timings:** measured by known-script CTC alignment (`align_ctc`, the default in `narrate_scene`), which is
  about 3x more accurate than faster-whisper on our narration (docs/research/aligner-bench.md). For a whole
  production use `align_ctc.measure_many` (one model load). Check `timing["alignment"]["engine"]`; if it fell back to
  whisper, say so at the gate.
- **Final QC:** before the export gate, run `qc_final.run(mp4, expect, thumbnails=[...], long_form=...)` as well as
  `compose.checks` and the e2e sync check, and put `report_md` in qa-report.md. Error-level failures block the gate;
  explain any warning (for example CAMBI banding: add dither/grain to large gradients).
- **Independent review:** the reviewer runs `review_tools.coverage` and `verify_quotes` (snapshots are cached in
  `data/sources/`). Fail any claim backed only by tier 3-4 sources, any quote not found on its page, and any unknown
  claim id; decide every "uncited factual line" (add a claim id, or mark the line `kind: story/opinion/joke`). Fill in
  `rubric` (1-5 for hook, clarity, pacing, interrupts, payoff, cta) with one concrete fix each, plus
  `quotes_checked` / `quotes_not_found`.
- **Chapters and timeline:** long-form exports carry MP4 chapters (`compose.add_chapters`), pass
  `compose.check_chapters`, and use the same times for the description (`compose.youtube_timestamps`). Every
  production also writes `<production>.otio` (`otio_export.write`) next to the export so the owner can edit it.

## 7. Thumbnails and covers (standing rule from the channel owner, 2026-12-28)

Applies to EVERY video: long-form thumbnails, Shorts covers and Instagram covers. The look is professional, realistic
tech: **realistic hardware, condensed font, no cartoon objects/outlines.** Follow principles only; never copy another
creator's layout or branding, and use no company logos and no real faces.

- Objects are realistic hardware and UI with PBR materials: a glass browser window with a real chat UI (APP), an AI
  processor on a circuit board with heatsink fins and a glowing orange core, etched "AI" only (AGENT, the hero: biggest
  and brightest), rack servers with a terminal/API panel (TOOLS), a metal database cylinder with documents (DATA).
  No toy shapes, clip art or plastic.
- Cycles lighting: orange key, blue rim, glossy dark floor, subtle depth of field, bloom, soft haze.
- Straight glowing orange arrows left to right (APP -> AGENT -> TOOLS; top to bottom on 9:16), a thin blue line
  AGENT -> DATA.
- Headline of 1-3 words in Anton (condensed heavy, ALL CAPS): white plus one orange-amber gradient word, thin dark edge,
  outer glow, slight bevel. No thick outline. It must read when the image is 160 px wide.
- Labels: condensed white ALL CAPS, one word, small, light shadow only, no stroke.
- Branding follows the target, never the brief: Instagram covers (`cover.png`) keep the **TechHub** badge; only YouTube
  thumbnails (long-form and Shorts) use the small **"Tech with Laiba"** mark. Never bottom-right (YouTube draws the
  duration there). In the tool: `spec["target"]` = `"instagram"` or `"youtube"` (default).
- 1280x720 PNG under 2 MB (long-form); 1080x1920 cover for Shorts and Reels.
- QC: `qc_final.thumbnail_click` (size, readable and contrasted at 160 px, bottom-right clear, no text on text, headline
  clear of the objects) must pass. Then LOOK at the image at full size and at 160 px (`thumbs.preview_sheet`): passing
  checks does not make it professional.

Tooling: `exposit/render/thumbs.py` (one 144-sample Cycles frame from `thumb_scene.py`, text in PIL; a few minutes on 2
CPUs). Object kinds: app, agent (required), tools, data. Variants: front, angled. These objects show an AI-agent system:
**a video on another subject needs its own hardware modelled in `thumb_scene.py` first**. Set the production's design in
its brief BEFORE the export:

```json
"thumbnail": {"words": [["AI", "white"], ["AGENTS", "orange"]], "variant": "front",
  "objects": [{"kind": "app", "label": "APP"}, {"kind": "agent", "label": "AGENT"}, {"kind": "tools", "label": "TOOLS"}],
  "chat": [["user", "Where is my order?"], ["agent", "It arrives Friday."]], "terminal": ["POST /tools/get_order", "200 OK"]}
```

`director.write_cover` uses it for `cover.png` and `thumbnail-youtube.png`, runs the QC and adds the result to the final
checks. Without `brief.thumbnail`, without Blender or when the render fails, the plain template cover is written and the
final check says the rule is not met. Long-form productions keep their variants in `docs/plans/<video>/thumbnails.json`
(example: `docs/plans/ai-agents-long/`).
