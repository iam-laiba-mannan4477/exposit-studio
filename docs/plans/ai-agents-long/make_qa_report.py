"""Builds qa-report.md for G3 from out/sync-table.md, out/qc-report.md and out/audio-report.json (run on the host or in the container)."""
import json
from pathlib import Path
P = Path(__file__).parent
sync = (P / "out" / "sync-table.md").read_text(encoding="utf-8")
qc = (P / "out" / "qc-report.md").read_text(encoding="utf-8")
au = json.loads((P / "out" / "audio-report.json").read_text())
head = f"""# ai-agents-long: QA report, G3 preview (cold open + chapters 1-2)

Preview: `docs/plans/ai-agents-long/preview-g3.mp4` (1920x1080, 30 fps, {au['duration']} s). Stills: `stills/qa-stills-sheet.png`.
Audio: voice from the approved G2 lines (broadcast chain), calm bed 30 dB under the voice, effects peak 19 dB under the voice peak,
master {au['loudness']['lufs']} LUFS / {au['loudness']['true_peak_db']} dBTP.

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

{qc}
"""
(P / "qa-report.md").write_text(head + "\n" + sync, encoding="utf-8")
print("qa-report.md written")
