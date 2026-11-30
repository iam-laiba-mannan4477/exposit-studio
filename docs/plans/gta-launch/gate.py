"""Polish-pass gate stills (1080x1920): S5 at 0/25/50/75/100 % of the sweep and one still of every other scene with
the mission HUD, plus contact sheets. Scenes are drawn as in the clip (no fade on cuts).
Usage: gate.py <s5 shot dir> <s3 shot dir> [out dir]"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
import skia
from exposit.render import engine
H = Path(__file__).parent
TH = "midnight-launch"
s5_dir, s3_dir = sys.argv[1], sys.argv[2]
O = Path(sys.argv[3]) if len(sys.argv) > 3 else H / "out" / "gate"
O.mkdir(parents=True, exist_ok=True)
board = {s["id"]: s for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}


def tm(sid):
    return json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))


def still(sid, t, name):
    sp = dict(board[sid], theme=TH)
    dur = engine.Scene(sp, tm(sid), TH).dur
    if sp.get("treatment") == "blender3d":
        sp.update(seconds=round(dur, 2), _shot_dir={"s5": s5_dir, "s3": s3_dir}[sid])
    tr = engine.build(sp, tm(sid), TH, portrait=True)
    tr.fade_in = tr.fade_out = False
    t = min(dur - 1 / 30, t if t >= 0 else dur + t)
    surf = skia.Surface(1080, 1920)
    engine.draw_frame(surf.getCanvas(), tr, t, 1080, 1920, False)
    f = O / f"{name}.png"
    surf.makeImageSnapshot().save(str(f))
    print(name, f"t={t:.2f}/{dur:.2f}")
    return f


def sheet(files, out, cols):
    rows = (len(files) + cols - 1) // cols
    surf = skia.Surface(cols * 432, rows * 768)
    c = surf.getCanvas()
    c.clear(0xFF000000)
    for i, f in enumerate(files):
        c.drawImageRect(skia.Image.open(str(f)), skia.Rect.MakeXYWH((i % cols) * 432, (i // cols) * 768, 432, 768),
                        skia.SamplingOptions(skia.FilterMode.kLinear))
    surf.makeImageSnapshot().save(str(O / out))


d5 = engine.Scene(board["s5"], tm("s5"), TH).dur
sheet([still("s5", d5 * k / 100, f"s5_{k:03d}") for k in (0, 25, 50, 75, 100)], "s5_sheet.png", 5)
PICKS = [("s1", 6.6), ("s1", 11.0), ("s2", 4.8), ("s3", 6.2), ("s4", 4.6), ("s6", 3.6), ("s7", 6.6), ("s7", 9.2), ("s8", 5.8), ("s9", -0.3)]
sheet([still(sid, t, f"{sid}_{t:+.1f}") for sid, t in PICKS], "scenes_sheet.png", 5)
