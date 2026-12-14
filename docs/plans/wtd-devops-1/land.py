"""LAND times (owner, 2026-12-11): a viewer sees an action when it LANDS, not when it starts. For every cue in a scene this
returns how long after its start it lands:
  - Stick pointing (any pose with an aim): when the pointer/finger tip first comes within 10 px of where it settles
    (simulated with the renderer's own Stick at 120 fps; "settles" = just before Stick's next pose or move);
  - Stick poses without an aim (think, aha, thumbs-up): when the arm is 90% of the way (spring over stick.ARM_DUR);
  - Stick hops: when the feet are back on the ground (the hop's duration);
  - kinetic text and the cards' label slams: when the slam has settled (scale within 2% of 1, fully opaque);
  - diagram actions (the board's "ev"): when the element is half visible: inside its own pixels (the scene rendered
    with and without that cue differ exactly there), half way from the frame before the cue to its look 0.6 s later
    (360x640, 60 fps);
  - labels drawn on the Blender shots: 90% faded in (io over 0.35 s, paperexp.shot_overlay);
  - Blender frame cues: from the keyframes in render/blender3d.py (dissolve: alpha over 16 frames -> half at +8; glow:
    ramps from 6 frames before -> half at -3; pops: scale over 6 frames -> +3; pods appear over 4 frames -> +2;
    the failing node turns red over 6 frames -> +3; the camera pull-back over 30 frames -> +15);
  - sounds: 0 (heard when they start).
apply(scenes, timings) moves every cue's start so that it lands TARGET s from its word (inside the rule -0.10..+0.05)."""
import copy, json, math, sys
from pathlib import Path
import numpy as np, skia
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
from exposit.render import engine, paperexp as PE, stick as ST, blender3d
from exposit.render.design import spring, ease_in_out

TH = "paper-explainer"
TARGET = -0.025                       # land 25 ms before the word starts: the middle of -0.10..+0.05
TOL_PX = 14.0                         # pointer tip counts as landed within this many px (10 px made the s6 "CPU" pointer bimodal: the idle sway moved the tip in and out of the circle, so its land jumped 0.2 s)
FRAME3D = {"dissolve_f": 8, "glow_f": -3, "pop_f": 3, "sched_f": 2, "scale_f": 6, "fail_f": 3, "pull_f": 15}
CACHE = H / "out" / "land_cache.json"


def _first(fn, ok, step=1 / 1000, limit=2.0):
    """The first x in [0, limit] from which ok(fn(x)) holds until the limit."""
    xs = np.arange(0, limit + step, step)
    good = [ok(fn(x)) for x in xs]
    for i in range(len(xs)):
        if all(good[i:]):
            return float(xs[i])
    return limit


# constants of the 2D animations (paperexp.kinetic / panel / shot_overlay, stick.ARM_DUR)
TEXT = _first(lambda x: (min(1.0, x / 0.32 * 2.5), 0.55 + 0.45 * spring(min(1.0, x / 0.32), 2.2)),
              lambda v: v[0] >= 1.0 and abs(v[1] - 1) <= 0.02)
SLAM = _first(lambda x: 1.9 - 0.9 * spring(min(1.0, x / 0.38), 1.3), lambda v: abs(v - 1) <= 0.02)
LABEL3D = _first(lambda x: ease_in_out(min(1.0, x / 0.35)), lambda v: v >= 0.9)
POSE90 = next(x for x in np.arange(0, 1, 1 / 1000) if spring(x / ST.ARM_DUR, 1.9) >= 0.9)


class _Sh:
    """What paperexp's Ctx needs from a scene: its spec, cue times and duration."""
    def __init__(self, spec, timing):
        self.sc = engine.Scene(spec, timing, TH)
        self.sp, self.dur = spec, self.sc.dur
        self.timing, self.pad0 = dict(timing, wav=None), self.sc.pad0     # paperexp.Ctx lip-flap needs these (tip positions do not)

    def at(self, cue, default=0.0):
        v = self.sc.cue_time(cue)
        return default if v is None else v


def flat(sp):
    """The 2D spec (a Blender shot's fallback): never starts Blender."""
    return dict(blender3d.fallback_spec(sp), theme=TH) if sp.get("treatment") == "blender3d" else dict(sp, theme=TH)


