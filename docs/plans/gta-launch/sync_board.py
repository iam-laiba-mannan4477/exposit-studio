"""Copies this plan's board.json into production pbefe34368b (storyboard/board.json), keeping the keys the studio adds
(elements, camera, motion_scale defaults). Only scenes whose spec changed get new clip hashes (each changed scene has a
new "rev"). Keeps a backup of the old board next to it."""
import json, shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
H = Path(__file__).parent
pid = (H / "pid.txt").read_text().strip()
dst = R / "data" / "productions" / pid / "storyboard" / "board.json"
new = json.loads((H / "board.json").read_text(encoding="utf-8"))
for sp in new["scenes"]:
    sp.setdefault("elements", [])
    sp.setdefault("camera", {})
    sp.setdefault("motion_scale", 1.0)
old = json.loads(dst.read_text(encoding="utf-8"))
changed = [n["id"] for n, o in zip(new["scenes"], old["scenes"]) if n != o]
if "--dry" in sys.argv:
    print("would change:", changed)
    sys.exit(0)
shutil.copy2(dst, dst.with_name("board.before-polish.json"))
dst.write_text(json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
print("changed scenes:", changed, "->", dst)
