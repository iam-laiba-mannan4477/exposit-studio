# Demo 10: final QC on pbefe34368b

### Before (compose.checks)

- Dimensions: ok (1080 x 1920)
- Frame rate: ok (30.0 fps)
- Duration: ok (73.8 s (target 74 s, tolerance 3 s))
- No black stretches: ok (None found)
- No frozen picture over 5 s: ok (None found)
- No silence over 3 s: ok (None found)
- Audio does not clip: ok (Peak -1.5 dB, mean -19.2 dB)
- Plays outside the studio: ok (h264 video, aac audio, MP4)
- File size at most 80 MB: ok (11.2 MB)

### After (qc_final)

## Final QC: FAIL

| Check | Result | Level | Value | Rule |
|---|---|---|---|---|
| spec | ok | error | `{"codec": "h264", "pix": "yuv420p", "size": "1080x1920", "fps": 30.0, "audio": "aac", "rate": 48000, "mb": 10.7, "faststart": true}` | h264 yuv420p 1080x1920 30 fps, AAC 48 kHz, faststart, < 2 GB |
| loudness | FAIL | error | `{"lufs": -15.8, "true_peak_db": -1.5}` | -15..-13 LUFS integrated, true peak <= -1.0 dBTP |
| banding | FAIL | warn | `{"cambi_mean": 16.91, "windows": 3}` | CAMBI mean <= 5 (0 none, 24 severe) |
| levels | ok | warn | `{"frames": 37, "luma_out_worst": 0.0, "chroma_out_worst": 0.0}` | <= 1% of luma (16-235) and chroma (16-240) samples outside broadcast range on every sampled frame |
| thumbnail thumbnail-youtube.png | ok | error | `{"contrast": 10.93, "edge_share": 0.117}` | at 168x94: contrast >= 4.5:1, edges >= 4% |
| thumbnail cover.png | ok | error | `{"contrast": 10.99, "edge_share": 0.111}` | at 168x94: contrast >= 4.5:1, edges >= 4% |
