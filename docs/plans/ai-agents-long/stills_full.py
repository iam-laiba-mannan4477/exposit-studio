"""Stills of one chapter of the FULL video (3 by default), light: run with nice and 1 thread.
  nice -n 19 /opt/venv/bin/python docs/plans/ai-agents-long/stills_full.py ch3 [t1,t2,t3]   -> stills/full/<ch>_<t>.png"""
import os, sys
os.environ["AGENTS_FULL"] = "1"
for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[k] = "1"
from pathlib import Path
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import skia
import full
from kit import W, H

cid = sys.argv[1]
tl, pv = full.build()
t0 = next(t for c, _t, t in tl.chapters if c == cid)
nxt = [t for c, _t, t in tl.chapters if t > t0]
t1 = nxt[0] if nxt else tl.end
def tok(x):                                            # "12.5" (seconds) or "ch3_03+1.5" (line start + offset)
    if "_" in x:
        u, _, off = x.partition("+")
        return tl.start[u] + float(off or 0)
    return float(x)
ts = [tok(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [t0 + (t1 - t0) * k for k in (0.25, 0.55, 0.85)]
out = P / "stills" / "full"; out.mkdir(parents=True, exist_ok=True)
surf = skia.Surface(W, H)
for t in ts:
    c = surf.getCanvas(); c.clear(0xFF0B0B0F); pv.draw(c, t)
    f = out / f"{cid}_{t:07.2f}.png"
    surf.makeImageSnapshot().save(str(f))
    print(f, flush=True)
print(f"{cid}: {t0:.1f}-{t1:.1f} s")
if os.environ.get("SHEET"):                                # one 2x2 contact sheet (fewer images to review)
    from PIL import Image
    fs = [Image.open(out / f"{cid}_{t:07.2f}.png").resize((960, 540)) for t in ts][:4]
    sh = Image.new("RGB", (1920, 1080 if len(fs) > 2 else 540))
    for i, im in enumerate(fs):
        sh.paste(im, ((i % 2) * 960, (i // 2) * 540))
    sh.save(out / f"{cid}_sheet.png"); print(out / f"{cid}_sheet.png")
