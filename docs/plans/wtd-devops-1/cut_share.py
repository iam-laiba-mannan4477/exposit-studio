"""End-slide "Share.": Chatterbox cannot say the one word alone (3+ takes came out as other words), so it is cut out of a
clean two-word phrase take "Like. Share." (audio/end_cb/ls_take*.wav): the take must transcribe as "like share" (whisper,
no VAD) and CTC-align both words; "Share." is cut BETWEEN words (midpoint of the gap before it, never inside a word) up to
its end + 0.12 s, 30 ms fades. Writes audio/end_cb/share_cut.wav. Fallback: python cut_share.py FILE "Like, share, and subscribe."
(the word is cut from that sentence the same way)."""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent; R = H.parents[2]; sys.path.insert(0, str(R))
from exposit import align, align_ctc

CB = H / "audio" / "end_cb"
files = [Path(sys.argv[1])] if len(sys.argv) > 1 else sorted(CB.glob("ls_take*.wav"))
text = sys.argv[2] if len(sys.argv) > 2 else "Like. Share."
words = text.split()
k = next(i for i, w in enumerate(words) if re.sub(r"\W", "", w.lower()) == "share")
m = align.model()
best = None
for f in files:
    a = align._audio(f)
    segs, _ = m.transcribe(a, language="en", vad_filter=False, condition_on_previous_text=False, word_timestamps=False)
    heard = " ".join(s.text.strip() for s in segs)
    norm = re.sub(r"[^a-z ]", "", heard.lower()).split()
    want = [re.sub(r"\W", "", w.lower()) for w in words]
    ok = norm == want
    t = align_ctc.measure(f, {"words": [{"w": w, "si": 0} for w in words], "sentences": [{"text": text, "s": 0.0, "e": len(a) / 16000}]})
    ws = t["words"]
    sc = [round(w.get("conf", 0), 2) for w in ws]
    print(f.name, "heard:", repr(heard), "ok" if ok else "NOT CLEAN", "align", [(w["w"], w["s"], w["e"]) for w in ws], "conf", sc, flush=True)
    if ok and best is None:
        best = (f, ws)
if best is None:
    sys.exit("no clean take: use the sentence fallback")
f, ws = best
x, sr = sf.read(str(f), dtype="float32")
if x.ndim > 1: x = x.mean(axis=1)
prev_end = ws[k - 1]["e"] if k else 0.0
t0 = (prev_end + ws[k]["s"]) / 2 if k else max(0.0, ws[k]["s"] - 0.05)      # between the words
t1 = min(len(x) / sr, ws[k]["e"] + 0.12)
c = x[int(t0 * sr):int(t1 * sr)].copy()
n = int(0.03 * sr)
c[:n] *= np.linspace(0, 1, n); c[-n:] *= np.linspace(1, 0, n)
sf.write(str(CB / "share_cut.wav"), c, sr)
print(f"cut {f.name}: {t0:.3f}-{t1:.3f} s ({len(c) / sr:.2f} s); previous word ends {prev_end:.3f}, Share starts {ws[k]['s']:.3f}, ends {ws[k]['e']:.3f}")
