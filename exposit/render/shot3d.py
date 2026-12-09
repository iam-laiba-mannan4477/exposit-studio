"""The "blender3d" treatment: composites a Blender shot (transparent RGBA PNG frames, see blender3d.py) over the
template background, then draws every label in skia at the projected anchors, so text is always sharp, >= 30 px and
inside the platform safe band. A scene only reaches this class when its frames exist; otherwise engine.build swaps in
the 2D fallback."""
from __future__ import annotations
import json
from pathlib import Path
import skia
from . import design as D
from .design import col, clamp, ease_out
from .pro import ProTreatment


class Blender3DScene(ProTreatment):
    drift = 0.0

    def layout(self):
        sp = self.sc.spec
        self.dir = Path(sp["_shot_dir"])
        a = json.loads((self.dir / "anchors.json").read_text(encoding="utf-8"))
        self.n = int(a["frames"])
        self.anchors = a["anchors"]
        self.progress = a.get("progress") or []
        self.fps = 30
        self._img = (None, None)

    def place_rect(self):
        """Where the 3D layer is drawn: full frame, or params.place {"dy", "s"} (scaled about the centre, then moved)."""
        pl = (self.sc.spec.get("params") or {}).get("place") or {}
        k, dy = float(pl.get("s", 1.0)), float(pl.get("dy", 0.0))
        return skia.Rect.MakeXYWH(self.W * (1 - k) / 2, self.H * (1 - k) / 2 + dy, self.W * k, self.H * k)

    def place_xy(self, px, py):
        """A normalised 3D anchor (0..1) to frame coordinates, through place_rect."""
        r = self.place_rect()
        return r.left() + px * r.width(), r.top() + py * r.height()

    def frame_at(self, t):
        return int(clamp(t * self.fps, 0, self.n - 1)) + 1

    def _image(self, f):
        if self._img[0] != f:
            self._img = (f, skia.Image.open(str(self.dir / f"f_{f:04d}.png")))
        return self._img[1]

    def draw(self, c, t):
        f = self.frame_at(t)
        c.drawImageRect(self._image(f), self.place_rect(), skia.SamplingOptions(skia.FilterMode.kLinear))
        tpl, T = self.tpl, self.tpl.T
        from .engine import hud_palette
        pal = hud_palette(self.sc)
        if (self.sc.spec.get("params") or {}).get("midnight"):
            from . import midnight
            midnight.draw(self, c, t, f, pal)
        if (self.sc.spec.get("params") or {}).get("tower"):
            from . import proof
            proof.tower_overlay(self, c, t, f)
        if (self.sc.spec.get("params") or {}).get("lock"):
            from . import locknoir
            locknoir.shot_overlay(self, c, t, f)
        if (self.sc.spec.get("params") or {}).get("paper"):
            from . import paperexp
            paperexp.shot_overlay(self, c, t, f)
        if (self.sc.spec.get("params") or {}).get("keynote"):
            from . import keynote
            keynote.shot_overlay(self, c, t, f)
        if self.sc.spec.get("requests"):
            self._requests(c, t, f, pal)
        placed = []                                           # (x, y, w, h) of labels drawn so far: no overlaps
        prog = [l for l in self.sc.spec.get("labels", []) if l.get("progress") is not None]
        passed = [l for l in prog if self.progress and self.progress[f - 1] >= float(l["progress"])]
        latest = max(passed, key=lambda l: float(l["progress"])) if passed and self.sc.spec.get("latest_only") else None
        for l in self.sc.spec.get("labels", []):
            if l.get("progress") is not None:              # path3d badges appear as the mover passes their point
                if l not in passed or (latest is not None and l is not latest):
                    continue
                t0 = None
            else:
                t0 = self.cue_t(l.get("at"), 0.3)
                if t < t0:
                    continue
            k = 1.0 if t0 is None else ease_out((t - t0) / 0.35)
            pts = self.anchors.get(l.get("anchor", ""), [])
            if pts:
                x, y = pts[f - 1][0] * self.W, pts[f - 1][1] * self.H
            else:
                x, y = float(l.get("x", 0.5)) * self.W, float(l.get("y", 0.5)) * self.H
            x += float(l.get("dx", 0))
            y += float(l.get("dy", 0))
            size = max(30.0, float(l.get("size", 38)))
            w = D.text_width(l["text"], size, "SemiBold") + 48
            h = size * 1.6
            x = clamp(x - (w if l.get("side") == "left" else 0), 60, 1020 - w)       # inside the safe band
            y = clamp(y - h / 2, 262, 1500 - h)
            for (px, py, pw, ph) in sorted(placed, key=lambda r: r[1]):
                if x < px + pw and px < x + w and y < py + ph + 10 and py < y + h + 10:
                    y = py + ph + 12 if y >= py else py - h - 12
            y = clamp(y, 262, 1500 - h)
            placed.append((x, y, w, h))
            accent = l.get("color") or tpl.conn.get("active", T["accent"])
            if l.get("leader") and pts:                        # a thin leader line to the exact point
                ax, ay = pts[f - 1][0] * self.W, pts[f - 1][1] * self.H
                ly = y + h if ay > y + h else y
                ex, ey = ax + (x + w / 2 - ax) * k, ay + (ly - ay) * k
                c.drawLine(ax, ay, ex, ey, D.paint(col(accent, k), 2.5))
                c.drawCircle(ax, ay, 8, D.paint(col(accent, k)))
                c.drawCircle(ax, ay, 8 + 12 * k, D.paint(col(accent, 0.4 * k), 2))
            rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y + (1 - k) * 14, w, h), h / 2, h / 2)
            c.drawRRect(rr, D.paint(col(T["bg0"], 0.92 * k)))
            c.drawRRect(rr, D.paint(col(accent, k), 2.5))
            D.draw_text(c, l["text"], x + 24, y + (1 - k) * 14 + h * 0.66, size, col(T["text"], k), "SemiBold")

    def _requests(self, c, t, f, pal):
        """Players (fixed screen dots) each send requests to the NEAREST edge anchor (by on-screen distance), with a
        short distance line: spec["requests"] = {"edges": [...], "players": [[x, y], ...], "at": cue}."""
        rq = self.sc.spec["requests"]
        t0 = self.cue_t(rq.get("at"), 0.3)
        if t < t0:
            return
        k = clamp((t - t0) / 0.4)
        edges = [(e, self.anchors[e][f - 1][0] * self.W, self.anchors[e][f - 1][1] * self.H) for e in rq["edges"] if e in self.anchors]
        for n, (px, py) in enumerate(rq.get("players", [])):
            e, ex, ey = min(edges, key=lambda q: (q[1] - px) ** 2 + (q[2] - py) ** 2)
            dl = D.paint(col(pal["teal"], 0.55 * k), 2)
            dl.setPathEffect(skia.DashPathEffect.Make([8, 8], -t * 40))
            c.drawLine(px, py, ex, ey, dl)
            q = ((t - t0) * 0.9 + n * 0.37) % 1.0               # a request dot travels to the nearest edge
            c.drawCircle(px + (ex - px) * q, py + (ey - py) * q, 6, D.paint(col(pal["teal"], k)))
            c.drawCircle(px, py, 11, D.paint(col(pal["bg"], k)))
            c.drawCircle(px, py, 11, D.paint(col(pal["orange"], k), 3))
