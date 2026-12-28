# ai-agents-long: QA report, G3 preview (cold open + chapters 1-2)

Preview: `docs/plans/ai-agents-long/preview-g3.mp4` (1920x1080, 30 fps, 130.58 s). Stills: `stills/qa-stills-sheet.png`.
Audio: voice from the approved G2 lines (broadcast chain), calm bed 30 dB under the voice, effects peak 19 dB under the voice peak,
master -13.9 LUFS / -2.1 dBTP.

## Problems found and how each was fixed
| # | Problem | Fix |
|---|---|---|
| 1 | `render/codeblock.py` needs `pygments`; the Docker image did not have it | added to requirements.txt and requirements.lock; installed in the running container (a rebuild keeps it) |
| 2 | `voice.polish` fails by one sample on a long track (room-tone length) | `audio_mix.py` calls `voice.chain` and adds the room tone itself; the library bug is not fixed here |
| 3 | First master measured -11.6 LUFS: the mono master was copied to two channels, which adds 3 LU | the stereo signal is mastered: -14.0 LUFS |
| 4 | The first export had no faststart | `-movflags +faststart` |
| 5 | The chat window overflowed (third reply and flag below the card) | tighter bubbles and spacing |
| 6 | After the montage collapse the Model box never came back, and the arrows vanished | visibility is now "latest in cue unless a later out cue has started" |
| 7 | The dimmed diagram showed through the loop, code, question, scorecard and desk overlays | the world is covered by a near-opaque layer under every overlay |
| 8 | Pro/con tags overlapped the boxes and stayed on screen into the gateway scene | tags sit beside the boxes and fade when the scorecard comes in |
| 9 | The chapter card overlapped the first words of the next scene | the card leaves 0.3 s earlier; the gap before a chapter is 2.0 s (the card holds about 1.5 s) |
| 10 | The montage's last camera frame cut off the Observability box | camera centre and zoom changed (0.80) |
| 11 | Stray dots after the collapse (zero-length arrows) | arrows with progress under 2% are not drawn |
| 12 | The first sync check only measured each cue's easing curve, which cannot fail | replaced by `calibrate.py`, which measures from pixels (the frames around each word at 480x270, with and without that cue; landed = half of the maximum difference). It found stamps about 0.2 s early, packets and draw-ons up to 0.3 s off; every cue was shifted (`calibration.json`). Now all 84 word cues land 24-25 ms before their word |
| 13 | Code 1 highlighted lines that were not typed yet (typing started on "code") | the panel opens as the loop closes; typing is fast through line 5 (110 chars/s), then 45 chars/s; the check asserts every focused line is typed before its focus lands |
| 14 | At about 71 s the frame was nearly black (the question card left before the equation arrived) | the card leaves on "model", as the first equation chip arrives |
| 15 | The gateway demo tags (DOWN, RATE LIMIT, SPEND) stayed on screen into the "catch" scene | they leave with the front-desk card |
| 16 | The last 1.5 s of the video were empty: `motion2.indicate` was used without restoring the canvas | `indicate_wrap` |

## Not fixed / to know
- **CAMBI banding and VMAF could not run**: the container's ffmpeg has no libvmaf. The QC row shows FAIL at warn level for that reason only. A build with libvmaf is needed to get the number at G4.
- The 3D agent-loop orbit at the end of chapter 1 is a **2D stand-in**, labelled on screen. The Blender shot is a G4 command for the owner.
- The aligner heard "EII" for "AI" in `cold_03`; this is a transcript issue only (the owner approved the audio).
- The centre box reads "Model" in chapters 1-2 and "Agent" in the montage and at the end of chapter 8. Say if you want one word everywhere.

## Final QC: PASS

