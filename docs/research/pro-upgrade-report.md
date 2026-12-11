# Exposit Studio pro upgrade: Phase 1 research report (pending approval)

Date: 2026-12-11. Brief: `prompts/studio-upgrade-research.md`. **Nothing was installed or downloaded for this report.**

How the facts were checked:
- **Repo data:** stars, licence, last push and archived flag come from the public GitHub API (`api.github.com/repos/...`)
  on 2026-12-11.
- **Behaviour and licences:** from each project's own README, docs or licence file, read on the same day. Quotes are
  verbatim.
- **Local capability checks:** run against our own environment (FFmpeg filters, skia-python, the installed packages).

## What changes the plan (read first)

1. **Chatterbox is retired.** The README says: "As of August 2026, Chatterbox is retired research and is no longer
   maintained." It still works, and it is MIT.
   - It also documents a lighter model, Chatterbox Nano (110M), that "Runs on CPU (3x realtime on 8 cores)".
   - Every file it generates carries Resemble AI's Perth watermark.
   - Proposal: keep Chatterbox, pin the version, keep Kokoro as the fallback, and run a Nano trial in Phase 2. Don't
     build anything that depends on a Chatterbox upgrade.
2. **The torchaudio MMS forced aligner is out.**
   - Its weights are "under CC-BY-NC 4.0 License" (torchaudio MMS_FA docs), which your licence rule forbids.
   - The torchaudio forced-alignment APIs "were deprecated in 2.8 and have been removed in 2.9".
3. **stable-ts is archived**: "archived by the owner on May 30, 2026 ... Development on this repository is indefinitely
   paused". It's not a safe dependency. Its technique (align KNOWN text to the audio) is worth re-implementing.
4. **motioncanvas.io no longer hosts Motion Canvas.** The docs URL now serves an unrelated agency site, so the domain
   can't be trusted for links. The technique was read from the GitHub source instead: `packages/2d/src/lib/code/diff.ts`
   runs a patience diff on the code, and kept tokens move, deleted ones fade out, inserted ones fade in.
5. **Much of this already exists in our build. No install is needed for:**
   - FFmpeg filters: `libvmaf` (it accepts the `cambi` feature), `ebur128`, `loudnorm`, `deesser`, `sidechaincompress`,
     `alimiter`, `afftdn`, `scdet`, `signalstats`, `blackdetect`, `freezedetect`, `silencedetect`;
   - Pygments 2.21 (BSD-2), already installed;
   - torch and torchaudio 2.6 (CPU), already in `.venv-tts`. Version 2.6 still has `forced_align`.
6. **Skottie (Lottie) is not in our skia-python 144 build.** There's no light MIT/BSD Python Lottie player:
   - rlottie is mostly MIT but has mixed-licence parts;
   - dotlottie-rs is a Rust library.
   - Recommendation: skip Lottie and draw icon animations in skia, as we already do.

What the studio does now (the baseline):
- **Audio:**
  - sound effects are synthesised in code (`sound.py`);
  - the score is side-chain ducked under the voice in numpy;
  - export uses `loudnorm=I=-16:TP=-1.5` (`compose.py`, line 40);
  - the generated-score path masters to -14 LUFS.
- **QC:** blackdetect, freezedetect and silencedetect already run (`compose.py`, line 105).
- **Code scenes:** `render/ide.py` has an editor with its own tokenizer and line highlight. It has no typing and no diff
  morph.
- **Sync:** the land-time sync checks (`land.py`, `e2e_sync.py`, from wtd-devops-1).

---

## 1. Script writer

