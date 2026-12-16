"""Checks every narration line's tail cut against CTC forced alignment of the RAW take: a cut before the end of the last
scripted word clips it (seen on ch6_07 "throughput" and recap_02 "servers"). --fix re-cuts those lines from the same raw
take at the word's end + CUT_MARGIN with a 30 ms fade (no re-recording). Run in the container from the studio folder:
  /opt/venv/bin/python docs/plans/wtd-devops-long/check_cuts.py [--fix]"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import narrate_long as N
from exposit import align_ctc

fix = "--fix" in sys.argv
items = []
for u in N.units():
    st = N.load_state(u)
    if not st.get("cut") or not st.get("duration_raw"):
        continue
    raw = [f for f in N.take_files(u) if abs(sf.info(str(f)).duration - st["duration_raw"]) < 0.002]
    if len(raw) != 1:
        print(f"{u['uid']:12} raw take not identified ({len(raw)} matches)")
        continue
    items.append((u, st, raw[0]))
# no window: the take may end in junk, but forced alignment places the script and leaves the rest as blank
ends = align_ctc.word_ends_many([(f, u["spoken"], None) for u, _, f in items])
bad = 0
for (u, st, f), e in zip(items, ends):
    if e is None:
        print(f"{u['uid']:12} last word not aligned")
        continue
    if st["cut"] >= e["end"] - 0.01:
        continue
    bad += 1
    new = min(st["duration_raw"], e["end"] + N.CUT_MARGIN)
    print(f"{u['uid']:12} CLIPPED: cut {st['cut']:.2f} s, last word ends {e['end']:.2f} s (conf {e['score']:.2f}), raw {st['duration_raw']:.2f} s -> {new:.2f} s")
    if fix:
        a, sr = sf.read(str(f), dtype="float32")
        seg = a[:int(new * sr)].copy()
        n = min(len(seg), int(0.03 * sr))
        seg[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)).astype(np.float32) ** 2
        sf.write(str(P / "audio" / "lines" / f"{u['uid']}.wav"), seg, sr)
        st["cut"] = round(new, 3)
        N.state_path(u).write_text(json.dumps(st, indent=1), encoding="utf-8")
if fix:
    N.join_parts()
print(f"{len(items)} lines checked, {bad} clipped" + (" and re-cut" if fix and bad else ""))