| Check | Result | Level | Value | Rule |
|---|---|---|---|---|
| spec | ok | error | `{"codec": "h264", "pix": "yuv420p", "size": "1920x1080", "fps": 30.0, "audio": "aac", "rate": 48000, "mb": 11.9, "faststart": true}` | h264 yuv420p 1920x1080 30 fps, AAC 48 kHz, faststart, < 2 GB |
| loudness | ok | error | `{"lufs": -14.0, "true_peak_db": -2.0}` | -15..-13 LUFS integrated, true peak <= -1.0 dBTP |
| banding | FAIL | warn | `{"cambi_mean": null, "windows": 0}` | CAMBI mean <= 5 (0 none, 24 severe) |
| levels | ok | warn | `{"frames": 65, "luma_out_worst": 0.0, "chroma_out_worst": 0.0}` | <= 1% of luma (16-235) and chroma (16-240) samples outside broadcast range on every sampled frame |


# Sync table (cold open, chapters 1-2 preview), measured from pixels

Rule (AGENTS.md section 5): an action lands (is half visible in its own pixels) from 0.10 s before to 0.05 s after its word starts.
Method: `calibrate.py` renders the frames around each cue at 480x270 with and without that cue; the land time is where the pixel difference reaches half of its maximum. Word times are measured (CTC).
**84 word-anchored cues, 0 outside the rule or not visible.**