def stick_lands(sp, timing):
    """{act index: seconds from its start to its land} for every Stick act."""
    fs = flat(sp)
    sh = _Sh(fs, timing)
    cx = PE.Ctx(sh)
    st = cx.stick
    surf = skia.Surface(8, 8)                  # tip coordinates do not depend on the canvas; tiny = fast
    c = surf.getCanvas()
    acts = (fs.get("stick") or {}).get("acts", [])
    keys = sorted(k[0] for k in st.keys)
    out = {}
    for i, a in enumerate(acts):
        t0 = sh.at(a["at"], 0.0)
        if "hop" in a:
            out[i] = float(a.get("dur", 0.42))
            continue
        if "pose" not in a:
            out[i] = 0.0
            continue
        moves = [m[0] - 0.12 for m in st.moves if m[0] - 0.12 > t0 + 1e-6]   # a hop squashes 0.12 s before it
        t_end = min([k for k in keys if k > t0 + 1e-6] + moves + [t0 + 1.2])
        ts = np.arange(t0, t_end, 1 / 120)

        def tip(t):
            c.save(); an = st.draw(c, float(t)); c.restore()
            return an.get("tip")
        tips = [tip(t) for t in ts]
        if a.get("aim") is not None and all(p is not None for p in tips[-3:]):
            end = np.array(tips[-1])
            d = [np.inf if p is None else float(np.hypot(*(np.array(p) - end))) for p in tips]
            j = next(j for j in range(len(d)) if d[j] <= TOL_PX)
            out[i] = float(ts[j] - t0)
        else:
            out[i] = POSE90
    return out


def _render(tr, t, w=360, h=640):
    surf = skia.Surface(w, h)
    engine.draw_frame(surf.getCanvas(), tr, t, w, h, False)
    a = np.zeros((h, w, 4), dtype=np.uint8)
    surf.readPixels(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), a)
    return a[..., :3].astype(np.int16)


DIAG_FIN = 0.6                         # a diagram element's "final" look: 0.6 s after its cue


def diagram_mask(fs, timing, name, t_fin, w=360, h=640):
    """The element's own pixels: where the scene with the cue differs from the scene without it, at t_fin."""
    off = copy.deepcopy(fs)
    off["ev"][name] = {"t": 1e6, "struct": "off"}
    a = engine.build(fs, timing, TH, portrait=True)
    m = np.abs(_render(a, t_fin, w, h) - _render(engine.build(off, timing, TH, portrait=True), t_fin, w, h)).sum(axis=2) > 60
    from scipy import ndimage
    return ndimage.binary_dilation(m, iterations=2), a


def diagram_land(sp, timing, name):
    """Seconds from a diagram cue's start until its element is half visible: inside its own pixels, half way from the
    frame before the cue to its look DIAG_FIN s later (the same measure e2e_sync.py uses)."""
    fs = flat(sp)
    t0 = _Sh(fs, timing).at(fs["ev"][name], None)
    if t0 is None:
        return None
    m, tr = diagram_mask(fs, timing, name, t0 + DIAG_FIN)
    if m.sum() < 20:
        return 0.0                                     # nothing on screen depends on it (e.g. drawn only in 3D)
    pre, fin = _render(tr, t0 - 1 / 60)[m], _render(tr, t0 + DIAG_FIN)[m]
    tot = float(np.abs(fin - pre).mean())
    if tot < 0.5:
        return 0.0
    for k in range(0, int(DIAG_FIN * 60) + 1):
        t = t0 + k / 60
        if 1 - float(np.abs(_render(tr, t)[m] - fin).mean()) / tot >= 0.5:
            return t - t0
    return DIAG_FIN


def diagram_lands(scenes, timings, refresh=False):
    """{sid: {ev name: seconds}}; the durations do not depend on when the cue starts, so they are cached."""
    cache = {} if refresh or not CACHE.exists() else json.loads(CACHE.read_text())
    for sp in scenes:
        for name in (sp.get("ev") or {}):
            key = f"{sp['id']}:{name}"
            if key in cache:
                continue
            at = sp["ev"][name]
            if isinstance(at, dict) and "struct" in at:
                continue
            v = diagram_land(sp, timings[sp["id"]], name)
            cache[key] = None if v is None else round(v, 4)
            print("  land", key, cache[key], flush=True)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1))
    return cache


def land_of(kind, sp, key, sl, dl):
    """Seconds from start to land for one cue (kind as in sync_check)."""
    if kind == "diagram":
        if key in ("lslam", "rslam"):
            return SLAM
        return dl.get(f"{sp['id']}:{key}") or 0.0
    if kind == "text":
        return TEXT
    if kind == "stick":
        return sl[key]
    if kind == "label3d":
        return LABEL3D
    if kind == "frame3d":
        return FRAME3D[key] / 30.0
    return 0.0                                          # sound


def _word_cue(at):
    return isinstance(at, dict) and "word" in at


