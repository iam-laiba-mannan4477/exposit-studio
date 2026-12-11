"""Demo 5: path draw-on + shape morph. BEFORE: the title, arrow and shape cut in. AFTER: the title is written on
(outline, then fill), the curved arrow draws on, and the circle ("one server") morphs into a rounded square
then a hexagon."""
import math, sys
from pathlib import Path
import skia
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
from exposit.render import motion2 as M
import demo_tools as D

INK, BLUE = 0xFF1B1A17, 0xFF2F6FEB
font = skia.Font(skia.Typeface("Arial", skia.FontStyle.Bold()), 84)
TITLE = M.text_path("Scale out", font, 80, 150)
ARROW = skia.Path(); ARROW.moveTo(150, 330); ARROW.cubicTo(260, 230, 420, 460, 560, 330)
CIRC = skia.Path(); CIRC.addCircle(740, 330, 90)
SQ = skia.Path(); SQ.addRoundRect(skia.Rect.MakeXYWH(650, 240, 180, 180), 28, 28)
HEX = skia.Path()
for i in range(6):
    a = math.pi / 6 + i * math.pi / 3
    (HEX.moveTo if i == 0 else HEX.lineTo)(740 + 100 * math.cos(a), 330 + 100 * math.sin(a))
HEX.close()
P1, P2 = M.morph_points(CIRC, SQ), M.morph_points(SQ, HEX)
stroke = skia.Paint(AntiAlias=True, Color=INK, Style=skia.Paint.kStroke_Style, StrokeWidth=5, StrokeCap=skia.Paint.kRound_Cap)
fill = skia.Paint(AntiAlias=True, Color=INK)
shape_fill = skia.Paint(AntiAlias=True, Color=0xFFDCE8FF)
shape_line = skia.Paint(AntiAlias=True, Color=BLUE, Style=skia.Paint.kStroke_Style, StrokeWidth=6)


def before(c, t):
    if t > 0.3: c.drawPath(TITLE, fill)
    if t > 1.2: c.drawPath(ARROW, stroke)
    shp = CIRC if t < 3.0 else SQ if t < 4.6 else HEX
    c.drawPath(shp, shape_fill); c.drawPath(shp, shape_line)


def after(c, t):
    M.write_on(c, TITLE, (t - 0.2) / 1.4, skia.Paint(AntiAlias=True, Color=INK, Style=skia.Paint.kStroke_Style, StrokeWidth=2.5), fill)
    c.drawPath(M.draw_on(ARROW, M.ease("ease_in_out_cubic", (t - 1.2) / 0.9)), stroke)
    if t < 3.0:
        shp = CIRC
    elif t < 4.6:
        shp = M.morph(CIRC, SQ, M.ease("smooth", (t - 3.0) / 0.8), pts=P1)
    else:
        shp = M.morph(SQ, HEX, M.ease("smooth", (t - 4.6) / 0.8), pts=P2)
    c.drawPath(shp, shape_fill); c.drawPath(shp, shape_line)


D.frames_ab(before, after, 6.2, H / "05_paths.mp4", "5. Path draw-on and shape morph",
            ["Title, arrow and shapes cut in"], ["Title written on (outline, then fill);", "arrow draws on; circle -> square -> hexagon morph"])
print(H / "05_paths.mp4")