| cue | line | word | word starts (s) | action lands (s) | diff (ms) | result |
|---|---|---|---|---|---|---|
| chat: agent refund 1 | cold_01 | refunds | 3.169 | 3.144 | -25 | ok |
| chat: agent refund 2 (duplicate) | cold_01 | refunds | 4.574 | 4.549 | -25 | ok |
| chat: DUPLICATE flag | cold_01 | again | 5.216 | 5.191 | -25 | ok |
| chat: phone number reply | cold_02 | shares | 6.643 | 6.618 | -25 | ok |
| chat: number blurred + flag | cold_02 | number | 7.713 | 7.688 | -25 | ok |
| chat dims | cold_03 | not | 8.776 | 8.751 | -25 | ok |
| stamp ENGINEERING PROBLEM | cold_03 | engineering | 11.203 | 11.178 | -25 | ok |
| chat leaves | cold_04 | Here's | 12.605 | 12.580 | -25 | ok |
| montage group 1: Here's | cold_04 | Here's | 12.605 | 12.580 | -25 | ok |
| montage group 2: companies | cold_04 | companies | 13.008 | 12.983 | -25 | ok |
| montage group 3: build | cold_04 | build | 13.450 | 13.425 | -25 | ok |
| montage group 4: limit | cold_04 | limit | 14.436 | 14.411 | -25 | ok |
| montage group 5: damage | cold_04 | damage | 15.240 | 15.215 | -25 | ok |
| montage: edges pulse (draw) | cold_05 | draw | 17.470 | 17.446 | -24 | ok |
| montage collapses to one box | cold_06 | first | 19.660 | 19.635 | -25 | ok |
| Model box indicated | cold_06 | agent | 20.609 | 20.584 | -25 | ok |
| Northwind written on | ch1_01 | Northwind | 24.457 | 24.432 | -25 | ok |
| FICTIONAL tag | ch1_01 | invented | 26.928 | 26.903 | -25 | ok |
| chatbot box | ch1_02 | chatbot | 28.674 | 28.649 | -25 | ok |
| chatbot: talk | ch1_02 | talk | 29.599 | 29.574 | -25 | ok |
| arrow in (ask) | ch1_02 | ask | 30.705 | 30.680 | -25 | ok |
| arrow out (answers) | ch1_02 | answers | 31.348 | 31.323 | -25 | ok |
| morph chatbot -> agent | ch1_03 | agent | 32.411 | 32.386 | -25 | ok |
| agent indicated (act) | ch1_03 | act | 33.073 | 33.048 | -25 | ok |
| chip MODEL | ch1_03 | model | 34.599 | 34.574 | -25 | ok |
| chip TOOLS | ch1_03 | tools | 35.262 | 35.237 | -25 | ok |
| loop ring draws | ch1_03 | loop | 36.146 | 36.121 | -25 | ok |
| agent shape -> Model box | ch1_04 | model | 36.988 | 36.963 | -25 | ok |
| Model box indicated (brain) | ch1_04 | brain | 39.182 | 39.157 | -25 | ok |
| Tools box + edge | ch1_05 | Tools | 39.924 | 39.899 | -25 | ok |
| Memory box + edge | ch1_05 | Memory | 42.352 | 42.327 | -25 | ok |
| loop overlay in | ch1_06 | loop | 45.322 | 45.297 | -25 | ok |
| loop: GOAL | ch1_06 | goal | 46.547 | 46.522 | -25 | ok |
| loop: THINK | ch1_06 | thinks | 47.411 | 47.386 | -25 | ok |
| loop: PICK A TOOL | ch1_06 | picks | 48.155 | 48.130 | -25 | ok |
| loop: ACT | ch1_07 | runs | 49.659 | 49.634 | -25 | ok |
| loop: OBSERVE | ch1_07 | reads | 50.843 | 50.818 | -25 | ok |
| loop: repeat arrow | ch1_07 | again | 53.070 | 53.045 | -25 | ok |
| loop: STOP | ch1_07 | done | 54.375 | 54.350 | -25 | ok |
| focus: short loop (for) | ch1_08 | short | 56.219 | 56.194 | -25 | ok |
| focus: hard limit (MAX_STEPS) | ch1_08 | hard | 57.122 | 57.097 | -25 | ok |
| focus: confused agent, spin forever | ch1_08 | confused | 58.226 | 58.201 | -25 | ok |
| focus: Ask the model | ch1_09 | Ask | 60.713 | 60.688 | -25 | ok |
| focus: if it wants a tool | ch1_09 | wants | 62.257 | 62.232 | -25 | ok |
| focus: run it | ch1_09 | run | 63.180 | 63.155 | -25 | ok |
| focus: save the result | ch1_09 | save | 63.822 | 63.797 | -25 | ok |
| focus: if not | ch1_09 | If | 65.106 | 65.081 | -25 | ok |
| focus: you're done | ch1_09 | done | 65.909 | 65.884 | -25 | ok |
| code caption | ch1_08 | short | 56.219 | 56.194 | -25 | ok |
| question card: smarter chatbot? | ch1_10 | smarter | 68.060 | 68.035 | -25 | ok |
| stamp MYTH | ch1_11 | Not | 69.598 | 69.573 | -25 | ok |
| question card out | ch1_11 | model | 71.283 | 71.258 | -25 | ok |
| equation: MODEL | ch1_11 | model | 71.283 | 71.258 | -25 | ok |
| equation: + TOOLS | ch1_11 | tools | 74.191 | 74.166 | -25 | ok |
| equation: + LOOP | ch1_11 | act | 74.933 | 74.908 | -25 | ok |
| equation: + MEMORY | ch1_11 | return | 75.514 | 75.489 | -25 | ok |
| HOSTED box | ch2_01 | hosted | 83.703 | 83.678 | -25 | ok |
| label API | ch2_01 | API | 84.788 | 84.763 | -25 | ok |
| packet: text out | ch2_02 | sends | 87.598 | 87.573 | -25 | ok |
| packet: provider runs | ch2_02 | runs | 89.226 | 89.201 | -25 | ok |
| SELF-HOSTED box (open-weight) | ch2_03 | open-weight | 91.072 | 91.047 | -25 | ok |
| files download chip | ch2_03 | files | 93.301 | 93.276 | -25 | ok |
| hosted: QUICK START | ch2_04 | quick | 95.529 | 95.504 | -25 | ok |
| hosted: DATA LEAVES | ch2_04 | data | 96.816 | 96.791 | -25 | ok |
| self-hosted: DATA STAYS | ch2_05 | keeps | 99.227 | 99.202 | -25 | ok |
| self-hosted: YOU RUN SERVERS | ch2_05 | servers | 101.337 | 101.312 | -25 | ok |
| scorecard in | ch2_06 | Compare | 102.239 | 102.214 | -25 | ok |
| scorecard: cost | ch2_06 | cost | 102.681 | 102.656 | -25 | ok |
| scorecard: speed | ch2_06 | speed | 103.323 | 103.298 | -25 | ok |
| scorecard: privacy | ch2_06 | privacy | 103.926 | 103.901 | -25 | ok |
| scorecard: control | ch2_06 | control | 104.729 | 104.704 | -25 | ok |
| scorecard: your own tasks | ch2_06 | tasks | 105.734 | 105.709 | -25 | ok |
| MODEL GATEWAY box | ch2_07 | gateway | 107.841 | 107.816 | -25 | ok |
| label ONE DOOR | ch2_07 | door | 109.447 | 109.422 | -25 | ok |
| easy question packet | ch2_08 | easy | 112.901 | 112.876 | -25 | ok |
| label CHEAPER MODEL | ch2_08 | cheaper | 114.006 | 113.981 | -25 | ok |
| hosted goes DOWN | ch2_09 | down | 115.551 | 115.526 | -25 | ok |
| fallback packet to self-hosted | ch2_09 | tries | 116.174 | 116.149 | -25 | ok |
| RATE LIMIT chip | ch2_09 | limits | 117.760 | 117.735 | -25 | ok |
| SPEND meter chip | ch2_09 | spend | 119.125 | 119.100 | -25 | ok |
| front desk card | ch2_10 | front | 120.429 | 120.404 | -25 | ok |
| desk: your app talks to the desk | ch2_10 | app | 121.653 | 121.628 | -25 | ok |
| desk: swap models | ch2_10 | swap | 123.219 | 123.194 | -25 | ok |
| Help pages box + ? | ch2_11 | help | 128.138 | 128.113 | -25 | ok |

