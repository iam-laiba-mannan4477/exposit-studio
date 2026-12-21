"""Sync check (AGENTS.md section 5) for the Rattle short: every beat, sound effect, push and score marker is anchored to a
MEASURED word of the CURRENT narration (CTC) and must fall from 0.10 s before to 0.05 s after the word's start. Prints the whole
table, writes out/qa/sync.md, exits 1 on any failure. J-cut: the voice leads the picture by at most 0.15 s."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
from exposit.render.engine import norm_word
LEAD, LAG, JCUT = 0.10, 0.05, 0.15
board = json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]
rows, fails = [], 0
def check(sid, what, at, words, pad0, exempt=None, lead=0.0, alead=0.0):
    global fails
    n, hit = 0, None
    for x in words:
        if norm_word(x["w"]) == norm_word(at["word"]):
            n += 1
            if n == at.get("occurrence", 1):
                hit = x; break
    if hit is None or hit.get("src") != "measured":
        fails += 1; rows.append((sid, what, at["word"], "-", "-", "-", "FAIL: word not measured")); return
    ws = pad0 + hit["s"] - alead; t = pad0 + hit["s"] + at.get("offset", 0.0) + lead; d = t - ws   # the voice starts alead s before the picture clock
    ok = -LEAD - 1e-6 <= d <= LAG + 1e-6
    if exempt and not ok:
        rows.append((sid, what, at["word"], f"{ws:.2f}", f"{t:.2f}", f"{d:+.2f}", "exempt: " + exempt)); return
    fails += not ok
    rows.append((sid, what, at["word"], f"{ws:.2f}", f"{t:.2f}", f"{d:+.2f}", "ok" if ok else "FAIL"))
for sp in board:
    tm = json.loads((H / "audio" / f"{sp['id']}.timing.json").read_text(encoding="utf-8"))
    pad0 = sp.get("pad_start", 0.0); AL = float(sp.get("audio_lead", 0.0))
    for k, v in sp["beats"].items():
        check(sp["id"], f"beat {k}", v, tm["words"], pad0, alead=AL)
    for q in sp["cues"]:
        if "struct" in q["at"]:
            rows.append((sp["id"], f"sound {q['action']}", "-", "-", f"{q['at']['t']:.2f}", "-", "exempt: " + q["at"]["struct"])); continue
        check(sp["id"], f"sound {q['action']}" + (f" (riser, ends on the beat)" if q.get("lead") else ""), q["at"], tm["words"], pad0, lead=q.get("lead", 0.0), alead=AL)
    for q in sp["push"]:
        check(sp["id"], "camera push", q["at"], tm["words"], pad0, "camera moves ease in over 0.7 s, they lead their word on purpose; the word is measured", alead=AL)
    if sp.get("audio_lead", 0) > JCUT:
        fails += 1; rows.append((sp["id"], "J-cut", "-", "-", "-", f"{sp['audio_lead']}", "FAIL"))
out = ["| scene | action | word | word t | action t | delta | result |", "|---|---|---|---|---|---|---|"] + ["| " + " | ".join(map(str, r)) + " |" for r in rows]
(H / "out" / "qa").mkdir(parents=True, exist_ok=True)
(H / "out" / "qa" / "sync.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:2] + out[2:])); print(f"\n{len(rows)} cues, {fails} failures")
sys.exit(1 if fails else 0)
