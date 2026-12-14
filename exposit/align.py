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
        _model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("EXPOSIT_THREADS") or max(1, (os.cpu_count() or 4) - 2)))
    return _model


def _audio(wav: str):
    import numpy as np, soundfile as sf
    from scipy.signal import resample_poly
    a, sr = sf.read(str(wav), dtype="float32", always_2d=True)       # decoded here: PyAV 17 dropped an argument
    a = a.mean(axis=1)                                                # faster-whisper 1.2.1 passes to av.open()
    if sr != 16000:
        g = np.gcd(sr, 16000)
        a = resample_poly(a, 16000 // g, sr // g).astype(np.float32)
    return a


def recognise(a, prompt: str = "", t0: float = 0.0) -> list[dict]:
    """[{w, s, e}] for every recognised word in 16 kHz audio a (times offset by t0)."""
    segs, _ = model().transcribe(a, language="en", word_timestamps=True, beam_size=5,
                                 initial_prompt=prompt or None, vad_filter=False, condition_on_previous_text=False)
    return [{"w": x.word.strip(), "s": round(t0 + x.start, 3), "e": round(t0 + x.end, 3)} for s in segs for x in (s.words or [])]


def recognise_checked(a, prompt: str = "", t0: float = 0.0) -> list[dict]:
    """Like recognise(), tuned against Whisper hallucinating on silence (used by the narration checker): the VAD drops
    non-speech, no text carry-over between segments, no_speech_threshold 0.6, and a segment with avg_logprob < -1.0 is dropped (unless at least half its words are the script's own)."""
    segs, _ = model().transcribe(a, language="en", word_timestamps=True, beam_size=5, initial_prompt=None,   # no prompt: with the script as the prompt Whisper treats
                                 vad_filter=True, condition_on_previous_text=False, no_speech_threshold=0.6)   # the opening words as already said
    script = {_norm(w) for w in (prompt or "").split() if _norm(w)}
    out = []
    for s in segs:
        ws = s.words or []
        if getattr(s, "avg_logprob", 0.0) < -1.0:        # a doubtful segment is dropped, unless it is mostly the script's own words
            hit = sum(1 for x in ws if _norm(x.word) in script)
            if not ws or hit < 0.5 * len(ws):
                continue
        out += [{"w": x.word.strip(), "s": round(t0 + x.start, 3), "e": round(t0 + x.end, 3)} for x in ws]
    return out


def measure(wav: str, timing: dict) -> dict:
    """One sentence at a time (sentence starts and ends are exact): whisper cannot skip a repeated sentence, and every
    measured word must fall inside its sentence and after the previous word, or it is interpolated instead."""
    words = timing.get("words", [])
    if not words:
        return timing
    audio, out = _audio(wav), [dict(x) for x in words]
    for si, sen in enumerate(timing.get("sentences", [])):
        idx = [i for i, x in enumerate(words) if x.get("si", 0) == si]
        if not idx:
            continue
        lo, hi = max(0.0, sen["s"] - 0.05), sen["e"] + 0.05
        rec = recognise(audio[int(lo * 16000):int(hi * 16000)], sen["text"], lo)
        a, b = [_norm(words[i]["w"]) for i in idx], [_norm(x["w"]) for x in rec]
        prev = sen["s"] - 0.06
        for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
            for k in range(blk.size):
                r, i = rec[blk.b + k], idx[blk.a + k]
                if sen["s"] - 0.06 <= r["s"] <= sen["e"] and r["s"] > prev:
                    out[i].update(s=r["s"], e=min(r["e"], sen["e"]), src="measured")
                    prev = r["s"]
    good = [i for i in range(len(out)) if out[i].get("src") == "measured"]
    for i, y in enumerate(out):                          # fill misses between measured neighbours, in order
        if y.get("src") == "measured":
            continue
        lo = max([j for j in good if j < i], default=None)
        hi = min([j for j in good if j > i], default=None)
        t0 = out[lo]["e"] if lo is not None else 0.0
        t1 = out[hi]["s"] if hi is not None else timing.get("duration", t0 + 0.3)
        n0 = lo if lo is not None else -1
        n1 = hi if hi is not None else len(out)
        k = (i - n0) / (n1 - n0)
        y.update(s=round(t0 + (t1 - t0) * k, 3), e=round(t0 + (t1 - t0) * min(1.0, k + 1 / (n1 - n0)), 3), src="interpolated")
    t = dict(timing, words=out)
    t["alignment"] = {"engine": f"faster-whisper {MODEL}, per sentence", "measured": len(good), "words": len(out)}
    return t
