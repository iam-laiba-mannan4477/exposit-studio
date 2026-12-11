"""Demo 4: camera rig + easing set + indicate / circumscribe / flash / lagged start.
BEFORE: boxes appear together with linear fades, a fixed camera. AFTER: lagged ease_out_back entrances, a camera
push-in on the middle box, indicate, circumscribe and flash on cue, focus_on, passing_flash on the arrow."""
import sys
from pathlib import Path
import skia
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
from exposit.render import motion2 as M
import demo_tools as D

LAB = ["Client", "Load balancer", "Server"]
BOX = [skia.Rect.MakeXYWH(80 + i * 290, 220, 230, 100) for i in range(3)]
INK, BLUE = 0xFF1B1A17, 0xFF2F6FEB


def scene(c, t, a_box, arrow_k):
    for i, r in enumerate(BOX):
        k = a_box(i, t)
        if k <= 0:
            continue
        c.save()
        cx, cy = r.centerX(), r.centerY()
        c.translate(cx, cy); c.scale(k, k); c.translate(-cx, -cy)
        c.drawRoundRect(r, 18, 18, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF))
        p = skia.Paint(AntiAlias=True, Color=INK, Style=skia.Paint.kStroke_Style, StrokeWidth=4)
        c.drawRoundRect(r, 18, 18, p)
        f = D._font(26)
        c.drawString(LAB[i], cx - f.measureText(LAB[i]) / 2, cy + 9, f, skia.Paint(AntiAlias=True, Color=INK))
        c.restore()
    for i in range(2):
        k = arrow_k(i, t)
        if k > 0:
            x0, x1 = BOX[i].right() + 8, BOX[i + 1].left() - 8
            c.drawLine(x0, 270, x0 + (x1 - x0) * k, 270, skia.Paint(AntiAlias=True, Color=BLUE, StrokeWidth=6))


def before(c, t):
    scene(c, t, lambda i, t: min(1, max(0, t / 0.3)), lambda i, t: min(1, max(0, (t - 0.3) / 0.3)))


cam = M.Camera([(0, 480, 270, 1.0, 0, "smooth"), (2.2, 480, 270, 1.0, 0, "smooth"),
                (3.0, 515, 270, 1.6, 0, "ease_in_out_cubic"), (5.0, 515, 270, 1.6, 0, "smooth"),
                (5.8, 480, 270, 1.0, 0, "ease_in_out_cubic")])


def after(c, t):
    c.save()
    cam.apply(c, t, D.W, D.H)
    scene(c, t, lambda i, t: M.ease("ease_out_back", M.lagged(i, 3, t, 0.2, 1.2, 0.4)),
          lambda i, t: M.ease("ease_out_cubic", (t - 1.4 - 0.3 * i) / 0.4))
    if 3.0 <= t < 3.8:
        M.indicate_wrap(c, BOX[1], (t - 3.0) / 0.8, lambda c: None)
    M.circumscribe(c, BOX[1], (t - 3.8) / 1.0)
    M.flash(c, BOX[2].centerX(), BOX[2].top() - 10, (t - 4.6) / 0.5)
    arrow = skia.Path(); arrow.moveTo(BOX[0].right() + 8, 270); arrow.lineTo(BOX[2].left() - 8, 270)
    M.passing_flash(c, arrow, (t - 2.2) / 0.7, 0xFFFFD43B, 10)
    c.restore()
    M.focus_on(c, 480, 270, (t - 6.0) / 0.8, D.W, D.H)


D.frames_ab(before, after, 7.0, H / "04_motion.mp4", "4. Camera rig, easing set, indications",
            ["Everything fades in together, linear;", "a fixed camera"],
            ["Lagged ease-out-back entrances; passing flash;", "camera push-in; indicate; circumscribe;", "flash; focus-on"])
print(H / "04_motion.mp4")
