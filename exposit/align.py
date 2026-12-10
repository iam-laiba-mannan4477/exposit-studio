"""Measured word timings: faster-whisper (MIT, CPU, int8) transcribes a scene's narration with word timestamps and the
recognised words are matched to the script's words, so every cue can be anchored to when a word is really spoken.

measure(wav, timing) -> timing with each word's "s"/"e" replaced by the measured times ("src": "measured"); words the
recogniser missed keep times interpolated between their measured neighbours ("src": "interpolated"). The model
(base.en by default, EXPOSIT_ALIGN_MODEL to change) is downloaded once from Hugging Face (Systran, MIT) and cached.
"""
import difflib, os, re

_model = None
MODEL = os.environ.get("EXPOSIT_ALIGN_MODEL", "base.en")      # small.en does not fit in this laptop's free memory


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=max(1, (os.cpu_count() or 4) - 2))
    return _model


def recognise(wav: str, prompt: str = "") -> list[dict]:
    """[{w, s, e}] for every recognised word."""
    import numpy as np, soundfile as sf
    from scipy.signal import resample_poly
    a, sr = sf.read(str(wav), dtype="float32", always_2d=True)       # decoded here: PyAV 17 dropped an argument
    a = a.mean(axis=1)                                                # faster-whisper 1.2.1 passes to av.open()
    if sr != 16000:
        g = np.gcd(sr, 16000)
        a = resample_poly(a, 16000 // g, sr // g).astype(np.float32)
    segs, _ = model().transcribe(a, language="en", word_timestamps=True, beam_size=5,
                                 initial_prompt=prompt or None, vad_filter=False, condition_on_previous_text=False)
    return [{"w": x.word.strip(), "s": round(x.start, 3), "e": round(x.end, 3)} for s in segs for x in (s.words or [])]


def measure(wav: str, timing: dict) -> dict:
    words = timing.get("words", [])
    if not words:
        return timing
    rec = recognise(wav, " ".join(x["text"] for x in timing.get("sentences", [])))
    a, b = [_norm(x["w"]) for x in words], [_norm(x["w"]) for x in rec]
    hit = {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            hit[blk.a + k] = rec[blk.b + k]
    out = []
    for i, x in enumerate(words):
        y = dict(x)
        if i in hit:
            y.update(s=hit[i]["s"], e=hit[i]["e"], src="measured")
        out.append(y)
    idx = [i for i in range(len(out)) if out[i].get("src") == "measured"]
    for i, y in enumerate(out):                          # fill misses between measured neighbours, in order
        if y.get("src") == "measured":
            continue
        lo = max([j for j in idx if j < i], default=None)
        hi = min([j for j in idx if j > i], default=None)
        t0 = out[lo]["e"] if lo is not None else 0.0
        t1 = out[hi]["s"] if hi is not None else timing.get("duration", t0 + 0.3)
        n0 = lo if lo is not None else -1
        n1 = hi if hi is not None else len(out)
        k = (i - n0) / (n1 - n0)
        y.update(s=round(t0 + (t1 - t0) * k, 3), e=round(t0 + (t1 - t0) * min(1.0, k + 1 / (n1 - n0)), 3), src="interpolated")
    t = dict(timing, words=out)
    t["alignment"] = {"engine": f"faster-whisper {MODEL}", "measured": len(idx), "words": len(out)}
    return t
