"""G4 scenes for the WHOLE video: scenes.Full = the approved Preview (cold open, ch1, ch2) + a data-driven builder for ch3-ch10 + outro.
One entry per script line (chapters_full.py), each entry is a handful of OPS tied to spoken words (every op is a Cue, calibrated from
pixels like the approved scenes). The diagram is ONE shared state: an op `node` adds a box (and its arrows) to the same dicts the
approved scenes use (nin/nout/ein/eout), so each chapter adds its layer to the diagram that is already there.

Ops (methods of Full, called from chapters_full.build):
  node(n, line, word, edges=[...])        a diagram box appears on its word; the listed arrows draw after it
  breathe(n, line, word)                  the box pulses when it is mentioned
  chip(text, at, line, word, layer, ...)  a label pill beside a box (world space), until `out`
  pkt(a, b, line, word, dur)              a data packet travels from box a to box b
  dots(near, line, word, ...)             a scatter of points beside a box (clusters, top matches light up)
  band(layer, nodes, line, word, out)     the layer's tinted band behind its boxes
  q(text, line, word, out)                a question card (amber)
  stamp(label, color, line, word, out)    a rubber-stamp slam
  board(kind, title, items, line, word, out)   a full-screen board: tiles | list | flow | bars | window | reorder | table | answer | quiz
  code(key, src, lang, in_, out, focus)   a code block (the same renderer as code 1), lines focused on words
  ans(key, last_line, next_line)          the interview-answer card (CARDS in scenes.py)
  shot(n, line, word, out)                a Blender shot (out/blender/shotN.json) over the diagram
  chapter(n, title, first_line, prev_line)  chapter card + the 1 s fly-through before it
  camera(t_spec, x, y, z)                 an eased camera key
until/out specs: ("w", line, word[, occ]) a word, ("e", line[, delay]) after a line ends, ("s", line[, lead]) before a line starts."""
from __future__ import annotations
import json, math
from pathlib import Path
import skia
from exposit.render import codeblock as CB, motion2 as M
import kit
from kit import *
import diagram as D
import scenes
from scenes import Preview, pill, arrow_between

P = Path(__file__).parent
SHOT_DIR = P / "out" / "blender"
SHOTS_2D = {1: ("GOAL", "THINK", "TOOL", "RESULT"), 2: ("GATEWAY", "GPU", "GPU", "GPU"),   # stand-ins, by shot number
            3: ("APP", "GATEWAY", "TOOLS", "DATA", "INFRA"), 4: ("USER", "GATEWAY", "AGENT", "TOOLS", "KNOWLEDGE"),
            5: ("REQUEST", "CHECKS", "AGENT", "ANSWER")}


