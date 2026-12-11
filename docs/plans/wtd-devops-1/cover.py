"""Cover (Instagram, TechHub) and thumbnail (YouTube, Tech with Laiba): the hook frame at "What's the difference?"
(both cards, Stick thinking, the kinetic question) without the HUD, plus the series tag "DevOps edition #1" and the
brand badge, all inside y 240..1680. Usage: cover.py [out-dir]  ->  cover.png + thumbnail-youtube.png"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
import skia
from exposit.render import engine, paperexp as pe
from exposit.render.engine import norm_word

TH = "paper-explainer"
out = Path(sys.argv[1]) if len(sys.argv) > 1 else H / "out"
sp = next(s for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"] if s["id"] == "s1")
tm = json.loads((H / "audio" / "s1.timing.json").read_text(encoding="utf-8"))
sp = {k: v for k, v in sp.items() if k not in ("pe_hud", "cues")}
sp["theme"] = TH
t = sp["pad_start"] + next(x["s"] for x in tm["words"] if norm_word(x["w"]) == "difference") + 0.9   # think pose held
img = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(engine.render_still(sp, tm, t, 1080, 1920, TH)))

for brand, name in (("TechHub", "cover.png"), ("Tech with Laiba", "thumbnail-youtube.png")):
    surf = skia.Surface(1080, 1920)
    c = surf.getCanvas()
    c.drawImage(img, 0, 0)
    c.drawRect(skia.Rect.MakeXYWH(0, 225, 1080, 80), pe.fill(pe.K["paper"]))          # the HUD row -> the series tag
    tag = "DevOps edition #1"
    f = 40
    w = pe.fnt(f, True, "Black").measureText(tag) + 64
    r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(540 - w / 2, 238, w, 62), 31, 31)
    c.drawRRect(r, pe.fill(pe.K["ink"]))
    pe.txt(c, tag, 540, 283, f, pe.K["yellow"], 1.0, "center", weight="Black")
    bw = pe.fnt(34, True, "Bold").measureText(brand) + 56                              # the brand badge, bottom left
    rb = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60, 1580, bw, 64), 32, 32)
    c.drawRRect(rb, pe.fill(pe.K["card"]))
    c.drawRRect(rb, pe.stroke(pe.K["ink"], 4))
    pe.txt(c, brand, 60 + bw / 2, 1624, 34, pe.K["ink"], 1.0, "center", weight="Bold")
    surf.makeImageSnapshot().save(str(out / name), skia.kPNG)
    print(out / name)
