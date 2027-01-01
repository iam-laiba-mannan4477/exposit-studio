# goal-drift-short: QA report (FINAL APPROVED by the owner, 2027-01-01)

Banding on the darkest scenes and the end slide (video-youtube-short.mp4): CAMBI 0.26 (limit 5).
## video-youtube-short.mp4

| Check | Result | Detail |
|---|---|---|
| Dimensions | ok | 1080 x 1920 |
| Frame rate | ok | 30.0 fps |
| Duration | ok | 71.9 s (target 72 s, tolerance 1 s); end slide 8.9 s not counted |
| No black stretches | ok | None found |
| No frozen picture over 5 s | ok | None found |
| No silence over 3 s | ok | None found |
| Audio does not clip | ok | Peak -2.0 dB, mean -17.5 dB |
| Plays outside the studio | ok | h264 video, aac audio, MP4 |
| File size at most 80 MB | ok | 62.9 MB |
| End slide is narrated | ok | mean -25.4 dB over 71.9-80.8 s |

## Final QC: PASS

| Check | Result | Level | Value | Rule |
|---|---|---|---|---|
| spec | ok | error | `{"codec": "h264", "pix": "yuv420p", "size": "1080x1920", "fps": 30.0, "audio": "aac", "rate": 48000, "mb": 60.0, "faststart": true}` | h264 yuv420p 1080x1920 30 fps, AAC 48 kHz, faststart, < 2 GB |
| loudness | ok | error | `{"lufs": -14.0, "true_peak_db": -2.0}` | -15..-13 LUFS integrated, true peak <= -1.0 dBTP |
| banding | ok | warn | `{"cambi_mean": 0.22, "windows": 3}` | CAMBI mean <= 5 (0 none, 24 severe) |
| levels | FAIL | warn | `{"frames": 40, "luma_out_worst": 0.0251, "chroma_out_worst": 0.0}` | <= 1% of luma (16-235) and chroma (16-240) samples outside broadcast range on every sampled frame |

Warnings: levels.

Banding on the darkest scenes and the end slide (video-instagram.mp4): CAMBI 0.27 (limit 5).
## video-instagram.mp4

| Check | Result | Detail |
|---|---|---|
| Dimensions | ok | 1080 x 1920 |
| Frame rate | ok | 30.0 fps |
| Duration | ok | 71.9 s (target 72 s, tolerance 1 s); end slide 8.2 s not counted |
| No black stretches | ok | None found |
| No frozen picture over 5 s | ok | None found |
| No silence over 3 s | ok | None found |
| Audio does not clip | ok | Peak -2.1 dB, mean -17.6 dB |
| Plays outside the studio | ok | h264 video, aac audio, MP4 |
| File size at most 80 MB | ok | 62.5 MB |
| End slide is narrated | ok | mean -25.3 dB over 71.9-80.1 s |

## Final QC: PASS

| Check | Result | Level | Value | Rule |
|---|---|---|---|---|
| spec | ok | error | `{"codec": "h264", "pix": "yuv420p", "size": "1080x1920", "fps": 30.0, "audio": "aac", "rate": 48000, "mb": 59.6, "faststart": true}` | h264 yuv420p 1080x1920 30 fps, AAC 48 kHz, faststart, < 2 GB |
| loudness | ok | error | `{"lufs": -14.0, "true_peak_db": -2.1}` | -15..-13 LUFS integrated, true peak <= -1.0 dBTP |
| banding | ok | warn | `{"cambi_mean": 0.27, "windows": 3}` | CAMBI mean <= 5 (0 none, 24 severe) |
| levels | FAIL | warn | `{"frames": 40, "luma_out_worst": 0.0259, "chroma_out_worst": 0.0}` | <= 1% of luma (16-235) and chroma (16-240) samples outside broadcast range on every sampled frame |

Warnings: levels.

- cover.png: ok ({"contrast": 10.31, "edge_share": 0.133})
- thumbnail-youtube.png: ok ({"contrast": 10.34, "edge_share": 0.137})
- youtube: 0.3 s before s11 measures -52.0 dB
- instagram: 0.3 s before s11 measures -52.0 dB

## J and L cuts

- J cut: the voice of s05 starts at 20.16 s, the picture cuts at 20.36 s (0.20 s early).
- J cut: the voice of s06 starts at 26.71 s, the picture cuts at 26.93 s (0.22 s early).
- J cut: the voice of s08 starts at 36.14 s, the picture cuts at 36.36 s (0.22 s early).
- J cut: the voice of s11 starts at 52.73 s, the picture cuts at 53.03 s (0.30 s early).
- J cut: the voice of s13 starts at 66.50 s, the picture cuts at 66.75 s (0.25 s early).
- L cut: the wedding bell starts at 35.86 s and rings on about 0.9 s past the cut at 36.36 s.

