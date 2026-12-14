"""Replaces the word times in audio/<sid>.timing.json with measured ones, without re-narrating. Engine: wav2vec2 CTC forced
alignment of the known script (exposit/align_ctc.py, the studio default) when available, else faster-whisper (exposit/align.py).
Whisper word starts are off by up to 0.4 s (2026-12-12: s1 "What's" and s4 "scheduling" disagreed with the decoded track by
0.12-0.16 s), so CTC is the reference. Keeps the old time as "s_est". Usage: measure_timings.py [whisper]"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
from exposit import align, align_ctc
USE_CTC = align_ctc.available() and 'whisper' not in sys.argv
for f in sorted((H / "audio").glob("s*.timing.json"), key=lambda p: int(p.stem.split(".")[0][1:])):
    t = json.loads(f.read_text(encoding="utf-8"))
    est = [w.get("s_est", w["s"]) for w in t["words"]]
    m = (align_ctc if USE_CTC else align).measure(str(f.with_name(f.name.replace(".timing.json", ".wav"))), t)
    for w, e in zip(m["words"], est):
        w["s_est"] = e
    f.write_text(json.dumps(m, indent=1), encoding="utf-8")
    d = [w["s"] - w["s_est"] for w in m["words"]]
    print(f"{f.stem.split('.')[0]:4} {m['alignment']['measured']}/{m['alignment']['words']} measured; estimate was off by "
          f"{min(d):+.2f}..{max(d):+.2f} s", flush=True)
