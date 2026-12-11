"""Sync check (AGENTS.md section 5): every visual cue against the CURRENT, MEASURED word timings (audio/<sid>.timing.json,
measured with exposit/align.py; a cue on an estimated word time fails).
Rule (owner, 2026-12-11): every action LANDS (land.py: pointer within 10 px of its target, pose 90% complete, label
slam settled, diagram element half visible, Blender keyframe change half done) between 0.10 s before and 0.05 s
after its word starts. Sounds are checked when they start. Fixed times tied to scene structure (transitions, the hook's prebuilt card, the close's grid,
music) are listed as exempt. Also checks the J-cut: the incoming transition may cover the picture for at most 0.15 s
after the voice starts. Writes out/qa/sync.md; returns the number of failures."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
from exposit.render.engine import norm_word
from exposit.render import paperexp, music
import land

LEAD, LAG, JCUT = 0.10, 0.05, 0.15


def run():
    board = json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]
    rows, fails, unmeasured = [], 0, []
    tms = {sp["id"]: json.loads((H / "audio" / f"{sp['id']}.timing.json").read_text(encoding="utf-8")) for sp in board}
    dl = land.diagram_lands(board, tms)
    for sp in board:
        sl = land.stick_lands(sp, tms[sp["id"]])
        sid, pad0 = sp["id"], sp.get("pad_start", 0.0)
        words = json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))["words"]

        def word_t(word, occ):
            n = 0
            for x in words:
                if norm_word(x["w"]) == norm_word(word):
                    n += 1
                    if n == occ:
                        if x.get("src") != "measured":           # the rule needs the real word start
                            unmeasured.append(f"{sid}:{word}")
                        return pad0 + x["s"]
            return None

        items = [(f"diagram: {k}", v, land.land_of("diagram", sp, k, sl, dl)) for k, v in sp.get("ev", {}).items()]
        items += [(f"text: {k['text']}", k["at"], land.TEXT) for k in sp.get("kin", [])]
        for i, a in enumerate(sp.get("stick", {}).get("acts", [])):
            items.append((f"Stick: {a.get('pose') or 'hop'}" + (f" -> {a['aim']}" if isinstance(a.get("aim"), str) else ""), a["at"], sl[i]))
        items += [(f"sound: {q['action']}", q["at"], 0.0) for q in sp.get("cues", [])]
        for l in sp.get("params", {}).get("paper", {}).get("labels", []):
            if "at" in l:
                items.append((f"3D label: {l['text']}", l["at"], land.LABEL3D))
        for q in sp.get("sync3d", []):
            items.append((q["what"], {"t": q["frame"] / 30.0, "w": q["word"], "occ": q["occ"]}, land.FRAME3D[q["param"]] / 30.0))
        for what, at, ld in items:
            if isinstance(at, dict) and "word" in at:
                wd, occ = at["word"], at.get("occurrence", 1)
                wt_ = word_t(wd, occ)
                t = None if wt_ is None else wt_ + at.get("offset", 0.0)
            elif isinstance(at, dict) and "w" in at:
                wd, occ, t = at["w"], at["occ"], at["t"]
                wt_ = word_t(wd, occ)
            elif isinstance(at, dict) and "struct" in at:
                rows.append((sid, what, "-", "-", "-", f"{at['t']:.2f}", "-", "exempt: " + at["struct"]))
                continue
            else:
                fails += 1
                rows.append((sid, what, "-", "-", str(at), "-", "-", "FAIL: not anchored to a word"))
                continue
            if wt_ is None:
                fails += 1
                rows.append((sid, what, wd, "-", "-", "-", "-", "FAIL: word not in the narration"))
                continue
            d = t + ld - wt_
            ok = -LEAD - 1e-6 <= d <= LAG + 1e-6
            fails += not ok
            rows.append((sid, what, f"{wd}" + (f" #{occ}" if occ > 1 else ""), f"{wt_:.2f}", f"{t:.2f}", f"{t + ld:.2f}", f"{d:+.2f}",
                         "ok" if ok else f"FAIL (allowed -{LEAD:.2f}..+{LAG:.2f})"))
        tin = sp.get("ptin")
        if tin:
            cover = paperexp.CAM_DUR if tin in ("whip", "zoom") else paperexp.PT_IN
            first = pad0 + words[0]["s"]
            d = cover - first
            ok = d <= JCUT + 1e-6
            fails += not ok
            rows.append((sid, f"J-cut: {tin} in covers the picture until {cover:.2f}", words[0]["w"], f"{first:.2f}",
                         "0.00", f"{cover:.2f}", f"{d:+.2f}", "ok" if ok else f"FAIL (voice before picture > {JCUT})"))
    fails += len(set(unmeasured))
    for u in sorted(set(unmeasured)):
        rows.append(("-", f"word time not measured: {u}", "-", "-", "-", "-", "-", "FAIL (run align.measure)"))
    ok = music.J_CUT <= JCUT
    fails += not ok
    rows.append(("all", f"music section changes lead the cut by {music.J_CUT:.2f} s", "-", "-", "-", "-", f"-{music.J_CUT:.2f}",
                 "ok" if ok else "FAIL"))
    n = sum(1 for r in rows if not r[7].startswith("exempt"))
    md = [f"Sync check: {n} timed cues, {fails} failures, {sum(1 for r in rows if r[7].startswith('exempt'))} exempt (scene structure).",
          "", "| scene | cue | word | word at (s) | starts (s) | lands (s) | land - word | result |", "|---|---|---|---|---|---|---|---|"]
    md += ["| " + " | ".join(r) + " |" for r in rows]
    (H / "out" / "qa").mkdir(parents=True, exist_ok=True)
    (H / "out" / "qa" / "sync.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(md[0])
    for r in rows:
        if r[7].startswith("FAIL"):
            print("  ", " | ".join(r))
    return fails


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
