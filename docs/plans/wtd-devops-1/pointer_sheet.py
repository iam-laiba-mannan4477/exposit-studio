"""Pointer check for the six pairs' intros (s1 s3 s5 s7 s9 s11): where is Stick's tip, and which panel is it on, at the
moment "This is <X>" / "This is <Y>" / "What's the difference?" are spoken (the word times from audio/*.timing.json).
Writes out/pointer_sheet.png (one still per X/Y/question moment, tip marked, target panel named) and out/qa/pointer.md.
Usage: pointer_sheet.py [sheet-name]"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
import numpy as np, skia
from exposit.render import engine, paperexp as PE
from exposit.render.engine import norm_word
import land

TH = "paper-explainer"
PAIRS = {"s1": 1, "s3": 2, "s5": 3, "s7": 4, "s9": 5, "s11": 6}
board = {s["id"]: s for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))


def term_words(sid):
    ws, out = tm(sid)["words"], []
    for i, x in enumerate(ws):
        if norm_word(x["w"]) == "this":
            j = i + 2 + (norm_word(ws[i + 2]["w"]) in ("a", "an"))
            out.append(ws[j])
    return out


def tip_at(sid, t):
    sp = board[sid]
    sh = land._Sh(land.flat(sp), tm(sid))
    cx = PE.Ctx(sh)
    surf = skia.Surface(8, 8); c = surf.getCanvas()
    an = cx.stick.draw(c, t)
    return an.get("tip"), cx


rows, tiles = [], []
for sid, pair in PAIRS.items():
    sp, t_ = board[sid], tm(sid)
    sc = engine.Scene(land.flat(sp), t_, TH)
    (wx, wy), q = term_words(sid), next((w for w in t_["words"] if norm_word(w["w"]) == "what's"), None)
    moments = [("X", wx["w"], wx["s"], "L:panel"), ("Y", wy["w"], wy["s"], "R:panel")] + ([("?", "What's", q["s"], "M:panel")] if q else [])
    for tag, word, ws_, want in moments:
        t = sc.pad0 + ws_ - land.TARGET * 0           # the word's start
        tip, cx = tip_at(sid, t)
        tg = {k: cx.aim(k, t) for k in ("L:panel", "R:panel", "M:panel")}
        if tip is None:
            on, d = "no tip", None
        else:
            dist = {k: float(np.hypot(tip[0] - v[0], tip[1] - v[1])) for k, v in tg.items()}
            on = min(dist, key=dist.get)
            d = round(dist[want], 0)
        rows.append((sid, pair, tag, word, round(ws_, 2), None if tip is None else (round(tip[0]), round(tip[1])), on, d, want))
        tiles.append((sid, tag, word, t, tip, want, on, d))

cols, TW, TH_ = 6, 270, 480
rowsN = (len(tiles) + cols - 1) // cols
surf = skia.Surface(cols * TW, rowsN * (TH_ + 30)); c = surf.getCanvas(); c.clear(0xFFF7F1E3)
font = skia.Font(skia.Typeface("Arial"), 12)
for i, (sid, tag, word, t, tip, want, on, d) in enumerate(tiles):
    png = engine.render_still(dict(land.flat(board[sid]), theme=TH), tm(sid), t, 540, 960, TH, False)
    img = skia.Image.open(__import__("io").BytesIO(png)) if False else skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(png))
    x0, y0 = (i % cols) * TW, (i // cols) * (TH_ + 30)
    c.drawImageRect(img, skia.Rect.MakeXYWH(x0, y0 + 30, TW, TH_), skia.SamplingOptions(skia.FilterMode.kLinear))
    ok = on == want and d is not None and d <= 40
    p = skia.Paint(Color=0xFF1B7A3B if ok else 0xFFC0392B)
    c.drawString(f"{sid} {tag} '{word}' -> {on} ({d} px from {want})", x0 + 2, y0 + 20, font, p)
    if tip:
        c.drawCircle(x0 + tip[0] * TW / 1080, y0 + 30 + tip[1] * TH_ / 1920, 7, skia.Paint(Color=0xFFE6007A, Style=skia.Paint.kStroke_Style, StrokeWidth=3))
(H / "out").mkdir(exist_ok=True); (H / "out" / "qa").mkdir(exist_ok=True)
surf.makeImageSnapshot().save(str(H / "out" / "pointer_sheet.png"))
md = ["# Pointer check (intros)", "", "| scene | pair | moment | word | at (s) | tip (px) | nearest target | should be | px from the wanted target |", "|---|---|---|---|---|---|---|---|---|"]
bad = 0
for r in rows:
    ok = r[6] == r[8] and r[7] is not None and r[7] <= 40
    bad += not ok
    md.append(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]} | {r[6]} | {r[8]} | {r[7]} | " + ("" if ok else "WRONG"))
(H / "out" / "qa" / "pointer.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md)); print(f"\n{bad} wrong-panel moments; sheet: {H / 'out' / 'pointer_sheet.png'}")