## Code 1: every focused line is typed before its focus lands

| focus cue | code lines | typed by (s) | focus lands (s) | result |
|---|---|---|---|---|
| focus: short loop (for) | lines [5] | 55.94 | 56.19 | ok |
| focus: hard limit (MAX_STEPS) | lines [1, 5] | 55.94 | 57.10 | ok |
| focus: confused agent, spin forever | lines [5] | 55.94 | 58.20 | ok |
| focus: Ask the model | lines [6] | 57.00 | 60.69 | ok |
| focus: if it wants a tool | lines [8] | 58.56 | 62.23 | ok |
| focus: run it | lines [10] | 60.56 | 63.15 | ok |
| focus: save the result | lines [7, 11] | 61.65 | 63.80 | ok |
| focus: if not | lines [8, 9] | 59.58 | 65.08 | ok |
| focus: you're done | lines [9] | 59.58 | 65.88 | ok |

## Exempt: structure cues (64)

| cue | lands (s) | reason |
|---|---|---|
| chat window (on screen from frame 1) | 0.005 | hook element built on frame 1 |
| montage node mem (stagger 1 after group 1) | 12.813 | montage stagger inside a group anchored on a word |
| montage node vec (stagger 2 after group 1) | 12.923 | montage stagger inside a group anchored on a word |
| montage node docs (stagger 3 after group 1) | 13.033 | montage stagger inside a group anchored on a word |
| montage node orders (stagger 1 after group 2) | 13.273 | montage stagger inside a group anchored on a word |
| montage node refund (stagger 2 after group 2) | 13.383 | montage stagger inside a group anchored on a word |
| montage node capappr (stagger 3 after group 2) | 13.493 | montage stagger inside a group anchored on a word |
| montage node hosted (stagger 1 after group 3) | 13.717 | montage stagger inside a group anchored on a word |
| montage node selfh (stagger 2 after group 3) | 13.827 | montage stagger inside a group anchored on a word |
| montage node apigw (stagger 3 after group 3) | 13.937 | montage stagger inside a group anchored on a word |
| montage node users (stagger 4 after group 3) | 14.047 | montage stagger inside a group anchored on a word |
| montage node queue (stagger 5 after group 3) | 14.157 | montage stagger inside a group anchored on a word |
| montage node pg (stagger 6 after group 3) | 14.267 | montage stagger inside a group anchored on a word |
| montage node redis (stagger 7 after group 3) | 14.377 | montage stagger inside a group anchored on a word |
| montage node obj (stagger 8 after group 3) | 14.487 | montage stagger inside a group anchored on a word |
| montage node obs (stagger 1 after group 5) | 15.502 | montage stagger inside a group anchored on a word |
| montage edge users>apigw | 14.252 | montage: edge draws after its two nodes |
| montage edge apigw>agent | 14.142 | montage: edge draws after its two nodes |
| montage edge apigw>queue | 14.362 | montage: edge draws after its two nodes |
| montage edge queue>agent | 14.362 | montage: edge draws after its two nodes |
| montage edge agent>guard | 14.793 | montage: edge draws after its two nodes |
| montage edge guard>tools | 14.793 | montage: edge draws after its two nodes |
| montage edge tools>orders | 13.478 | montage: edge draws after its two nodes |
| montage edge tools>refund | 13.588 | montage: edge draws after its two nodes |
| montage edge refund>cap | 13.698 | montage: edge draws after its two nodes |
| montage edge agent>mgw | 13.812 | montage: edge draws after its two nodes |
| montage edge mgw>hosted | 13.922 | montage: edge draws after its two nodes |
| montage edge mgw>selfh | 14.032 | montage: edge draws after its two nodes |
| montage edge agent>mem | 13.018 | montage: edge draws after its two nodes |
| montage edge agent>vec | 13.128 | montage: edge draws after its two nodes |
| montage edge docs>vec | 13.238 | montage: edge draws after its two nodes |
| montage edge mem>pg | 14.472 | montage: edge draws after its two nodes |
| montage edge vec>redis | 14.582 | montage: edge draws after its two nodes |
| montage edge obj>docs | 14.692 | montage: edge draws after its two nodes |
| montage edge selfh>obs | 15.707 | montage: edge draws after its two nodes |
| montage edge evals>obs | 15.707 | montage: edge draws after its two nodes |
| chapter card 1 | 22.116 | chapter card + sting between chapters |
| chapter card 1 out | 23.871 | chapter card out (J-cut: voice leads 0.15 s) |
| Model box leaves with the card | 22.216 | the diagram restarts at chapter 1 |
| Northwind card out | 28.494 | card hands over to the next sentence |
| edge agent>tools | 40.297 | edge draws after its box |
| edge agent>mem | 42.725 | edge draws after its box |
| loop overlay out | 55.056 | structure: the loop hands over to the code panel |
| code 1 in + typing starts (before the first word, so lines are typed when their words come) | 55.056 | structure: the panel opens as the loop closes; typing runs ahead of the narration |
| code 1 out | 66.61 | code panel leaves before the question card (J-cut) |
| interview answer card 1 | 76.426 | end-of-chapter summary card, after the sentence |
| interview answer card 1 out | 77.476 | card leaves into the B-roll |
| B-roll orbit in | 77.476 | B-roll between chapters (3D shot in G4) |
| B-roll orbit out | 79.812 | cut into chapter 2 on a sentence boundary |
| chapter card 2 | 79.842 | chapter card + sting between chapters |
| chapter card 2 out | 81.267 | chapter card out |
| equation out | 76.326 | equation hands over to the answer card |
| diagram returns after card 2 | 81.512 | diagram resumes after the chapter card |
| edge agent>hosted | 84.025 | edge draws after its box |
| edge agent>selfh | 91.395 | edge draws after its box |
| scorecard out | 106.656 | scorecard leaves before the gateway |
| direct edge agent>hosted fades | 108.067 | direct edge replaced by the gateway |
| direct edge agent>selfh fades | 108.067 | direct edge replaced by the gateway |
| edge agent>mgw | 108.317 | edge draws after the gateway box |
| edge mgw>hosted | 108.517 | edge draws after the gateway box |
| edge mgw>selfh | 108.717 | edge draws after the gateway box |
| front desk card out | 124.714 | card hands over to the answer card |
| interview answer card 2 | 124.814 | end-of-chapter summary card, after the sentence |
| interview answer card 2 out | 124.864 | card leaves before the catch |

# Final video: APPROVED by the owner (2026-12-28)

`export/video-youtube-long.mp4` (not in git), sha256 `6043298e6ed915a1407cc02b0c55997f92703f74751f593dfb62834808059ffc`.
The sections above cover the G3 preview only. For the full video (from `logs/run_all/`):
- Final QC: PASS. Loudness -14.0 LUFS, true peak -1.2 dBTP.
- Banding check: FAIL at warn level (CAMBI mean 6.05, rule <= 5).
- Sync: 342 word cues, 0 outside the rule.
- 3D shots: all rendered in Blender.
