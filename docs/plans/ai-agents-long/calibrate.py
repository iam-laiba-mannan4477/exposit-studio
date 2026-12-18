"""Pixel-based land check (AGENTS.md section 5: an action lands when it is HALF VISIBLE in its own pixels).
For every word-anchored cue: render the frames around its word at 480x270 twice (normal, and with that cue forced off), take
the pixel difference, and call the cue landed at the first moment the difference reaches half of its maximum. The cue's start
is then shifted so that this moment is 25 ms before the word (rule window -0.10 .. +0.05 s). Shifts are stored in calibration.json.
  calibrate.py --fit     measure, shift, write calibration.json (run twice)
  calibrate.py           verify: write out/sync-table.md (pixel measured) and check the typing of the code lines
Run in the container from /app (a few minutes)."""
import json, sys
from pathlib import Path
import numpy as np, skia
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import timeline, scenes, kit
from kit import W, H

SC, STEP = 0.25, 1 / 30
SURF = skia.Surface(int(W * SC), int(H * SC))


def shot(pv, t):
    c = SURF.getCanvas()
    c.clear(0xFF0B0B0F)
    c.save(); c.scale(SC, SC)
    pv.draw(c, t)
    c.restore()
    img = SURF.makeImageSnapshot()
    return np.array(img.convert(alphaType=skia.kUnpremul_AlphaType))[:, :, :3].astype(np.int16)


def pixel_land(pv, cu):
    a = max(0.0, min(cu.t0, cu.word_t) - 0.45)
    b = min(pv.dur - 0.05, max(cu.t1, cu.word_t) + 0.3)
    ts = np.arange(a, b, STEP)
    d = []
    for t in ts:
        kit.DISABLED.clear()
        x = shot(pv, float(t))
        kit.DISABLED.add(cu)
        y = shot(pv, float(t))
        d.append(float(np.abs(x - y).mean()))
    kit.DISABLED.clear()
    d = np.array(d)
    if d.max() < 1e-4:
        return None, 0.0
    half = 0.5 * d.max()
    i = int(np.argmax(d >= half))
    if i == 0:
        return float(ts[0]), float(d.max())
    t = ts[i - 1] + STEP * (half - d[i - 1]) / max(1e-9, d[i] - d[i - 1])
    return float(t), float(d.max())


def build():
    import full
    return full.build()


def main():
    fit = "--fit" in sys.argv
    tl, pv = build()
    names = [c.name for c in kit.CUE_OBJS]
    assert len(names) == len(set(names)), "cue names must be unique"
    rows, shifts, bad, blind = [], dict(kit.ADJ), 0, []
    for k, cu in enumerate(kit.CUE_OBJS):
        land, mx = pixel_land(pv, cu)
        if land is None:
            blind.append(cu.name); rows.append(f"| {cu.name} | {cu.line} | {cu.word} | {cu.word_t:.3f} | no visible pixels | | FAIL |"); bad += 1
            continue
        d = land - cu.word_t
        ok = -0.10 <= d <= 0.05
        bad += not ok
        rows.append(f"| {cu.name} | {cu.line} | {cu.word} | {cu.word_t:.3f} | {land:.3f} | {d * 1000:+.0f} | {'ok' if ok else 'FAIL'} |")
        if fit:
            shifts[cu.name] = round(shifts.get(cu.name, 0.0) + (cu.word_t - 0.025 - land), 4)
        print(f"{k + 1}/{len(kit.CUE_OBJS)} {cu.name}: {d * 1000:+.0f} ms", flush=True)
    if fit:
        (P / "calibration.json").write_text(json.dumps(shifts, indent=1), encoding="utf-8")
        print(f"fit written; {bad} were outside the rule before this fit")
        return
    # typing check: every focused code line is typed by the time its focus lands
    trows = []
    for cu, lines in getattr(pv, "focus", []):
        code, cps, t0 = pv.code, pv.cps, pv.code_t0
        land, _ = pixel_land(pv, cu)
        need = max(max(t["i"] + len(t["text"]) for t in code.tokens if t["line"] == ln) for ln in lines)
        typed_at = pv.typed_time(need)
        ok = land is not None and typed_at <= land + 0.02
        bad += not ok
        trows.append(f"| {cu.name} | lines {sorted(lines)} | {typed_at:.2f} | {land:.2f} | {'ok' if ok else 'FAIL'} |")
    ex = [c for c in kit.CUES if c["exempt"]]
    out = ["# Sync table (cold open, chapters 1-2 preview), measured from pixels", "",
           "Rule (AGENTS.md section 5): an action lands (is half visible in its own pixels) from 0.10 s before to 0.05 s after its word starts.",
           "Method: `calibrate.py` renders the frames around each cue at 480x270 with and without that cue; the land time is where the pixel difference reaches half of its maximum. Word times are measured (CTC).",
           f"**{len(rows)} word-anchored cues, {bad} outside the rule or not visible.**", "",
           "| cue | line | word | word starts (s) | action lands (s) | diff (ms) | result |", "|---|---|---|---|---|---|---|"] + rows + [
           "", "## Code 1: every focused line is typed before its focus lands", "",
           "| focus cue | code lines | typed by (s) | focus lands (s) | result |", "|---|---|---|---|---|"] + trows + [
           "", f"## Exempt: structure cues ({len(ex)})", "", "| cue | lands (s) | reason |", "|---|---|---|"] + [f"| {c['name']} | {c['land']} | {c['exempt']} |" for c in ex]
    (P / "out").mkdir(exist_ok=True)
    (P / "out" / ("sync-table-full.md" if __import__("full").FULL else "sync-table.md")).write_text("\n".join(out), encoding="utf-8")
    print(f"{len(rows)} word cues, {bad} outside the rule; blind: {blind}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
