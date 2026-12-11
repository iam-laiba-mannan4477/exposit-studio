"""Demo 8: word timing. wtd-devops-1 s2 narration with each word lit when it is timed to start.
BEFORE: faster-whisper times (the timing file as measured). AFTER: known-script CTC times (align_ctc).
Watch the words after a pause: whisper lights them early. Benchmark: docs/research/aligner-bench.md."""
import json, sys, tempfile
from pathlib import Path
import numpy as np, soundfile as sf, skia
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import align, align_ctc
import demo_tools as D

A = R / "docs" / "plans" / "wtd-devops-1" / "audio"
base = json.loads((A / "s2.timing.json").read_text())
wh = align.measure(str(A / "s2.wav"), base)
ct = align_ctc.measure(A / "s2.wav", base)
a, sr = sf.read(str(A / "s2.wav"), dtype="float32")
a = a if a.ndim == 1 else a.mean(axis=1)
dur = len(a) / sr
F = D._font(30)


def draw(tm):
    ws = tm["words"]
    def f(c, t):
        x, y = 50, 140
        for w in ws:
            wd = F.measureText(w["w"] + " ")
            if x + wd > 910:
                x, y = 50, y + 52
            on = w["s"] <= t
            now = w["s"] <= t < w["e"]
            if now:
                c.drawRoundRect(skia.Rect.MakeXYWH(x - 6, y - 32, wd, 44), 8, 8, skia.Paint(AntiAlias=True, Color=0xFFFFD43B))
            c.drawString(w["w"], x, y, F, skia.Paint(AntiAlias=True, Color=0xFF1B1A17 if on else 0xFFB8B2A6))
            x += wd
    return f


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    gap = np.zeros(int(1.2 * sr), np.float32)
    sf.write(str(d / "a.wav"), np.concatenate([gap, a, gap, a]), sr)
    D.frames_ab(draw(wh), draw(ct), dur, H / "08_aligner.mp4", "8. Known-script word aligner",
                ["faster-whisper word starts", "(real speech: mean error 108 ms, p90 271 ms)"],
                ["wav2vec2 CTC on the known script", "(real speech: mean error 36 ms, p90 61 ms)"], audio=d / "a.wav")
print(H / "08_aligner.mp4")
