"""Automatic best-take selection (pro upgrade 2, 2026-12-11).

Chatterbox varies from take to take: in wtd-devops-1 one take had a tail artefact ("...difference? different. 7"),
and two misread "Kubernetes" and "latency". Instead of checking takes by ear, every line gets N takes and each take is
scored (lower is better):
  - words:   word errors against the script (faster-whisper transcript, aligned with difflib), as a rate;
             extra words after the line (a tail artefact) count as errors too
  - tail:    seconds of sound after the last scripted word ends (+0.25 s grace)
  - clip:    the share of samples at or above 0.99 full scale
  - gaps:    the longest silence inside the line beyond 0.6 s
  - length:  |log(duration / expected)|, expected = words / 2.8 words per second
  - pitch:   curious lines only: the rise over the line in semitones (median F0 of the last fifth minus the first half)
             should be a natural 3-5 st (penalised below 3, above 5, more above 6); a range over 10 st is "exaggerated"
score = 10*words + 5*tail + 20*clip + 3*gaps + 2*length + pitch penalty.
pick() keeps the best take and writes every take's scores to <line>.takes.json.
make_takes() runs the Chatterbox worker (.venv-tts) once for all takes: one model load."""
from __future__ import annotations
import difflib, json, math, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from . import config

WPS = 2.8


def _norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine"}


def _words(text: str) -> list[str]:
    out = []
    for w in text.split():
        n = _norm(w)
        if n:
            out.append(NUM.get(n, n))
    return out


def f0_track(a: np.ndarray, sr: int, fmin: float = 70.0, fmax: float = 400.0, hop: float = 0.01, win: float = 0.04,
             thr: float = 0.3):
    """YIN pitch tracker (de Cheveigne and Kawahara 2002): the cumulative-mean-normalised difference function, the
    first dip under `thr`, parabolic refinement; then a 5-frame median and octave correction against the running
    median (plain autocorrelation jumps octaves on real voices). Returns [(t, hz or None)]."""
    n, h = int(win * sr), int(hop * sr)
    lo, hi = max(2, int(sr / fmax)), int(sr / fmin)
    raw = []
    for i in range(0, max(0, len(a) - n - hi), h):
        x = a[i:i + n + hi].astype(np.float64)
        if float(np.dot(x[:n], x[:n])) < 1e-5 * n:
            raw.append((i / sr, None)); continue
        # d(tau) = sum_j (x_j - x_{j+tau})^2 for j < n, via FFT correlation and cumulative energies
        fx = np.fft.rfft(x, 2 * len(x))
        corr = np.fft.irfft(fx * np.conj(np.fft.rfft(x[:n], 2 * len(x))))[:hi + 1]
        e = np.cumsum(np.concatenate([[0.0], x ** 2]))
        taus = np.arange(hi + 1)
        d = e[n] + (e[taus + n] - e[taus]) - 2 * corr
        d[0] = 0.0
        cm = d[1:] * np.arange(1, hi + 1) / np.maximum(np.cumsum(d[1:]), 1e-12)
        cm = np.concatenate([[1.0], cm])
        k = None
        for tau in range(lo, hi):
            if cm[tau] < thr:
                while tau + 1 < hi and cm[tau + 1] < cm[tau]:
                    tau += 1
                k = tau
                break
        if k is None:
            raw.append((i / sr, None)); continue
        if 1 <= k < hi - 1:                                   # parabolic interpolation
            a0, b0, c0 = cm[k - 1], cm[k], cm[k + 1]
            den = a0 - 2 * b0 + c0
            k = k + (0.5 * (a0 - c0) / den if den else 0.0)
        raw.append((i / sr, sr / k))
    hz = np.array([f if f else np.nan for _, f in raw])
    out = []
    for j, (t, f) in enumerate(raw):
        if f is None:
            out.append((t, None)); continue
        w = hz[max(0, j - 2): j + 3]
        med = float(np.nanmedian(w))
        while f > med * 1.6:                                   # octave correction
            f /= 2
        while f < med / 1.6:
            f *= 2
        out.append((t, f))
    return out