| Tool / source | Licence | Stars, last push | What we learn | How we add it | RAM | Effort | Install |
|---|---|---|---|---|---|---|---|
| YouTube Help, "key moments for audience retention" (support.google.com/youtube/answer/9314415) | n/a (docs) | - | "Intro tells you what percentage of your audience still watched ... after the first 30 seconds"; "Dips mean that viewers are abandoning or skipping"; "consider introducing the compelling content earlier" | Linter rules: the hook (the question or promise) inside 5 s; the payoff promise inside 30 s; no 30 s stretch without a new visual beat or interrupt | 0 | in the linter | no |
| textstat/textstat | MIT | 1,396 stars, 2026-10-26 | `flesch_kincaid_grade`, `gunning_fog`, `difficult_words`, `syllable_count`, `reading_time` | `exposit/lint/script_lint.py`: grade 7-9 per explanation line, flag lines over 20 words, list hard words | ~5 MB, pure Python | 1 h | yes (small pip, after approval). Or re-implement Flesch-Kincaid (about 40 lines), which needs no install |
| languagetool-org/languagetool | LGPL-2.1 | 15,352 stars, 2026-12-11 | Grammar and style, through a local HTTP server: `java -cp languagetool-server.jar org.languagetool.server.HTTPServer --port 8081`; local only unless `--public`; "on Windows, fastText is not available" | Run it on demand as a separate process (LGPL, never linked) for the script, captions, SRT and description; stop it afterwards | Java plus ~1 GB in practice (memory isn't stated in the docs; measure it) | 3 h | yes: Java and a ~250 MB download, after approval |
| Our own rules (new) | ours | - | - | Pattern-interrupt spacing (from the script's on-screen notes: every 20-30 s); an open loop at each chapter end; passive voice (a regex for "be" + past participle); jargon before its definition (a term list with a first-use check); the share of "you"; the CTA only after the first payoff | 0 | 4 h | no |

## 2. Independent reviewer

| Addition | What | How | RAM | Effort | Install |
|---|---|---|---|---|---|
| Source tiers | Tier 1: official docs, RFCs, standards, papers. Tier 2: vendor blogs and engineering posts. Tier 3: news. Tier 4: forums. | A `tier` field on every source in `sources.md` / research.json. The reviewer fails any claim backed only by tier 3-4. | 0 | 1 h | no |
| Claim coverage report | Every spoken factual sentence -> claim -> quote + URL; it lists uncited sentences and claims with no quote | `exposit/review/coverage.py`, built from lines.py plus sources.md; a table in the review task | 0 | 2 h | no |
| Cached source snapshots | Re-reviews are fast and see the page as it was | Save each page's fetched text plus a hash in `data/sources/<sha>.txt`, keyed by URL, with the date; the reviewer checks the quotes against the snapshot | small disk | 2 h | no |
| Engagement rubric 1-5 | Hook, clarity, pacing, interrupts, payoff, CTA | Added to the reviewer's output schema (scores, with one fix each); doesn't gate | 0 | 1 h | no |

## 3. Voice actor

| Tool | Licence | Stars, last push | What we learn | How we add it | RAM | Effort | Install |
|---|---|---|---|---|---|---|---|
| resemble-ai/chatterbox (we use it) | MIT | 28,669 stars, 2026-11-04; **retired** | "lowering cfg_weight to around 0.3 can improve pacing" (fast references); expressive: "cfg_weight ~0.3 ... exaggeration ~0.7"; "Higher exaggeration tends to speed up speech"; defaults 0.5/0.5. Long-text chunking and seeds aren't documented. | Per-emotion presets (we have them), keeping exaggeration at 0.7 or below for curious lines so they don't rush; always one sentence per call (what we already do); a fixed seed per take | as now (~3 GB while running) | 1 h | no |
| Chatterbox Nano (110M) | MIT | same repo | "Runs on CPU (3x realtime on 8 cores)" | A trial: quality vs speed on our 3+3 test lines | lower | 1 h | the model download, after approval |
| QwenLM/Qwen3-TTS | Apache-2.0 (code and weights) | 15,036 stars, 2026-03-17 | 0.6B / 1.7B models; the examples use CUDA; no CPU guidance | Ideas only: instruction-style emotion prompts. Too heavy for CPU here. | 2B params | - | no |
| canopyai/Orpheus-TTS | Apache-2.0 (code; the HF card says apache-2.0) | 6,430 stars, 2025-12-05 | Built "on the Llama-3b backbone"; gated on HF; "4B params" | Ideas only: inline emotion tags in the script (`<laugh>`, `<sigh>`) map onto our emotion field. Too heavy, and the Llama-based weights need a licence check. | ~4B | - | no |
| Multi-take best-take selection (ours) | ours | - | Last production: s1's question had a tail artefact ("different. 7"), and "Kubernetes" / "latency" were misread. We found them by transcribing every line. | `exposit/voice/takes.py`: N takes per line. Score = ASR word errors vs the script (faster-whisper, already installed) + a pitch-contour check (a rise for curious lines, from the pyin method we used) + an artefact check (any speech after the last scripted word; clipping; silences over 0.6 s inside a line) + a length outlier check. Keep the best; log the scores. | ~0 extra (models already loaded) | 4 h | no |
| Broadcast voice chain (ours, FFmpeg) | FFmpeg filters | - | `highpass=f=80`, a presence boost (`equalizer=f=3500:t=q:w=1.2:g=2`), `deesser`, `acompressor=threshold=-18dB:ratio=3:attack=10:release=120`, `alimiter`, then two-pass `loudnorm` to -14 LUFS / -1 dBTP | `exposit/voice/chain.py`, applied to every narration line before the mix | ~0 | 2 h | no |
| Room tone + breath gaps (ours) | ours | - | Pure digital silence between lines sounds cut and pasted | A constant low room-tone bed (filtered noise at about -60 dBFS) under the narration; gaps by punctuation (comma 0.15 s, full stop 0.30 s, ? 0.35 s, paragraph 0.6 s) instead of one fixed gap | 0 | 1 h | no |
| One pronunciation table | ours | - | `tts.PRONUNCIATION` respells words for Kokoro (for example "API" -> "eh P I"); Chatterbox read most raw text correctly, but not all of it | Split into `pron.yaml`, with a shared entry plus per-engine overrides (kokoro / chatterbox); the ASR check flags mispronounced terms automatically | 0 | 2 h | no |

## 4. Timing assistant

| Tool | Licence | Stars, last push | Notes | Verdict |
|---|---|---|---|---|
| faster-whisper base.en (current) | MIT | 27,436 stars, 2026-11-25 | Transcribes each sentence, then matches the words to the script. Last production: 254/254 words measured after one regeneration. | Keep as the fallback |
| m-bain/whisperX | BSD-2-Clause | 26,682 stars, 2026-11-21 | "Accurate word-level timestamps using wav2vec2 alignment"; runs on CPU with `--compute_type int8 --device cpu`; Hugging Face tokens are only needed for diarization. It pulls in a large dependency set. | Re-implement its alignment step only (below), not the package |
| jianfch/stable-ts | MIT | 2,291 stars; **archived 2026-05-30** | `align()` aligns known text to audio | Technique only |
| torchaudio MMS_FA | weights **CC-BY-NC 4.0** | - | Forbidden by the licence rule; the API was removed in torchaudio 2.9 | Rejected |
| **Proposed: CTC forced alignment of the known script** (ours) | torchaudio 2.6 (BSD-2, already in `.venv-tts`) + an English wav2vec2 CTC model (WAV2VEC2_ASR_BASE_960H, from fairseq; **the weight licence must be confirmed before download**) | - | The way WhisperX and stable-ts do it: the model gives frame probabilities, and the Viterbi path is forced through OUR script's characters. No recognition errors are possible, and timing resolution is 20 ms. | `exposit/align_ctc.py`, run in `.venv-tts`; keep faster-whisper as the fallback. Accuracy will be measured in Phase 2 against hand-marked word starts on 20 lines of our narration (current method vs CTC). **It wasn't measured in Phase 1 because that needs a ~360 MB model download.** |

## 5. 2D animator (our skia renderer)

| Source | Licence | Stars, last push | Technique | Our primitive (skia, in `render/motion2.py`) | RAM | Effort |
|---|---|---|---|---|---|---|
| ManimCommunity/manim | MIT | 43,898 stars, 2026-12-07 | Rate functions (from the docs page: smooth, there_and_back, rush_into/rush_from, running_start, ease_*_back/elastic/bounce, lingering, wiggle ...); indications: Indicate (resize and recolour), Circumscribe (draws a line around), Flash, FocusOn, ShowPassingFlash, Wiggle, ApplyWave; LaggedStart; Write/Create (path draw-on); Transform/ReplacementTransform | An easing library (all of Manim's names, as plain functions); `indicate()`, `circumscribe()`, `flash()`, `focus_on()`, `passing_flash()` on any rect or path; `lagged(items, lag=0.1)`; `draw_on(path, k)` with skia `PathMeasure` segments; `morph(pathA, pathB, k)` by resampling both outlines to N points and lerping | 0 | 8 h |
| motion-canvas/motion-canvas | MIT | 20,897 stars, 2026-07-02 | Generator timelines; signals; the Code component: a patience diff between versions (diff.ts); kept tokens move, deletions fade, insertions fade in; line selection dims the rest | `code_block()`: Pygments tokens (already installed) -> skia text; typing at N characters/s; a line-focus dim; `code_morph(a, b, k)` using `difflib.SequenceMatcher` on tokens (the same idea as patience diff); YAML/Dockerfile/bash styles in our editor theme | 0 | 6 h |
| midrender/revideo (was redotvideo) | MIT | 4,275 stars, 2026-07-15 | A Motion Canvas fork for rendering in code | Same ideas as above | - | - |
| heygen-com/hyperframes | Apache-2.0 | 98,663 stars, 2026-12-11 | "turning HTML, CSS, JavaScript, media and seekable animations into deterministic MP4 videos"; Node 22 plus FFmpeg | Ideas only: deterministic seekable timelines, which we already have (time-based draw). Node + Chromium is too heavy here. | - | - |
| juliangarnier/anime | MIT | 75,653 stars, 2026-12-08 | Timeline offsets ('-=200'), stagger with from-center/grid, spring() parameters (mass, stiffness, damping) | `stagger(i, n, from="center")`; a physical `spring_mass(t, m, k, c)` in place of the fixed-overshoot spring | 0 | 2 h |
| Camera rig (ours) | - | - | Manim's frame moves, Motion Canvas's camera | `Camera(keys=[(t, x, y, zoom, rot, ease)])`, applied to the stage layer; the 2.5D parallax factor per layer; push-in on a word cue (land-time aware) | 0 | 4 h |
| DanielSWolf/rhubarb-lip-sync | MIT (its third-party parts are listed) | 2,869 stars, 2026-12-07 | Phoneme-based mouth shapes (A-H, X) from audio | **Re-implement simply:** mouth open/closed from the measured word times + the line's audio amplitude (RMS envelope), with 4 shapes (closed, small, open, wide) and vowel words leaning open. No CLI is needed. For Stick and Byte. | 0 | 4 h |
| Lottie | rlottie: mostly MIT with mixed parts; dotlottie-rs: MIT (Rust) | - | - | **Skip.** No light Python player; skia-python 144 has no Skottie | - | - |

## 6. Music and sound effects

| Tool | Licence | Stars, last push | Notes | How | RAM | Effort | Install |
|---|---|---|---|---|---|---|---|
| ACE-Music/ACE-Step-1.5 (was ace-step) | MIT (code; the README doesn't state the weight licence) | 15,782 stars, 2026-11-08 | "CUDA GPU recommended (also supports MPS / ROCm / Intel XPU / CPU)"; "less than 4GB of VRAM"; speed is only given for GPUs (A100 / RTX 3090); CPU speed and RAM aren't stated | **A trial only, after approval:** one 30 s cue on CPU, measuring time and peak RAM, and checking the weight licence on HF first. If it takes over ~20 min per cue or more than 5 GB, keep our generated score. | unknown (≥4 GB likely) | 2 h trial | download after approval |
| Kenney audio packs | CC0 ("all game assets on the asset pages are public domain licensed (CC0)"; "Attribution is not required") | - | UI clicks, pops, whooshes and impacts that sound real | Download 2-3 packs after approval; a curated `assets/sfx/` folder, with its licence in LICENSES.md; tagged in `sfx.json` | disk ~20 MB | 2 h | download after approval |
| Music library (ours) | ours | - | Beds generated once: intro, chapter sting, thinking, outro; each tagged with mood and BPM, and cached | `exposit/render/music_lib.py`: renders and caches; the score assembles from the library | 0 | 3 h | no |
| Proper ducking + -14 LUFS | FFmpeg | - | We duck in numpy; export uses -16 LUFS | Use `sidechaincompress` (threshold -30 dB, ratio 6, attack 20, release 300) for the voice -> music key, and two-pass `loudnorm=I=-14:TP=-1:LRA=11` for YouTube | 0 | 2 h | no |

## 7. Video editor

| Tool | Licence | Stars, last push | Technique | How we add it | Effort | Install |
|---|---|---|---|---|---|---|
| AcademySoftwareFoundation/OpenTimelineIO | Apache-2.0 | 2,152 stars, 2026-12-09 | An interchange timeline, readable by Kdenlive and Resolve | **Write the .otio JSON ourselves** (a documented schema: Timeline > Stack > Track > Clip with source_range); one video track per scene clip, plus audio tracks (voice, music, SFX); markers at chapters | 3 h | no (or the pip wheel if the hand-written file has problems) |
| Chapter markers | FFmpeg | - | An `FFMETADATA1` file with `[CHAPTER]` blocks -> `-map_metadata` | In `compose.py` for long-form; the same cut points feed the youtube-long.txt timestamps | 1 h | no |
| Breakthrough/PySceneDetect | BSD-3-Clause | 5,813 stars, 2026-12-05 | Content-aware cut detection | **Use FFmpeg `scdet`** (already in our build) for the pacing report: average shot length, longest stretch with no cut and no motion (`freezedetect`) | 2 h | no |
| WyattBlue/auto-editor | Unlicense | 6,395 stars, 2026-12-08 | Silence and pace trimming | Not needed (we generate the audio); its idea feeds the breath-gap rule | - | no |
| Zulko/moviepy; mifi/editly | MIT; MIT | 15,300 stars, 2026-08-26; 5,677 stars, 2025-05-12 | Declarative clip specs, transitions | We already compose with FFmpeg concat; nothing to add | - | no |

## 8. Quality checker

| Tool | Licence | Stars, last push | Check | How | Effort | Install |
|---|---|---|---|---|---|---|
| Netflix/vmaf (CAMBI is part of libvmaf) | BSD-2-Clause-Patent | 5,688 stars, 2026-12-01 | VMAF of the export vs a lossless master; CAMBI banding (paper gradients) | Our FFmpeg has `libvmaf`, and it accepted `feature=name=cambi` (its score output still has to be confirmed in Phase 2). Render a lossless master of 3 sample windows, not the whole video, to save time and disk. | 3 h | no |
| bavc/qctools | licence file is License.html (GPL family; not verified) | 393 stars, 2026-12-07 | signalstats and ebur128 graphs | Ideas only; use FFmpeg `signalstats` (broadcast range, YMIN/YMAX) and `ebur128=peak=true` directly | 1 h | no |
| slhck/ffmpeg-quality-metrics | MIT | 571 stars, 2026-12-08 | A wrapper around the same filters | Not needed | - | no |
| Our checks (new) | ours | - | e2e sync (exists); long-form safe zones (end-screen area in the last 20 s; key text above the bottom 12%); a thumbnail legibility test (downscale to 168x94, then text contrast ≥ 4.5:1 and OCR-free edge density on the text box); a YouTube spec check (codec, 1080p, 30 fps, audio 48 kHz AAC, under 1 GB); a LanguageTool proofread (if approved) | `exposit/qc/final.py` | 4 h | no |

## 9. Claude Code skills

| Source | Licence | Notes |
|---|---|---|
| anthropics/skills | "Many skills in this repo are open source (Apache 2.0)"; no root LICENSE file; "for demonstration and educational purposes" | Pattern: one folder per skill with `SKILL.md`; frontmatter needs only `name` and `description` ("what the skill does and when to use it") |
| remotion-dev/skills | no licence stated | Best-practice rules for Remotion code (timing, captions, render). Ideas only: short, imperative rule lists per task. |

Proposed project-local skills, **written by us** in `.claude/skills/` (no install):
- **youtube-script**: the retention structure, emotions, claim ids, and the script linter gate;
- **independent-review**: source tiers, the coverage report, the rubric, and the snapshot check;
- **scene-animation**: the land-time rule, the primitives list, and the camera rig;
- **audio-mix**: the voice chain, takes, ducking, -14 LUFS;
- **final-qc**: every final check, in order, with the commands.

Effort: 3 h.

---

## Prioritised plan: Top 10 by visible impact per hour

| # | Upgrade | Viewer-visible impact | Effort | RAM | Install / download |
|---|---|---|---|---|---|
| 1 | **Broadcast voice chain + room tone + punctuation breath gaps** (FFmpeg filters, ours) | Every second of narration sounds produced, not pasted together | 3 h | 0 | none |
| 2 | **Lip-flap for Stick and Byte** from the measured word times + the audio envelope (rhubarb's idea, our code) | Characters visibly speak; essential for teacher/student dialogue | 4 h | 0 | none |
| 3 | **Automatic multi-take best-take selection** (ASR errors + pitch contour + artefact and length checks) | No more artefacts or misread words slipping through; picks the best question rise automatically | 4 h | 0 | none |
| 4 | **Camera rig + the Manim easing set + indicate/circumscribe/flash/lagged-start** | Pro motion language on every scene: push-ins, reveals, emphasis | 6 h | 0 | none |
| 5 | **Code block: typing, line focus, token diff morph** (Pygments already installed + difflib) | DevOps YAML, Dockerfiles and kubectl look like the pro channels | 6 h | 0 | none |
| 6 | **Music to -14 LUFS with FFmpeg sidechain ducking + a cached music library** (intro / sting / thinking / outro) | A louder, cleaner YouTube master; chapter stings | 5 h | 0 | none |
| 7 | **Script linter gate** (readability, hook ≤5 s, interrupts every 20-30 s, open loops, jargon-before-definition, "you" focus, CTA placement) | Better retention before any rendering starts | 5 h | 0 | textstat (small pip), or our own formula |
| 8 | **Final QC suite**: EBU R128 + true peak, CAMBI banding, VMAF vs master (sample windows), safe zones, thumbnail legibility, YouTube spec | Catches banding, loudness and end-screen problems before upload | 6 h | low | none |
| 9 | **Reviewer upgrade**: source tiers, a claim coverage report, cached source snapshots, a 1-5 engagement rubric | Faster, stricter reviews; zero unsourced lines | 4 h | 0 | none |
| 10 | **CC0 SFX pack (Kenney) + chapter markers + OTIO timeline export** | Real-sounding effects; chapters in the file; you can hand-tweak in Kdenlive or Resolve | 5 h | 0 | ~20 MB CC0 download (approval) |

Next in line, not in the Top 10:
- CTC forced alignment of the known script (5 h + a ~360 MB model download; the accuracy measurement comes first);
- path draw-on + shape/text morph (8 h);
- the 5 project skills (3 h);
- LanguageTool (Java, ~1 GB RAM while running);
- an ACE-Step 1.5 CPU trial;
- a Chatterbox Nano trial.

Rejected:
- torchaudio MMS_FA (weights CC-BY-NC);
- Lottie (no light player);
- Qwen3-TTS and Orpheus (too heavy for CPU; ideas only);
- Remotion (not open source; ideas only).

Phase 2 rules, once approved: one upgrade per commit, with tests; AGENTS.md and the role docs updated; a before/after clip in `docs/research/demos/`; every new tool recorded in `exposit/assets/LICENSES.md` and `docs/FEATURE-STATUS.md`.
