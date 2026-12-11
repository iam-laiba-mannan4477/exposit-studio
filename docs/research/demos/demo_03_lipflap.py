"""Demo 3: lip-flap. Stick narrating wtd-devops-1 s6 (Chatterbox, measured word times).
BEFORE: a fixed mouth. AFTER: lipsync.Mouth from the measured words + the audio envelope."""
import json, sys, tempfile
from pathlib import Path
import numpy as np, soundfile as sf, skia
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit.render import lipsync, stick as ST
import demo_tools as D

A = R / "docs" / "plans" / "wtd-devops-1" / "audio"
tm = json.loads((A / "s6.timing.json").read_text())
a, sr = sf.read(str(A / "s6.wav"), dtype="float32")
a = a if a.ndim == 1 else a.mean(axis=1)
dur = len(a) / sr
mouth = lipsync.Mouth(tm["words"], a, sr)


def draw(talk):
    def f(c, t):
        st = ST.Stick(x=480, y=520, scale=0.85, seed=2)
        st.talk = talk
        c.save(); c.scale(1.0, 1.0)
        a_ = st.draw(c, t)
        c.restore()
        hx, hy = a_["head"]
        c.save(); c.translate(780, 20); c.scale(2.2, 2.2); c.translate(-hx, -hy + 15)   # a zoomed head inset
        c.clipRect(skia.Rect.MakeXYWH(hx - 40, hy - 55, 80, 95))
        c.clear(0xFFF7F1E3); st.draw(c, t)
        c.restore()
        cur = next((w["w"] for w in tm["words"] if w["s"] <= t < w["e"]), "")
        c.drawString(cur, 40, 500, D._font(36), skia.Paint(AntiAlias=True, Color=0xFF1B1A17))
    return f


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    gap = np.zeros(int(1.2 * sr), np.float32)
    sf.write(str(d / "a.wav"), np.concatenate([gap, a, gap, a]), sr)
    D.frames_ab(draw(None), draw(mouth), dur, H / "03_lipflap.mp4", "3. Lip-flap for Stick (and Byte)",
                ["Fixed mouth while narrating"], ["Mouth from measured word times + loudness:", "4 shapes, closed between words"],
                audio=d / "a.wav")
print(H / "03_lipflap.mp4")