def pitch_stats(a: np.ndarray, sr: int):
    """(rise in semitones, range in semitones) over the voiced frames, or (None, None)."""
    hz = [f for _, f in f0_track(a, sr) if f]
    if len(hz) < 8:
        return None, None
    st = 12 * np.log2(np.array(hz) / 100.0)
    m = len(st)
    rise = float(np.median(st[-max(3, m // 5):]) - np.median(st[: m // 2]))
    return rise, float(np.percentile(st, 90) - np.percentile(st, 10))


def _active(a, sr, thr_db=-40.0, hop=0.01):
    """Times (s) of 10 ms frames louder than thr_db."""
    h = int(hop * sr)
    fr = a[: len(a) // h * h].reshape(-1, h)
    db = 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)
    return np.nonzero(db > thr_db)[0] * hop


def score(wav, text: str, emotion: str = "", recognise=None) -> dict:
    """Score one take. `recognise(audio16k) -> [{w, s, e}]` defaults to exposit.align.recognise."""
    from . import align
    rec_fn = recognise or (lambda x: align.recognise(x, text))
    a, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    a = a.mean(axis=1)
    from scipy.signal import resample_poly
    g = math.gcd(sr, 16000)
    rec = rec_fn(resample_poly(a, 16000 // g, sr // g).astype(np.float32))
    ref, hyp = _words(text), [NUM.get(_norm(r["w"]), _norm(r["w"])) for r in rec if _norm(r["w"])]
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    matched = sum(b.size for b in sm.get_matching_blocks())
    errors = (len(ref) - matched) + (len(hyp) - matched)
    words = errors / max(1, len(ref))
    act = _active(a, sr)
    dur = float(act[-1] - act[0] + 0.01) if len(act) else 0.0
    # the end of the last SCRIPTED word that was heard
    last_end = None
    for blk in sm.get_matching_blocks():
        if blk.size:
            last_end = float(rec[[i for i, r in enumerate(rec) if _norm(r["w"])][blk.b + blk.size - 1]]["e"])
    tail = max(0.0, float(act[-1]) - (last_end + 0.25)) if (len(act) and last_end is not None) else 0.0
    clip = float(np.mean(np.abs(a) >= 0.99))
    gaps = 0.0
    if len(act) > 1:
        gaps = max(0.0, float(np.max(np.diff(act))) - 0.6)
    expected = max(0.4, len(ref) / WPS)
    length = abs(math.log(max(0.05, dur) / expected))
    rise, rng = pitch_stats(a, sr) if emotion == "curious" else (None, None)
    pen = 0.0
    if emotion == "curious":
        pen = 1.5 if rise is None else (max(0.0, 3.0 - rise) * 0.5 + max(0.0, rise - 5.0) * 0.4
               + max(0.0, rise - 6.0) * 0.6 + max(0.0, (rng or 0) - 10.0) * 0.3)   # natural rise 3-5 st; >6 too dramatic
    total = 10 * words + 5 * tail + 20 * clip + 3 * gaps + 2 * length + pen
    return {"wav": str(wav), "heard": " ".join(r["w"] for r in rec), "words": round(words, 3), "tail": round(tail, 3),
            "clip": round(clip, 5), "gaps": round(gaps, 3), "length": round(length, 3),
            "rise_st": None if rise is None else round(rise, 2), "range_st": None if rng is None else round(rng, 2),
            "score": round(total, 3)}


def pick(takes: list, text: str, emotion: str = "", out=None, recognise=None) -> dict:
    """Score every take; copy the best to `out` (if given); write the scores to <out>.takes.json. Returns the best."""
    scored = sorted((score(t, text, emotion, recognise) for t in takes), key=lambda s: s["score"])
    best = scored[0]
    if out:
        out = Path(out)
        a, sr = sf.read(best["wav"], dtype="float32")
        sf.write(str(out), a, sr)
        out.with_suffix(".takes.json").write_text(json.dumps({"text": text, "emotion": emotion, "picked": best["wav"],
                                                               "takes": scored}, indent=1), encoding="utf-8")
    return best


def make_takes(jobs: list[dict], n: int, workdir: Path) -> dict:
    """Generate n Chatterbox takes of every job (one worker process, one model load). Returns {job out: [take paths]}."""
    workdir = Path(workdir); workdir.mkdir(parents=True, exist_ok=True)
    all_jobs, takes = [], {}
    for j in jobs:
        stem = Path(j["out"]).stem
        ps = [str(workdir / f"{stem}_take{k}.wav") for k in range(n)]
        takes[j["out"]] = ps
        all_jobs += [dict(j, out=p) for p in ps]
    jf = workdir / "takes_jobs.json"
    jf.write_text(json.dumps(all_jobs, indent=1), encoding="utf-8")
    py = config.ROOT / ".venv-tts" / "Scripts" / "python.exe"
    subprocess.run([str(py), str(config.ROOT / "exposit" / "tts_chatterbox_worker.py"), str(jf)], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return takes
