"""Replaces the estimated word times in audio/<sid>.timing.json with measured ones (exposit/align.py, faster-whisper),
without re-narrating. Keeps the estimate as "s_est" for comparison. Usage: measure_timings.py"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
from exposit import align
for f in sorted((H / "audio").glob("s*.timing.json"), key=lambda p: int(p.stem.split(".")[0][1:])):
    t = json.loads(f.read_text(encoding="utf-8"))
    est = [w.get("s_est", w["s"]) for w in t["words"]]
    m = align.measure(str(f.with_name(f.name.replace(".timing.json", ".wav"))), t)
    for w, e in zip(m["words"], est):
        w["s_est"] = e
    f.write_text(json.dumps(m, indent=1), encoding="utf-8")
    d = [w["s"] - w["s_est"] for w in m["words"]]
    print(f"{f.stem.split('.')[0]:4} {m['alignment']['measured']}/{m['alignment']['words']} measured; estimate was off by "
          f"{min(d):+.2f}..{max(d):+.2f} s", flush=True)