class Full(Preview):
    def __init__(self, tl):
        self.n_ops = 0
        self.built_n = {"agent", "tools", "mem", "mgw", "hosted", "selfh", "docs"}          # the diagram as chapter 2 leaves it
        self.built_e = {"agent>tools", "agent>mem", "agent>mgw", "mgw>hosted", "mgw>selfh"}
        self.chap_last = None
        self.boards, self.codes, self.chips, self.pkts, self.dotsets, self.bands, self.qs, self.stamps, self.anss, self.shots, self.chcards = \
            [], [], [], [], [], [], [], [], [], [], []
        self.cam_keys, self.missing_shots = [], []
        super().__init__(tl)
        import chapters_full
        chapters_full.build(self)
        self._camera_full()

    # ------------------------------------------------------------------ helpers
    def _name(self, s):
        self.n_ops += 1
        return f"{s} #{self.n_ops}"

    def c(self, name, line, word, occ=1, dur=0.4, fn=e_back):
        return self.cue(self._name(name), line, word, occ, dur=dur, fn=fn)

    def until(self, spec, name="out"):
        k = spec[0]
        if k == "w":
            return self.cue(self._name(name), spec[1], spec[2], spec[3] if len(spec) > 3 else 1, dur=0.35, fn=e_io)
        if k == "e":
            return Fixed(self._name(name), self.E(spec[1]) + (spec[2] if len(spec) > 2 else 0.1), 0.4, e_io, why="overlay hands over after its sentence")
        if k == "s":
            return Fixed(self._name(name), self.S(spec[1]) - (spec[2] if len(spec) > 2 else 0.1), 0.4, e_io, why="overlay leaves before the next sentence (J-cut)")
        raise ValueError(spec)

    def at_time(self, spec):
        """A time from an until-spec (for camera keys)."""
        k = spec[0]
        if k == "w":
            return self.tl.word(spec[1], spec[2], spec[3] if len(spec) > 3 else 1)[0]
        if k == "e":
            return self.E(spec[1]) + (spec[2] if len(spec) > 2 else 0.0)
        return self.S(spec[1]) - (spec[2] if len(spec) > 2 else 0.0)

    # ------------------------------------------------------------------ diagram ops
    def node(self, n, line, word, edges=(), occ=1, dur=0.5):
        cu = self.c(f"node {n}", line, word, occ, dur)
        self.nin[n].append(cu)
        self.built_n.add(n)
        for e in edges:
            self.built_e.add(e)
            self.ein.setdefault(e, []).append(Fixed(self._name(f"edge {e}"), cu.t0 + 0.2, 0.5, e_io, why="edge draws after its box"))
        return cu

    def drop(self, n, spec, edges=()):
        """A box (and arrows) leaves."""
        cu = self.until(spec, f"{n} leaves")
        self.nout[n].append(cu)
        for e in edges:
            self.eout.setdefault(e, []).append(cu)

    def edge_out(self, e, spec):
        self.built_e.discard(e)
        self.eout.setdefault(e, []).append(self.until(spec, f"edge {e} leaves"))

    def edge_in(self, e, line, word, occ=1):
        self.built_e.add(e)
        self.ein.setdefault(e, []).append(self.c(f"edge {e}", line, word, occ, 0.5, e_io))

    def pulse(self, n, line, word, occ=1):
        """The box breathes when it is mentioned (the approved ch1-2 effect)."""
        self.breathe.setdefault(n, []).append(self.c(f"breathe {n}", line, word, occ, 1.1, e_out))

    def chip(self, text, at, line, word, layer, icon_name=None, out=None, dx=0, dy=-98, occ=1, size=32, left=False, stay=False):
        inn = self.c(f"chip {text}", line, word, occ, 0.4)
        o = None if stay else self.until(out or ("e", self.chap_last), f"chip {text} out")
        self.chips.append(dict(text=text, at=at, inn=inn, out=o, layer=layer, icon=icon_name, dx=dx, dy=dy, size=size, left=left))
        return inn

    def pkt(self, a, b, line, word, dur=1.0, color=None, occ=1, r=11):
        cu = self.c(f"packet {a}>{b}", line, word, occ, dur, e_lin)
        self.pkts.append(dict(a=a, b=b, cu=cu, color=color, r=r))
        return cu

    def dots(self, near, line, word, dx=0, dy=100, n=14, out=None, lit_line=None, lit_word=None, clusters=3, occ=1):
        inn = self.c(f"dots near {near}", line, word, occ, 0.6, e_out)
        lit = self.c(f"dots top matches near {near}", lit_line or line, lit_word or word, 1, 0.5, e_io) if lit_word else None
        o = self.until(out or ("e", self.chap_last), f"dots {near} out")
        self.dotsets.append(dict(near=near, inn=inn, lit=lit, out=o, dx=dx, dy=dy, n=n, k=clusters))

    def band(self, layer, nodes, line, word, out=None, occ=1):
        inn = self.c(f"band {layer}", line, word, occ, 0.6, e_io)
        o = self.until(out or ("e", self.chap_last), f"band {layer} out")
        self.bands.append(dict(layer=layer, nodes=nodes, inn=inn, out=o))

    def copies(self, n, line, word, out=None, occ=1):
        """More copies of a box (autoscaling): two outlines peek out behind it."""
        self.copyset = getattr(self, "copyset", [])
        self.copyset.append(dict(n=n, inn=self.c(f"copies of {n}", line, word, occ, 0.7, e_out), out=self.until(out or ("e", self.chap_last), f"copies of {n} out")))

    def replay(self, groups, start_spec):
        """The recap: the diagram resets and replays its whole build, group by group, on the words."""
        out = self.until(start_spec, "diagram resets for the recap")
        for n in D.NODES:
            self.nout[n].append(out)
        for e in D.EDGES:
            self.eout.setdefault(e, []).append(out)
        t_node = {}
        for gi, (line, word, ns) in enumerate(groups):
            anchor = self.c(f"recap group {gi + 1}: {word}", line, word, 1, 0.45, e_back)
            for i, n in enumerate(ns):
                cu = anchor if i == 0 else Fixed(self._name(f"recap node {n}"), anchor.t0 + 0.11 * i, 0.45, e_back, why="recap stagger inside a group anchored on a word")
                self.nin[n].append(cu); t_node[n] = cu.t0
        for e in D.FULL_EDGES:
            a_, b_ = D.EDGES[e][:2]
            self.ein.setdefault(e, []).append(Fixed(self._name(f"recap edge {e}"), max(t_node[a_], t_node[b_]) + 0.18, 0.5, e_io, why="recap: edge draws after its two boxes"))

    def spotlight(self, nodes, edges, line, word, out, pulse=None, occ=1):
        """One layer lights up and the rest of the diagram dims (also keeps the end-screen corner calm)."""
        self.focuses = getattr(self, "focuses", [])
        self.focuses.append(dict(nodes=nodes, edges=edges, inn=self.c(f"focus {nodes[0]}", line, word, occ, 0.6, e_io), out=self.until(out, f"focus {nodes[0]} out"),
                                 pulse=self.c(f"focus pulse {nodes[0]}", pulse[0], pulse[1], 1, 1.6, e_lin) if pulse else None))

    def curtain(self, line, word):
        """Everything fades out (to the outro)."""
        self.curt = self.c("curtain to the outro", line, word, 1, 0.8, e_io)

    def outro_line(self, text, line, word, occ, y, size, color):
        self.outro_lines = getattr(self, "outro_lines", [])
        self.outro_lines.append(dict(text=text, cu=self.c(f"outro: {text}", line, word, occ, 0.45, e_back), y=y, size=size, color=color))

    def outro_text(self, text, sub, line, word):
        self.outro_t = getattr(self, "outro_t", [])
        self.outro_t.append(dict(text=text, sub=sub, cu=self.c("outro: comment prompt", line, word, 1, 0.5, e_back)))

    def hl(self, n, line, word, occ=1):
        """The box glows (indicate) for ~1 s: layers lighting in the recap."""
        cu = self.c(f"indicate {n}", line, word, occ, 1.0, e_lin)
        self.hls = getattr(self, "hls", [])
        self.hls.append((n, cu))

    # ------------------------------------------------------------------ sound
    def events(self):
        """(time, kind, name) for audio_mix: the approved ch1-2 effects (audio_mix.events) plus one per cue of chapters 3-10."""
        import audio_mix
        ev = audio_mix.events(self)
        at = lambda cu: cu.word_t - 0.025 if hasattr(cu, "word_t") else cu.t0 + 0.5 * cu.dur
        new = []                                                      # in priority order: see the spacing rule below
        add = lambda cu, name: new.append((at(cu), "sfx", name))
        for *_, card_, _shrink, _out in self.chcards:                 # chapter cards: sting + chime, like cards 1 and 2
            ev += [(card_.t0, "sting", ""), (card_.t0 + 0.05, "sfx", "chime")]
        for _key, inn, _out in self.anss:
            add(inn, "ding")
        for s in self.stamps:
            add(s["inn"], "stamp")
        for s in self.shots:
            add(s["inn"], "enter")
        for q in self.qs:
            add(q["inn"], "pop")
        for cd in self.codes:
            add(cd["inn"], "type")
            for cu, _lines, _call in cd["focus"]:
                add(cu, "highlight")
        for b in self.boards:
            add(b["inn"], "flip")
            for it in b["items"]:
                for k in ("cu", "cu2"):
                    if k in it and it[k] is not b["inn"]:
                        add(it[k], "pop")
        for _n, cu in getattr(self, "hls", []):
            add(cu, "highlight")
        for f in getattr(self, "focuses", []):
            add(f["inn"], "highlight")
        for ln in getattr(self, "outro_lines", []) + getattr(self, "outro_t", []):
            add(ln["cu"], "pop")
        for n in self.nin:                                            # boxes added to the diagram in chapters 3-10
            for cu in self.nin[n]:
                if cu.name.startswith(("node ", "recap group")):
                    add(cu, "soft")
        for ch in self.chips:
            add(ch["inn"], "soft")
        taken = [t for t, *_ in ev]
        for t, kind, name in new:                                     # never two effects within 0.25 s: the first listed wins
            if all(abs(t - u) >= 0.25 for u in taken):
                ev.append((t, kind, name)); taken.append(t)
        return sorted(ev)

    # ------------------------------------------------------------------ overlay ops
    def q(self, text, line, word, out, occ=1):
        self.qs.append(dict(text=text, inn=self.c("question card", line, word, occ, 0.5), out=self.until(out, "question out")))

    def stamp(self, label, color, line, word, out, pos=(W / 2, H / 2), size=100, angle=-6, occ=1, scrim=False):
        self.stamps.append(dict(label=label, color=color, inn=self.c(f"stamp {label}", line, word, occ, 0.5, e_lin), out=self.until(out, "stamp out"),
                                pos=pos, size=size, angle=angle, scrim=scrim))

    def board(self, kind, title, items, line, word, out, occ=1, **kw):
        """items: dicts with label, sub, icon, layer, line, word (+occ), val ... ; each item gets its own cue."""
        b = dict(kind=kind, title=title, kw=kw, inn=self.c(f"board {title}", line, word, occ, 0.5, e_io), out=self.until(out, f"board {title} out"), items=[])
        for i, it in enumerate(items):
            it = dict(it)
            if "line" in it:
                it["cu"] = self.c(f"{title}: {it.get('label', i)}", it["line"], it["word"], it.get("occ", 1), it.get("dur", 0.4), it.get("fn", e_back))
            else:
                it["cu"] = b["inn"]
            if "line2" in it:
                it["cu2"] = self.c(f"{title}: {it.get('label', i)} (2)", it["line2"], it["word2"], it.get("occ2", 1), 0.5, e_io)
            b["items"].append(it)
        self.boards.append(b)
        return b

    def code_block(self, key, src, lang, in_, out, focus, caption="", cps=70.0, x=110, y=150, size=34, lead=0.9):
        """focus: [(line, word, {code lines}, callout[, occ])]. Typing starts `lead` s before the panel's cue so lines are typed in time."""
        inn = self.until(in_, f"code {key} in")
        cd = CB.Code(src, lang, x, y, size=size)
        foc = []
        for f in focus:
            ln, w, lines, call = f[:4]
            foc.append((self.c(f"code {key} focus: {call}", ln, w, f[4] if len(f) > 4 else 1, 0.35, e_io), set(lines), call))
        self.codes.append(dict(key=key, code=cd, inn=inn, out=self.until(out, f"code {key} out"), focus=foc, caption=caption, cps=cps, t0=inn.t0 - lead))

    def ans(self, key, in_spec, out_spec):
        """The interview-answer card (texts: CARDS in scenes.py = storyboard.md)."""
        self.anss.append((key, self.until(in_spec, f"interview answer card {key}"), self.until(out_spec, f"interview answer card {key} out")))

    def shot(self, n, line, word, out, occ=1):
        f = SHOT_DIR / f"shot{n}.json"
        d = None
        if f.exists():
            found = json.loads(f.read_text())["dir"]           # null: the render failed, draw the 2D stand-in
            d = Path(found) if found else None
        else:
            self.missing_shots.append(n)
        self.shots.append(dict(n=n, dir=d, inn=self.c(f"3D shot {n}", line, word, occ, 0.5, e_io), out=self.until(out, f"3D shot {n} out"), cache={}))

    def chapter(self, n, title, first_line, prev_line):
        built, built_e = self.built_n, self.built_e
        fly, card, shrink, out = self._chapter(n, self.E(prev_line), self.S(first_line))
        self.chcards.append((str(n), title, fly, card, shrink, out))
        g = M.Camera([(fly.t0, 2150, 560, 0.82, 0.0, "smooth"), (fly.t0 + 0.8, 1300, 580, 0.8, 0.0, "smooth")])
        self.ghost.append((fly, g, set(built), set(built_e)))
        return fly

    def camera(self, spec, x, y, z):
        self.cam_keys.append((self.at_time(spec), x, y, z, 0.0, "smooth"))

    def _camera_full(self):
        base = list(self.cam.keys)[:-1]                              # drop the final hold of the approved ch2 camera
        last = base[-1]
        ks = sorted(self.cam_keys, key=lambda k: k[0])
        ks = [k for k in ks if k[0] > last[0] + 0.2]
        self.cam = M.Camera(base + ks + [(self.dur, ks[-1][1], ks[-1][2], ks[-1][3], 0.0, "smooth")])

    # ------------------------------------------------------------------ drawing (extends the approved Preview)
    def draw_world_chips(self, c, t, dim):
        super().draw_world_chips(c, t, dim)
        al = 1 - 0.7 * dim
        for b in self.bands:
            a = b["inn"].p(t) * (1 - b["out"].p(t))
            if a > 0.01:
                xs = [D.pos(n)[0] for n in b["nodes"]]; ys = [D.pos(n)[1] for n in b["nodes"]]
                pad_x, pad_y = D.NW / 2 + 30, D.NH / 2 + 30
                D.draw_layer_bg(c, b["layer"], a * al, (min(xs) - pad_x, min(ys) - pad_y, max(xs) - min(xs) + 2 * pad_x, max(ys) - min(ys) + 2 * pad_y))
        for n, cu in getattr(self, "hls", []):
            if cu.on(t) and cu.raw(t) < 1:
                k = math.sin(math.pi * cu.raw(t))
                x, y = D.pos(n)
                rrect(c, x - D.NW / 2, y - D.NH / 2, D.NW, D.NH, 22, None, LAYER[D.NODES[n][3]], al * k, 5, glow=k, glow_color=LAYER[D.NODES[n][3]])
        for cp in getattr(self, "copyset", []):
            a = cp["inn"].p(t) * (1 - cp["out"].p(t))
            if a > 0.01:
                x, y = D.pos(cp["n"]); col = LAYER[D.NODES[cp["n"]][3]]
                c.save()
                hole = skia.Path(); hole.addRoundRect(skia.Rect.MakeXYWH(x - D.NW / 2, y - D.NH / 2, D.NW, D.NH), 22, 22)
                c.clipPath(hole, skia.ClipOp.kDifference, True)
                for i in (2, 1):
                    o = 16 * i * a
                    rrect(c, x - D.NW / 2 + o, y - D.NH / 2 + o, D.NW, D.NH, 22, PANEL, col, al * a * (0.9 - 0.25 * i), 2.6)
                c.restore()
        for d in self.dotsets:
            self.draw_dots(c, t, d, al)
        for p in self.pkts:
            if p["cu"].on(t):
                k = p["cu"].raw(t)
                if 0 < k < 1:
                    (x0, y0), (x1, y1) = D.route(p["a"], p["b"])
                    x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
                    col = p["color"] or LAYER[D.NODES[p["a"]][3]]
                    r = p["r"]
                    c.drawCircle(x, y, r * 2.1, paint(col, 0.35 * al, blur=7)); c.drawCircle(x, y, r, paint(col, al))
                    c.drawCircle(x, y, r * 0.45, paint("#FFFFFF", 0.9 * al))
        for ch in self.chips:
            a = ch["inn"].p(t) * (1 - (ch["out"].p(t) if ch["out"] else 0.0))
            if a > 0.01:
                x, y = D.pos(ch["at"])
                pill(c, x + ch["dx"], y + ch["dy"], ch["text"], LAYER[ch["layer"]] if ch["layer"] in LAYER else ch["layer"], al * a, ch["size"],
                     icon_name=ch["icon"], left=ch["left"])

    def draw_dots(self, c, t, d, al):
        a = d["inn"].p(t) * (1 - d["out"].p(t))
        if a <= 0.01:
            return
        x0, y0 = D.pos(d["near"])
        x0 += d["dx"]; y0 += d["dy"]
        lit = d["lit"].p(t) if d["lit"] else 0.0
        col = LAYER["knowledge"]
        cents = [(-120, 6), (110, -10), (30, 56)][:d["k"]]
        for i in range(d["n"]):
            cx, cy = cents[i % len(cents)]
            ang = noise(i * 2.3) * 6.283; rad = 14 + 40 * noise(i * 5.1)
            px, py = x0 + cx + rad * math.cos(ang) * 1.3, y0 + cy + rad * math.sin(ang)
            k = clamp(d["inn"].p(t) * 1.4 - 0.05 * i)
            top = i % len(cents) == 1 and lit > 0
            c.drawCircle(px, py, (7 + 5 * (lit if top else 0)) * k, paint(col if not top else "#FFFFFF", al * a * (0.55 + 0.45 * (lit if top else 0))))
            if top:
                c.drawCircle(px, py, 18 * lit, paint(col, 0.4 * al * a * lit, blur=6))

    def draw_overlays(self, c, t):
        k = clamp((t - (self.tl.end - 20.8)) / 0.6)                 # last 20 s: the corner for YouTube's end-screen cards is calm
        if k > 0:
            c.drawRect(skia.Rect.MakeLTRB(W * 0.52, H * 0.52, W + 80, H + 80), paint(BG, k, blur=14))
        super().draw_overlays(c, t)
        for b in self.boards:
            self.draw_board(c, t, b)
        for cd in self.codes:
            self.draw_code(c, t, cd)
        for s in self.shots:
            self.draw_shot(c, t, s)
        for q in self.qs:
            self.draw_q(c, t, q)
        for s in self.stamps:
            self.draw_stamp(c, t, s)
        for f_ in getattr(self, "focuses", []):
            self.draw_focus(c, t, f_)
        for key, i, o in self.anss:
            self.answer_card(c, t, key, i, o)
        for num, title, fly, card, shrink, out in self.chcards:
            self.chapter_card(c, t, num, title, fly, card, shrink, out)
        if getattr(self, "curt", None) is not None and self.curt.p(t) > 0.001:
            c.drawRect(FULL, paint(BG, self.curt.p(t)))
            self.draw_outro(c, t)

    def draw_focus(self, c, t, f_):
        a = f_["inn"].p(t) * (1 - f_["out"].p(t))
        if a <= 0.01:
            return
        c.drawRect(FULL, paint(BG, 0.88 * a))                       # the rest of the diagram dims
        c.save(); c.concat(self.world_matrix(self.cam, t))
        pk = 0.0
        if f_["pulse"] is not None and f_["pulse"].on(t):
            pk = 0.5 - 0.5 * math.cos(2 * math.pi * 3 * f_["pulse"].raw(t))
        for e in f_["edges"]:
            D.draw_edge(c, e, 1.0, a, hl=pk)
            D.flow(c, e, t, a)
        for n in f_["nodes"]:
            D.draw_node(c, n, 1.0, hl=max(pk, 0.35 * a), a=a)
        c.restore()

    def draw_outro(self, c, t):
        for o in getattr(self, "outro_t", []):
            k = o["cu"].p(t)
            ol = getattr(self, "outro_lines", [])
            if ol:
                k *= 1 - ol[0]["cu"].p(t)
            if k <= 0.01:
                continue
            c.save(); c.translate(0, (1 - k) * 40)
            icon(c, "message-square", 220, 360, 110, LAYER["core"], k, 2.8)
            f = font(104, "Bold")
            for j, r in enumerate(wrap(o["text"], 104, 1100, "Bold")):
                c.drawString(r, 340, 330 + j * 120, f, paint(TEXT, k))
            pill(c, 340, 330 + 120 * len(wrap(o["text"], 104, 1100, "Bold")) + 20, o["sub"], LAYER["warn"], k, 44, icon_name="message-square", left=True)
            c.restore()
        for ln in getattr(self, "outro_lines", []):
            k = ln["cu"].p(t)
            if k > 0.01:
                self.kword(c, ln["text"], 140, ln["y"], ln["size"], ln["color"], k, "Bold")

    def ov_orbit(self, c, t):
        """The preview's labelled stand-in never shows in the full video: shot 1 (chapters_full) takes its place."""

    # ---- question / stamp
    def draw_q(self, c, t, q):
        a = q["inn"].p(t) * (1 - q["out"].p(t))
        if a <= 0.01:
            return
        k = q["inn"].p(t)
        c.drawRect(FULL, paint(BG, 0.80 * a))
        c.save()
        c.translate(W / 2, 470); c.scale(0.9 + 0.1 * k, 0.9 + 0.1 * k)
        card(c, -640, -150, 1280, 300, a, LAYER["warn"], PANEL, 34, 4, glow=0.35, glow_color=LAYER["warn"])
        c.drawCircle(-540, 0, 56, paint(LAYER["warn"], 0.2 * a)); text(c, "?", -540, 36, 96, LAYER["warn"], "Bold", "center", a)
        rows = wrap(q["text"], 76, 960, "Bold")
        for i, r in enumerate(rows):
            text(c, r, -440, -14 + i * 90 - (len(rows) - 1) * 40 + 20, 76, TEXT, "Bold", a=a)
        c.restore()

    def draw_stamp(self, c, t, s):
        k = s["inn"].p(t)
        a = 1 - s["out"].p(t)
        if k <= 0 or a <= 0.01:
            return
        if s["scrim"]:
            c.drawRect(FULL, paint(BG, 0.55 * clamp(k * 3) * a))
        if a < 1:
            c.saveLayer(None, skia.Paint(Alphaf=a))
        stamp(c, s["label"], s["pos"][0], s["pos"][1], k, s["color"], s["size"], s["angle"])
        if a < 1:
            c.restore()

    # ---- code blocks (the SAME renderer and look as code 1)
    def draw_code(self, c, t, cd):
        a = cd["inn"].p(t) * (1 - cd["out"].p(t))
        if a <= 0.01:
            return
        code = cd["code"]
        cur = None
        for cu, lines, call in cd["focus"]:
            if cu.on(t):
                cur = (cu, lines, call)
        focus, fk = (cur[1], cur[0].p(t)) if cur else (None, 0.0)
        c.drawRect(FULL, paint(BG, 0.995 * a))
        c.save(); c.translate((1 - a) * -40, 0)
        CB.draw(c, code, cd["t0"] + max(0.0, t - cd["t0"]), cd["t0"], cd["cps"], focus, fk, a)
        c.restore()
        r = code.rect()
        if cur:
            i = [f[0] for f in cd["focus"]].index(cur[0])
            ln = min(cur[1])
            lh = code.lh
            y = code.y + ln * lh - 0.30 * lh
            c.drawRect(skia.Rect.MakeXYWH(r.left(), y - lh * 0.55, r.width(), lh * 1.1), paint(LAYER["knowledge"], 0.18 * a * clamp(fk * 2), blur=14))
            c.drawRect(skia.Rect.MakeXYWH(r.left(), y - lh * 0.5, 5, lh), paint(LAYER["knowledge"], a))
            end_x = code.gx + len(code.src.split("\n")[ln - 1]) * code.cw
            lx = max(r.right() + 36, end_x + 150)
            ck = fk
            arrow_between(c, (lx - 6 + (1 - ck) * 40, y), (end_x + 26, y), LAYER["knowledge"], clamp(ck * 1.3), a)
            pill(c, lx + (1 - ck) * 40, y, cur[2], LAYER["knowledge"], a * clamp(ck * 1.5), 30, left=True)
        if cd["caption"]:
            text(c, cd["caption"], r.left() + 24, r.bottom() + 70, 36, TEXT2, "Regular", a=a)

    # ---- Blender shots
    def draw_shot(self, c, t, s):
        a = s["inn"].p(t) * (1 - s["out"].p(t))
        if a <= 0.01:
            return
        c.drawRect(FULL, paint(BG, 0.97 * a))
        if s["dir"] is None:
            self.draw_shot_2d(c, t, s, a)
            return
        n = int(json.loads((s["dir"] / "anchors.json").read_text())["frames"]) if "n" not in s["cache"] else s["cache"]["n"]
        s["cache"]["n"] = n
        k = clamp((t - s["inn"].t0) / max(0.5, s["out"].t0 - s["inn"].t0))
        f = min(n, max(1, int(k * (n - 1)) + 1))
        if s["cache"].get("f") != f:
            s["cache"] = {"n": n, "f": f, "img": skia.Image.open(str(s["dir"] / f"f_{f:04d}.png"))}
        c.drawImageRect(s["cache"]["img"], skia.Rect.MakeXYWH(0, 0, W, H), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=a))

    def draw_shot_2d(self, c, t, s, a):
        """The 2D stand-in for a shot Blender could not render: its parts in a row, a dot travelling through them."""
        labels = SHOTS_2D[s["n"]]
        k = clamp((t - s["inn"].t0) / max(0.5, s["out"].t0 - s["inn"].t0))
        xs = [W / 2 + (i - (len(labels) - 1) / 2) * 340 for i in range(len(labels))]
        c.drawLine(xs[0], H / 2, xs[-1], H / 2, paint(LAYER["core"], 0.6 * a, 4))
        for i, (x, label) in enumerate(zip(xs, labels)):
            lit = clamp(1 - abs(k * (len(labels) - 1) - i))
            card(c, x - 140, H / 2 - 80, 280, 160, a, LAYER["core"], PANEL, 26, 3 + 3 * lit, glow=0.4 * lit,
                 glow_color=LAYER["core"], idle=False)
            text(c, label, x, H / 2 + 12, 34, TEXT, "SemiBold", "center", a)
        c.drawCircle(xs[0] + (xs[-1] - xs[0]) * k, H / 2 + 130, 14, paint(LAYER["knowledge"], a))

    # ------------------------------------------------------------------ boards
    def draw_board(self, c, t, b):
        a = b["inn"].p(t) * (1 - b["out"].p(t))
        if a <= 0.01:
            return
        c.drawRect(FULL, paint(BG, 0.995 * a))
        if b["title"]:
            text(c, b["title"], W / 2, 170, 50, TEXT2, "SemiBold", "center", a)
        getattr(self, "bd_" + b["kind"])(c, t, b, a)

    @staticmethod
    def _col(it, default="core"):
        return LAYER.get(it.get("layer", default), it.get("layer", default))

    def bd_tiles(self, c, t, b, a):
        its = b["items"]
        n = len(its)
        w = min(400, (W - 240) // n - 30)
        gap = 40
        x0 = W / 2 - (n * w + (n - 1) * gap) / 2 + w / 2
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            col = self._col(it)
            c.save(); c.translate(x0 + i * (w + gap), 520); c.scale(0.8 + 0.2 * k, 0.8 + 0.2 * k)
            card(c, -w / 2, -200, w, 400, a * (0.3 + 0.7 * k), col if k > 0.01 else LINE, PANEL, 32, 4, glow=0.4 * k, glow_color=col)
            icon(c, it.get("icon", "circle"), 0, -80, 120, col, a * (0.3 + 0.7 * k), 2.6)
            for j, r in enumerate(wrap(it["label"], 48, w - 40, "Bold")[:2]):
                text(c, r, 0, 40 + j * 56, 48, TEXT, "Bold", "center", a * (0.3 + 0.7 * k))
            if it.get("sub"):
                for j, r in enumerate(wrap(it["sub"], 32, w - 40, "Regular")[:2]):
                    text(c, r, 0, 150 + j * 40, 32, TEXT2, "Regular", "center", a * k)
            c.restore()
        if b["kw"].get("foot"):
            fc = b["kw"]["foot"]
            if fc["cu"].on(t):
                pill(c, W / 2, 860, fc["text"], self._col(fc, "warn"), a * fc["cu"].p(t), 42, icon_name=fc.get("icon"))

    def bd_list(self, c, t, b, a):
        its = b["items"]
        y0 = b["kw"].get("y0", 330)
        rowh = b["kw"].get("rowh", 118)
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            if k <= 0.01:
                continue
            col = self._col(it, "tools")
            y = y0 + i * rowh
            c.save(); c.translate((1 - k) * -60, 0)
            card(c, 330, y - 48, 1260, 96, a * k, col, PANEL, 26, 3, glow=0.2 * k, glow_color=col)
            icon(c, it.get("icon", "circle-check"), 400, y, 56, col, a * k, 2.6)
            text(c, it["label"], 470, y + 17, 50, TEXT, "SemiBold", a=a * k)
            if it.get("sub"):
                text(c, it["sub"], 1550, y + 14, 36, TEXT2, "Regular", "right", a * k, mono=it.get("mono", False))
            if it.get("strike") and it.get("cu2") is not None and it["cu2"].on(t):          # struck out / masked
                s = it["cu2"].p(t)
                c.drawLine(380, y, 380 + (1200) * s, y, paint(LAYER["security"], a, stroke=7))
            c.restore()

    def bd_flow(self, c, t, b, a):
        its = b["items"]
        n = len(its)
        bw = min(380, (W - 160) // n - 70)
        gap = (W - 160 - n * bw) / max(1, n - 1) if n > 1 else 0
        y = b["kw"].get("y", 520)
        xs = [80 + bw / 2 + i * (bw + gap) for i in range(n)]
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            col = self._col(it)
            if i and k > 0.01:
                arrow_between(c, (xs[i - 1] + bw / 2 + 8, y), (xs[i] - bw / 2 - 12, y), col, clamp(k * 1.4), a)
            if k <= 0.01:
                continue
            cnt = it.get("count", 1)
            c.save(); c.translate(xs[i], y); c.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
            for j in range(cnt):
                off = (j - (cnt - 1) / 2) * 34 * (1 if cnt > 1 else 0)
                card(c, -bw / 2 + off, -110 + abs(off) * 0.25, bw - (0 if cnt == 1 else 40), 220, a * k, col, PANEL, 26, 3.5, glow=0.3 * k, glow_color=col, idle=False)
            icon(c, it.get("icon", "file-text"), 0, -52, 70, col, a * k, 2.6)
            lsz = design.fit_size(it["label"], bw - 70, 40, 30, "Bold")
            text(c, it["label"], 0, 30, lsz, TEXT, "Bold", "center", a * k)
            if it.get("sub"):
                text(c, it["sub"], 0, 200, 32, col, "SemiBold", "center", a * k, mono=it.get("mono", False))
            c.restore()

    def bd_bars(self, c, t, b, a):
        its = b["items"]
        y0 = b["kw"].get("y0", 360)
        rowh = b["kw"].get("rowh", 130)
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            if k <= 0.01:
                continue
            col = self._col(it, "obs")
            y = y0 + i * rowh
            text(c, it["label"], 560, y + 16, 46, TEXT, "SemiBold", "right", a * k)
            c.drawRoundRect(skia.Rect.MakeXYWH(600, y - 28, 900, 56), 20, 20, paint(LINE, 0.5 * a * k))
            grow = e_out(clamp((t - it["cu"].t0) / 0.9))
            c.drawRoundRect(skia.Rect.MakeXYWH(600, y - 28, max(30, 900 * it["val"] * grow), 56), 20, 20, paint(col, a * k))
            if it.get("sub"):
                text(c, it["sub"], 1540, y + 14, 40, col, "Bold", a=a * k)

    def bd_window(self, c, t, b, a):
        """The context window: a box that fills with pages until they spill out."""
        its = b["items"]
        cap = b["kw"].get("cap", 6)
        cx, cy, w, h = W / 2, 560, 900, 520
        over = sum(1 for it in its if it["cu"].on(t)) > cap
        col = LAYER["security"] if over else LAYER["knowledge"]
        card(c, cx - w / 2, cy - h / 2, w, h, a, col, PANEL, 34, 5, glow=0.4, glow_color=col, idle=False)
        text(c, "CONTEXT WINDOW", cx, cy - h / 2 - 30, 44, col, "Bold", "center", a)
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            if k <= 0.01:
                continue
            r_, c_ = divmod(i, 5)
            inside = i < cap
            x = cx - 340 + c_ * 170 + (0 if inside else (60 if i % 2 else -60))
            y = cy - 160 + r_ * 150 + (0 if inside else 0)
            if not inside:
                x = cx + (w / 2 + 140 + (i - cap) * 90) * (1 if i % 2 else -1) * 0.8
                y = cy - 100 + (i - cap) * 90
            c.save(); c.translate(x, y - (1 - k) * 160); c.rotate((0 if inside else (12 if i % 2 else -12)) * k)
            icon(c, "file-text", 0, 0, 96, col if not inside else LAYER["knowledge"], a * k, 2.4)
            c.restore()
        if over:
            pill(c, cx, cy + h / 2 + 70, "TOO MUCH TO READ AT ONCE", LAYER["security"], a, 40, icon_name="triangle-alert")

    def bd_reorder(self, c, t, b, a):
        its = b["items"]
        y0, rowh = 340, 130
        sw = b["kw"]["swap"]
        k = e_io(clamp((t - sw.t0) / 0.8)) if sw.on(t) else 0.0
        for i, it in enumerate(its):
            ka = it["cu"].p(t)
            if ka <= 0.01:
                continue
            slot = it["to"] * k + i * (1 - k)
            y = y0 + slot * rowh
            col = self._col(it, "knowledge")
            best = it["to"] < 2
            card(c, 420, y - 52, 1080, 104, a * ka, col if (k < 0.5 or best) else LINE, PANEL, 26, 3.5, glow=0.35 * (k if best else 0), glow_color=col, idle=False)
            icon(c, "file-text", 490, y, 56, col, a * ka, 2.4)
            text(c, it["label"], 550, y + 17, 46, TEXT, "SemiBold", a=a * ka)
            text(c, it["sub"], 1460, y + 14, 38, TEXT2, "Regular", "right", a * ka)

    def bd_table(self, c, t, b, a):
        its = b["items"]
        y0, rowh = 340, 120
        text(c, "QUESTION", 420, 285, 38, TEXT2, "SemiBold", a=a); text(c, "EXPECTED", 1180, 285, 38, TEXT2, "SemiBold", a=a)
        for i, it in enumerate(its):
            k = it["cu"].p(t)
            if k <= 0.01:
                continue
            y = y0 + i * rowh
            col = self._col(it, "obs")
            card(c, 360, y - 46, 1300, 92, a * k, LINE, PANEL, 24, 3, idle=False)
            text(c, it["label"], 400, y + 15, 42, TEXT, "SemiBold", a=a * k)
            text(c, it["sub"], 1160, y + 15, 42, col, "SemiBold", a=a * k)
            if it.get("cu2") is not None and it["cu2"].on(t):
                s = it["cu2"].p(t)
                icon(c, "circle-check", 1612, y, 64 * (0.6 + 0.4 * s), LAYER["tools"], a * s, 3.0)

    def bd_answer(self, c, t, b, a):
        its = b["items"]
        k = b["inn"].p(t)
        c.save(); c.translate(W / 2, 500); c.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k)
        card(c, -700, -250, 1400, 500, a, LAYER["tools"], PANEL, 34, 3.5, glow=0.25, glow_color=LAYER["tools"])
        pill(c, -430, -200, b["kw"].get("tag", "THE AGENT'S ANSWER"), LAYER["core"], a, 30, icon_name="message-square")
        for j, r in enumerate(wrap(b["kw"]["text"], 56, 1240, "SemiBold")):
            text(c, r, -640, -90 + j * 72, 56, TEXT, "SemiBold", a=a)
        for it in its:
            if it["cu"].on(t):
                pill(c, -640, 150, it["label"], self._col(it, "knowledge"), a * it["cu"].p(t), 38, icon_name=it.get("icon", "link"), left=True)
        c.restore()

    def bd_quiz(self, c, t, b, a):
        """Quiz card + the 3 second timer ring."""
        k = b["inn"].p(t)
        c.save(); c.translate(W / 2, 430); c.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k)
        card(c, -760, -230, 1520, 460, a, LAYER["warn"], PANEL, 34, 4, glow=0.35, glow_color=LAYER["warn"])
        pill(c, -480, -180, "QUIZ", LAYER["warn"], a, 34, icon_name="info")
        for j, r in enumerate(wrap(b["kw"]["text"], 56, 1400, "Bold")):
            text(c, r, -700, -70 + j * 74, 56, TEXT, "Bold", a=a)
        c.restore()
        tm = b["kw"].get("timer")
        if tm is not None and tm.on(t):
            p = clamp((t - tm.t0) / b["kw"].get("timer_dur", 3.0))
            cx, cy, r = W / 2, 830, 96
            c.drawCircle(cx, cy, r, paint(LINE, a, stroke=12))
            ring = skia.Path(); ring.addArc(skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), -90, 360 * (1 - p))
            c.drawPath(ring, paint(LAYER["warn"], a, stroke=12))
            text(c, str(max(1, math.ceil(b["kw"].get("timer_dur", 3.0) * (1 - p)))), cx, cy + 28, 84, TEXT, "Bold", "center", a)

    def bd_cards(self, c, t, b, a):
        """Free text cards stacked (email card, source card): items = card lines."""
        its = b["items"]
        k = b["inn"].p(t)
        col = LAYER.get(b["kw"].get("layer", "security"), "#F0575C")
        c.save(); c.translate(W / 2, b["kw"].get("y", 500)); c.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k)
        hh = b["kw"].get("h", 460)
        card(c, -700, -hh / 2, 1400, hh, a, col, PANEL, 34, 3.5, glow=0.25, glow_color=col)
        if b["kw"].get("tag"):
            pill(c, -640, -hh / 2 + 52, b["kw"]["tag"], col, a, 30, icon_name=b["kw"].get("tag_icon", "mail"), left=True)
        y = -hh / 2 + 150
        for it in its:
            if it["cu"].on(t):
                kk = it["cu"].p(t)
                for j, r in enumerate(wrap(it["label"], it.get("size", 52), 1260, it.get("weight", "SemiBold"))):
                    text(c, r, -640, y + j * (it.get("size", 52) * 1.3), it.get("size", 52), it.get("color", TEXT), it.get("weight", "SemiBold"), a=a * kk,
                         mono=it.get("mono", False))
                y += len(wrap(it["label"], it.get("size", 52), 1260, it.get("weight", "SemiBold"))) * it.get("size", 52) * 1.3 + 30
        c.restore()