def apply(scenes, timings, passes=12):
    """Move every word-anchored cue so it LANDS at TARGET from its word. Sounds keep their word (offset 0).
    Blender frame cues (params *_f) move by their keyframe lead. Returns {sid: {act index: land}} of the last pass."""
    dl = diagram_lands(scenes, timings)
    sls, prev = {}, None
    for _ in range(passes):                             # Stick's aim moves with him: repeat until the lands are stable
        for sp in scenes:
            sid, tm = sp["id"], timings[sp["id"]]
            sl = stick_lands(sp, tm)
            sls[sid] = sl
            for tgt in [sp]:
                for k in list((tgt.get("ev") or {})):
                    if _word_cue(tgt["ev"][k]):
                        tgt["ev"][k] = dict(tgt["ev"][k], offset=round(TARGET - land_of("diagram", sp, k, sl, dl), 3))
                for kk in tgt.get("kin", []):
                    if _word_cue(kk["at"]):
                        kk["at"] = dict(kk["at"], offset=round(TARGET - TEXT, 3))
                for i, a in enumerate((tgt.get("stick") or {}).get("acts", [])):
                    if _word_cue(a["at"]) or (isinstance(a["at"], dict) and "w" in a["at"]):
                        src = a["at"] if _word_cue(a["at"]) else {"word": a["at"]["w"], "occurrence": a["at"]["occ"]}
                        a["at"] = dict(src, offset=round(TARGET - sl[i], 3))
                        if "hop" in a and _Sh(flat(sp), tm).at(a["at"], 0.0) < 0.15:
                            # it would have to start before the cut (mid-air on frame 1): Stick starts the scene
                            # where the hop would take him instead
                            tgt["stick"]["x"] = a["hop"]
                            a["drop"] = True
                tgt.get("stick", {})["acts"] = [a for a in tgt.get("stick", {}).get("acts", []) if not a.get("drop")]
            for q in sp.get("cues", []):
                if _word_cue(q["at"]):
                    q["at"] = dict(q["at"], offset=0.0)
            if sp.get("treatment") == "blender3d":
                for l in sp["params"]["paper"].get("labels", []):
                    if _word_cue(l.get("at")):
                        l["at"] = dict(l["at"], offset=round(TARGET - LABEL3D, 3))
                    if _word_cue(l.get("until")):
                        l["until"] = dict(l["until"])
            if sp.get("treatment") == "blender3d":      # the shot's overlay copy follows the scene's cues
                for k in ("pair", "kin", "stick", "ev"):
                    if k in sp:
                        sp["params"]["paper"][k] = copy.deepcopy(sp[k])
            # the 2D fallback is drawn from the same cues
            if "fallback" in sp:
                for k in ("ev", "kin", "stick", "cues"):
                    if k in sp:
                        sp["fallback"][k] = copy.deepcopy(sp[k])
        cur = {k: {i: round(v, 3) for i, v in d.items()} for k, d in sls.items()}
        if cur == prev:
            break
        prev = cur
    for sp in scenes:                                   # a pose whose land flips between passes (it starts while the
        sls[sp["id"]] = _search(sp, timings[sp["id"]])  # previous swing is still moving): search its start directly
    return sls


def _search(sp, tm):
    """For each Stick act that still lands outside -0.10..+0.05: try starts 0..0.6 s before its word and keep the one
    whose land is closest to TARGET."""
    acts = sp["stick"]["acts"]
    sh = lambda: _Sh(flat(sp), tm)
    for i, a in enumerate(acts):
        if not _word_cue(a["at"]):
            continue
        word = sh().at(dict(a["at"], offset=0.0), 0.0)
        err = lambda: sh().at(a["at"], 0.0) + stick_lands(sp, tm)[i] - word
        if -0.10 <= err() <= 0.05:
            continue
        best = None
        for o in np.arange(0.0, -0.6, -1 / 60):
            a["at"] = dict(a["at"], offset=round(float(o), 4))
            e = err()
            if -0.10 <= e <= 0.05 and (best is None or abs(e - TARGET) < abs(best[1] - TARGET)):
                best = (a["at"]["offset"], e)
        if best:
            a["at"] = dict(a["at"], offset=best[0])
        print(f"  search {sp['id']} act {i} ({a.get('pose') or 'hop'}): offset {best[0] if best else 'none fits'}", flush=True)
    if sp.get("treatment") == "blender3d":
        sp["params"]["paper"]["stick"] = copy.deepcopy(sp["stick"])
    if "fallback" in sp:
        sp["fallback"]["stick"] = copy.deepcopy(sp["stick"])
    return stick_lands(sp, tm)