## Safe area (x 70-880, y 300-1300; every frame)

No text outside the safe area.

## Sync (window -0.10 to +0.05 s; word times measured by CTC alignment)

| cue | line | word | word s | lands s | diff |
|---|---|---|---|---|---|
| one | s01 | one | 2.67 | 2.65 | -0.025 |
| chip | s01 | chip | 4.14 | 4.11 | -0.025 |
| faster | s01 | faster | 4.56 | 4.53 | -0.025 |
| wed | s02 | wedding | 6.94 | 6.91 | -0.025 |
| programs | s03 | programs | 8.97 | 8.94 | -0.025 |
| own3 | s03 | own | 10.27 | 10.25 | -0.025 |
| plan | s03 | plan | 11.30 | 11.27 | -0.025 |
| tools | s03 | tools | 12.22 | 12.20 | -0.025 |
| talk | s03 | talk | 12.90 | 12.88 | -0.025 |
| dec | s04 | December | 14.43 | 14.40 | -0.025 |
| employee | s04 | employee | 16.05 | 16.03 | -0.025 |
| seventeen | s04 | seventeen | 16.73 | 16.71 | -0.025 |
| group | s04 | group | 18.04 | 18.01 | -0.025 |
| pin | s04 | chip | 19.04 | 19.01 | -0.025 |
| waited | s05 | waited | 20.52 | 20.50 | -0.025 |
| nobody | s05 | nobody | 23.09 | 23.06 | -0.025 |
| poetry5 | s05 | poetry|poeatree | 24.63 | 24.61 | -0.025 |
| music | s05 | music | 25.77 | 25.75 | -0.025 |
| fifteen | s06 | fifteen | 27.00 | 26.97 | -0.025 |
| thousand | s06 | thousand | 27.40 | 27.37 | -0.025 |
| failed | s06 | failed | 29.56 | 29.54 | -0.025 |
| lead | s07 | lead | 31.04 | 31.02 | -0.025 |
| hold | s07 | hold | 32.27 | 32.24 | -0.025 |
| wed7 | s07 | wedding | 33.07 | 33.04 | -0.025 |
| virtual | s07 | virtual | 33.73 | 33.70 | -0.025 |
| built | s07 | built | 34.77 | 34.75 | -0.025 |
| trained | s08 | trained | 36.62 | 36.59 | -0.025 |
| tiny | s08 | tiny | 37.10 | 37.08 | -0.025 |
| poetry8 | s08 | poetry|poeatree | 38.61 | 38.58 | -0.025 |
| daughter | s08 | daughter | 40.13 | 40.11 | -0.025 |
| why | s09 | why | 41.68 | 41.65 | -0.025 |
| shut | s09 | shut | 42.66 | 42.63 | -0.025 |
| not | s09 | Not | 43.88 | 43.86 | -0.025 |
| notwed | s09 | wedding | 44.67 | 44.64 | -0.025 |
| emp10 | s10 | employee's | 45.69 | 45.66 | -0.025 |
| setup | s10 | setup | 46.15 | 46.13 | -0.025 |
| internet | s10 | internet | 46.93 | 46.91 | -0.025 |
| paused | s10 | switched|paused | 50.34 | 50.32 | -0.025 |
| goal | s11 | goal | 53.79 | 53.77 | -0.025 |
| drift | s11 | drift | 54.39 | 54.37 | -0.025 |
| stops | s11 | stops | 56.67 | 56.65 | -0.025 |
| own11 | s11 | own | 59.12 | 59.09 | -0.025 |
| clear | s12 | clear | 61.16 | 61.14 | -0.025 |
| time | s12 | time | 62.31 | 62.28 | -0.025 |
| human | s12 | human | 63.31 | 63.29 | -0.025 |
| off | s12 | off | 65.34 | 65.31 | -0.025 |
| guard | s13 | guardrails | 66.88 | 66.86 | -0.025 |
| video | s13 | video | 69.01 | 68.98 | -0.025 |
| watch | s13 | Watch | 69.85 | 69.83 | -0.025 |

## Verdict: PASS

Fixed: '~15,000' (s06) left the safe area at the top of its pop, 27.4 s, both exports: narrower counter.
Fixed: Instagram end slide, first two lines ran past x=880 (not covered by the check above): same safe area as the Short.

Owner review: the final video is approved (2027-01-01).
