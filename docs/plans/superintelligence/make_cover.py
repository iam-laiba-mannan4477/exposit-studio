"""The cover for production p3adaba3776 (brief): headline "Superintelligence has arrived?", the code tower (the last frame
of the production's own S3 Blender shot) and both busts at the same size and height, plus the TechHub badge. The
background, kicker, headline and badge come from the studio's own cover renderer (engine.render_cover). No HUD.
Writes data/productions/<pid>/export/cover.png (and keeps the studio's version as cover.auto.png).
Usage: .venv\\Scripts\\python.exe docs\\plans\\superintelligence\\make_cover.py"""
import shutil, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
import numpy as np
import skia
from PIL import Image
from exposit.render import engine, people, design as D

PID = (H / "pid.txt").read_text().strip()
P = R / "data" / "productions" / PID
ex = P / "export"
base = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(engine.render_cover("proof-noir", "Superintelligence has arrived?", "TechHub", None, True, "TechHub")))
surf = skia.Surface(1080, 1920)
c = surf.getCanvas()
c.drawImage(base, 0, 0)

# the tower: the last frame of the rendered shot, cropped to its pixels
shot = sorted((P / "shots" / "s3" / "3d").glob("*/done.json"), key=lambda q: q.stat().st_mtime)[-1].parent
last = sorted(shot.glob("f_*.png"))[-1]
im = Image.open(last).convert("RGBA")
bbox = Image.fromarray((np.asarray(im)[..., 3] > 10).astype(np.uint8) * 255).getbbox()
tower = im.crop(bbox)
th = 760.0
tw = tower.width * th / tower.height
timg = skia.Image.fromarray(np.asarray(tower), colorType=skia.kRGBA_8888_ColorType)
D.halo(c, 540, 1150, 260, people.NOIR["cyan"], 0.16)
c.drawImageRect(timg, skia.Rect.MakeXYWH(540 - tw / 2, 1540 - th, tw, th), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))

# both busts: same scale, same baseline, same treatment (no glow on either)
for sprite, name, cx in ((people.PEOPLE / "musk_bust.png", "Elon Musk", 205), (people.PEOPLE / "lecun_bust.png", "Yann LeCun", 875)):
    people.draw_bust(c, sprite, name, cx, 1430, 9.0, t_in=0.0, scale=0.62)

out = ex / "cover.png"
if out.exists() and not (ex / "cover.auto.png").exists():
    shutil.copy2(out, ex / "cover.auto.png")
surf.makeImageSnapshot().save(str(out))
print("cover ->", out)
