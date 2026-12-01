"""Gate 0: the 4-second people test (pop-in, breathing, a <=3 deg tilt, a quote card typing in) and full-size stills
of each bust on the proof-noir background. Writes to docs/plans/superintelligence/out/.
Usage: .venv\\Scripts\\python.exe docs\\plans\\superintelligence\\people_test.py"""
import math, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
import skia
from exposit import config
from exposit.render import people as P, design as D

OUT = Path(__file__).parent / "out"
OUT.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1080, 1920, 30
sp = P.build()
QUOTE = "Unequivocal super intelligence has arrived. Welcome to the Singularity.".split()


def frame(t):
    s = skia.Surface(W, H)
    c = s.getCanvas()
    P.noir_background(c, W, H, t, drift=t * 40)
    par = math.sin(t * 0.8) * 6                            # gentle parallax against the grid
    typing = (t - 1.0) / 2.0 * len(QUOTE)                  # 1.0 s -> 3.0 s, word by word
    quoted = D.clamp((t - 0.9) / 0.3)
    tilt = 3.0 * math.sin(math.pi * D.clamp((t - 3.0) / 0.9))   # a small tilt on the question
    P.draw_bust(c, sp["musk"], "Elon Musk", 290, 980, t, t_in=0.1, scale=0.82, tilt=tilt, glow=quoted, parallax=par)
    P.draw_bust(c, sp["lecun"], "Yann LeCun", 790, 980, t, t_in=0.35, scale=0.82, parallax=-par)
    if t >= 0.9:
        P.quote_card(c, 70, 1130, 940, QUOTE, typing, "Elon Musk on X, 22 Nov 2026", a=quoted)
    return s.makeImageSnapshot()


def stills():
    for key, name in (("musk", "Elon Musk"), ("lecun", "Yann LeCun")):
        s = skia.Surface(W, H)
        c = s.getCanvas()
        P.noir_background(c, W, H, 0)
        P.draw_bust(c, sp[key], name, W / 2, 1250, 9.0, t_in=0.0, scale=1.6)
        s.makeImageSnapshot().save(str(OUT / f"bust_{key}_full.png"))


stills()
cmd = [config.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
       "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", str(OUT / "people_test.mp4")]
ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i in range(4 * FPS):
    t = i / FPS
    img = frame(t)
    ff.stdin.write(img.toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    if i in (12, 60, 100):
        img.save(str(OUT / f"people_test_{t:.1f}s.png"))
ff.stdin.close()
ff.wait()
print("ok", ff.returncode)

from PIL import Image                                        # the two full-size stills side by side, for the check
a, b = (Image.open(OUT / f"bust_{k}_full.png") for k in ("musk", "lecun"))
sbs = Image.new("RGB", (a.width * 2 + 20, a.height), (40, 40, 40))
sbs.paste(a, (0, 0)); sbs.paste(b, (a.width + 20, 0))
sbs.save(OUT / "busts_side_by_side.png")
