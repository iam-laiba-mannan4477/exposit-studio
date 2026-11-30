# "How do you ship a 212 GB game to millions at midnight?" (2026-11-27)

Produced as **pbefe34368b** (midnight-launch, 9:16, 1080p, am_michael 1.1, captions off, music off, narrated end slide).
Plan and files: `gta-launch/`. Public facts only; techniques framed as how a launch like this works; no game art or logos.

- Facts checked 2026-11-27 (sources.md): up to 212 GB (Rockstar); preloads from 10 Nov (Rockstar Newswire); rolling
  midnight unlock from New Zealand (Rockstar Support); 32.5 M pre-release units (Take-Two 8-K); Comcast's 48-hour record
  (Newsweek quoting Comcast); patch ~1.07 GB on PS5; PSN status-page outages on 18 Nov (no cause given); PS5 licence
  and offline play (PlayStation Support). "About 15 waves" and the Xbox patch size could not be verified and were dropped.
- 65.7 s + 8.2 s narrated end slide; target 66 s. All 11 final checks pass.
- Blender shots rendered by the studio at 720x1280: S3 network3d 67 s / 1.9 GB, S5 globe3d 133 s / 2.3 GB.
- Known: the S5 midnight band renders as solid orange (emission ignores the band's transparency), hiding the land under it.
- The strategy gate holds on "two to six motion effects": this video uses one (dev_scene) plus two blender3d shots.
- S4 was re-rendered in a one-off process (the studio had the old scene code loaded) to fix near-empty frames.

## Polish pass (2026-11-30)

Re-rendered at 1080p by the studio (rebuild job j8b1d385012); all 11 final checks pass; chip-sync tests pass on the
rendered S5 shot (tests/test_midnight.py). Cover regenerated from the globe at 3.3 s (cover_t), without the HUD.

- Mission HUD on every scene (render/hud.py): steps "1 Preload early", "2 Stagger the spike", "3 Ship deltas" and a red
  "The catch" marker at S7; control-room corner brackets; data handoff dots S5 -> S6 -> S7.
- S5 rebuilt (blender3d globe3d + params.midnight, overlay in render/midnight.py): Blender renders only the self-lit
  Earth (Blue Marble day, Black Marble night lights; sun 22 deg toward the camera so the dawn side shows); skia draws
  the thin midnight line, its <= 15 % screen wash, the teal atmosphere, city pulses and download arcs, one region chip
  synced to the evaluated rotation (Australia & Japan merged), UTC from the line's longitude, and the traffic graph.
  Rendered once at 720x1280: 185 s, peak 1.6 GB.
- S3 replaced by a 2D flat-map CDN scene (ml_cdn): origin -> five edges, players pull from their nearest edge.
- Every 2D scene upgraded (render/launch.py): rolling counters, callouts with leader lines on the spoken word, cause
  -> effect motion, pushes on key words. Sound: generated counter ticks, rising tone, unlock chimes; every effect
  stays >= 18 dB under the voice peak (sound.FX_BELOW_VOICE_DB, applies to every production's next export).
- Scripts: gate.py (stills), preview_polish.py (540p preview with mix), sync_board.py, render_s5.py.
