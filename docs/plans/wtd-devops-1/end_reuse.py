"""End slides = the APPROVED ones from p7d3d7219a3 (PQC Reel; byte-identical in p09a375c41a), each file whole, no splicing.
Copies end.wav / end-yt.wav (+ .hash when it matches the studio's input hash) into this production, re-measures the word
times with CTC forced alignment (the stored ones are estimates) and checks the transcript of each file."""
import json, shutil, sys, re
from pathlib import Path
H = Path(__file__).parent; R = H.parents[2]; sys.path.insert(0, str(R))
from exposit import align, align_ctc, director
PID = (H / "pid.txt").read_text().strip()
SRC = R / "data" / "productions" / "p7d3d7219a3" / "audio"
DST = R / "data" / "productions" / PID / "audio"
cur = {s["id"]: s["audio_hash"] for s in director.scene_hashes(PID) if s.get("end_slide")}
cur["end-yt"] = director.youtube_end(PID)["audio_hash"]
want = {"end": "If you want tech to make sense to you, Like. Share. And follow Tech Hub.",
        "end-yt": "If you want tech to make sense to you, Like. Share. And subscribe to Tech with Laiba."}
for n in ("end", "end-yt"):
    for ext in (".wav", ".hash"):
        shutil.copyfile(SRC / (n + ext), DST / (n + ext))
    t = json.loads((SRC / f"{n}.timing.json").read_text(encoding="utf-8"))
    t["wav"] = str(DST / f"{n}.wav")
    t = align_ctc.measure(DST / f"{n}.wav", t)
    (DST / f"{n}.timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
    segs, _ = align.model().transcribe(align._audio(DST / f"{n}.wav"), language="en", vad_filter=False, condition_on_previous_text=False)
    print(n, "hash matches the studio:", (DST / f"{n}.hash").read_text() == cur.get(n), "| heard:", " ".join(s.text.strip() for s in segs))
    print("  scripted:", want[n], "\n  words:", [(w["w"], w["s"], w["e"], round(w.get("conf", 0), 2)) for w in t["words"]])
