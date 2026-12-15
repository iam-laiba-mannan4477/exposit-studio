"""Puts the plan's final files into the studio production (pid.txt) before the export:
  - storyboard/board.json = the plan's board.json (validated with schemas.Storyboard, storyboard gate re-run);
  - audio/<sid>.wav + .timing.json = the plan's Chatterbox narration (CTC word times); the timing's "wav" points to the
    production copy (lip-flap reads it). The scenes' .hash files stay: the script text, voice and speed are unchanged, so the
    studio sees valid audio and does not re-narrate. (The end slides come from end_chatterbox.py.)
Usage: production_sync.py [--check]   (--check only reports what differs)"""
import json, shutil, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import store, schemas, gates, director

PID = (H / "pid.txt").read_text().strip()
PD = R / "data" / "productions" / PID
check = "--check" in sys.argv
board = json.loads((H / "board.json").read_text(encoding="utf-8"))
board = schemas.Storyboard.model_validate(board).model_dump(exclude_none=True)
cur = json.loads((PD / "storyboard" / "board.json").read_text(encoding="utf-8"))
print("board differs from the production's:", cur != board)
script = store.read_json(PID, "script/script.json", {})
facts = store.read_json(PID, "research/facts.json", {})
g = gates.storyboard_gate(board, script, facts)
print("storyboard gate:", "passed" if g["passed"] else "FAILED", [c for c in g.get("criteria", []) if not c.get("ok", c.get("passed", True))][:3])
n = 0
for f in sorted((H / "audio").glob("s*.wav"), key=lambda p: int(p.stem[1:])):
    sid = f.stem
    dst = PD / "audio" / f"{sid}.wav"
    same = dst.exists() and dst.read_bytes() == f.read_bytes()
    print(f"{sid}: audio {'same' if same else 'DIFFERS'}")
    if not check:
        shutil.copyfile(f, dst)
        t = json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
        t["wav"] = str(dst)
        dst.with_suffix(".timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
        n += 1
if not check:
    assert g["passed"], "the storyboard gate fails: not writing the board"
    store.write_json(PID, "storyboard/board.json", board)
    print(f"written: board + {n} scenes of audio")
hs = director.scene_hashes(PID)
bad = [s["id"] for s in hs if not s.get("end_slide") and (PD / "audio" / f"{s['id']}.hash").read_text() != s["audio_hash"]]
print("scenes whose audio hash no longer matches (the studio would re-narrate them):", bad or "none")
