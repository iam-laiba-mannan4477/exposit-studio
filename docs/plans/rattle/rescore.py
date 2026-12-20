r"""Re-scores EXISTING takes (no new recording) for the given lines and rewrites audio/cb/<line>.wav + .takes.json.
Usage: .venv\Scripts\python.exe docs\plans\rattle\rescore.py s3_2 s4_1 s6_1"""
import sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
from lines import LINES
from exposit import voice_takes as VT
CB = H / "audio" / "cb"
text = {f"{sid}_{i}": x for sid, _, ss in LINES for i, (x, _) in enumerate(ss)}
names = sys.argv[1:]
res = VT.pick_many([dict(takes=sorted(str(p) for p in (CB / "takes").glob(f"{n}_take*.wav")), text=text[n], emotion="curious" if text[n].endswith("?") else "", out=str(CB / f"{n}.wav")) for n in names])
import json
for n, r in zip(names, res):
    d = json.loads((CB / f"{n}.takes.json").read_text(encoding="utf-8"))
    print(n, "OK" if r["ok"] else "REJECTED", "|", text[n])
    for t in d["takes"]:
        print("   ", Path(t["raw"]).name, "score", t["score"], "missing", t["missing"], "extra", t["extra"], "| heard:", t["heard"])
