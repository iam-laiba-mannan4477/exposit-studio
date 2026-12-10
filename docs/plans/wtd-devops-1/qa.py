"""QA pass (AGENTS.md section 5): a still every 0.5 s across the whole video (the rendered Blender shots when present), in
labelled contact sheets, plus automatic checks: ink outside the safe zone (y 230..1530 at 1080x1920, x 40..1040), and
runs of more than 1 s where nothing moves. Usage: qa.py [sheet-columns]  ->  out/qa/sheet_NN.png + out/qa/checks.txt"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
import numpy as np, skia
from exposit.render import engine, blender3d

O = H / "out" / "qa"; O.mkdir(parents=True, exist_ok=True)
TH = "paper-explainer"
board = [dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]]
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
_pid = (H / "pid.txt").read_text().strip()


def _shot(s):                                     # the rendered Blender shot with its overlays, like gate.py; else 2D
    sec = round(engine.Scene(s, tm(s["id"]), TH).dur, 2)
    d = H.parents[2] / "data" / "productions" / _pid / "shots" / s["id"] / "3d" / blender3d.shot_hash(
        dict(s, seconds=sec), *blender3d.render_size(1080, 1920), 30)
    if (d / "done.json").exists():
        print(s["id"], "Blender shot:", d.name, flush=True)
        return dict(s, _shot_dir=str(d), seconds=sec)
    return dict(blender3d.fallback_spec(s), theme=TH, audio_lead=s.get("audio_lead", 0.0))


board = [_shot(s) if s.get("treatment") == "blender3d" else s for s in board]
COLS, ROWS, TW, TH_ = 8, 2, 270, 480
font = skia.Font(None, 20)

frames, g0, notes = [], 0.0, []
for sp in board:
    t_ = tm(sp["id"])
    d = engine.Scene(sp, t_, TH).dur
    t = 0.0
    while t < d - 0.05:
        png = engine.render_still(sp, t_, t, 540, 960, TH, False)
        a = np.array(skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(png)).convert(alphaType=skia.kUnpremul_AlphaType,
                     colorType=skia.kRGBA_8888_ColorType))[..., :3].astype(np.int16)
        frames.append((g0 + t, sp["id"], t, a))
        t += 0.5
    g0 += d
    print(sp["id"], len(frames), flush=True)

# safe zone: dark ink (not paper, not the faint doodles) outside the band; scale 0.5
for gt, sid, t, a in frames:
    ink = a.sum(axis=2) < 300
    top, bot = ink[:115].sum(), ink[765:].sum()
    side = ink[:, :20].sum() + ink[:, 520:].sum()
    if top + bot + side > 40:
        notes.append(f"safe zone: {sid} t={t:.1f} (global {gt:.1f}): ink px top {top}, bottom {bot}, sides {side}")
# stillness: consecutive samples nearly identical for > 1 s
run = 0
for i in range(1, len(frames)):
    diff = np.abs(frames[i][3] - frames[i - 1][3]).mean()
    run = run + 1 if diff < 0.35 else 0
    if run >= 2:
        notes.append(f"static > 1 s: ends {frames[i][1]} t={frames[i][2]:.1f} (global {frames[i][0]:.1f}), mean diff {diff:.2f}")

per = COLS * ROWS
for si in range(0, len(frames), per):
    surf = skia.Surface(COLS * TW, ROWS * (TH_ + 26)); c = surf.getCanvas(); c.clear(0xFFFFFFFF)
    for j, (gt, sid, t, a) in enumerate(frames[si:si + per]):
        x, y = (j % COLS) * TW, (j // COLS) * (TH_ + 26)
        rgba = np.dstack([a.astype(np.uint8), np.full(a.shape[:2], 255, np.uint8)]).copy()
        img = skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)
        c.drawImageRect(img, skia.Rect.MakeXYWH(x, y + 26, TW, TH_), skia.SamplingOptions(skia.FilterMode.kLinear))
        c.drawString(f"{gt:5.1f}s {sid} +{t:.1f}", x + 6, y + 20, font, skia.Paint(Color=skia.ColorBLACK, AntiAlias=True))
        c.drawRect(skia.Rect.MakeXYWH(x, y + 26, TW, TH_), skia.Paint(Color=0xFF999999, Style=skia.Paint.kStroke_Style))
    surf.makeImageSnapshot().save(str(O / f"sheet_{si // per + 1:02d}.png"))
(O / "checks.txt").write_text("\n".join(notes) or "no automatic findings", encoding="utf-8")
print(len(frames), "stills;", len(notes), "automatic findings")
print("\n".join(notes[:60]))

import sync_check                                   # every cue against the current word timings (AGENTS.md section 5)
if sync_check.run():
    print("SYNC CHECK FAILED: see out/qa/sync.md")
    sys.exit(1)
