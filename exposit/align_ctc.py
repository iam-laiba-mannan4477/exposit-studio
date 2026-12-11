"""Known-script word timings (pro upgrade 8): CTC forced alignment of OUR script with wav2vec2 (MIT weights), run in
.venv-tts by exposit/align_ctc_worker.py. Same interface as align.measure; faster-whisper (align.py) is the fallback.

measure(wav, timing) -> timing with every word "src": "measured" (forced alignment never skips a word).
measure_many([(wav, timing), ...]) -> one worker process and one model load for a whole production.
Model: torchaudio WAV2VEC2_ASR_BASE_960H, cached under models/torch (TORCH_HOME); ~360 MB, CPU.
"""
from __future__ import annotations
import json, os, subprocess, tempfile
from pathlib import Path
from . import config

TORCH_HOME = config.MODELS / "torch"


def available() -> bool:
    return (config.ROOT / ".venv-tts" / "Scripts" / "python.exe").exists() and any(TORCH_HOME.rglob("*.pth"))


def _run(jobs: list[dict]) -> list[dict]:
    with tempfile.TemporaryDirectory() as d:
        jf = Path(d) / "jobs.json"
        jf.write_text(json.dumps(jobs), encoding="utf-8")
        env = dict(os.environ, TORCH_HOME=str(TORCH_HOME))
        p = subprocess.run([str(config.ROOT / ".venv-tts" / "Scripts" / "python.exe"),
                            str(config.ROOT / "exposit" / "align_ctc_worker.py"), str(jf)],
                           capture_output=True, text=True, env=env, timeout=3600)
        if p.returncode:
            raise RuntimeError(p.stderr[-600:])
        return json.loads(p.stdout)


def _job(wav, timing):
    words = timing.get("words", [])
    spans = []
    for si, sen in enumerate(timing.get("sentences", [])):
        idx = [i for i, w in enumerate(words) if w.get("si", 0) == si]
        if idx:
            spans.append([max(0.0, sen["s"] - 0.05), sen["e"] + 0.05, idx[0], idx[-1] + 1])
    return {"wav": str(wav), "words": [w["w"] for w in words], "spans": spans or None}


def _apply(timing, res):
    out = [dict(w) for w in timing.get("words", [])]
    n = 0
    for w, r in zip(out, res["words"]):
        if r:
            w.update(s=r["s"], e=r["e"], src="measured", conf=r["score"]); n += 1
    t = dict(timing, words=out)
    t["alignment"] = {"engine": "wav2vec2 CTC forced alignment (known script)", "measured": n, "words": len(out)}
    return t


def measure(wav, timing: dict) -> dict:
    return measure_many([(wav, timing)])[0]


def measure_many(items) -> list[dict]:
    items = list(items)
    res = _run([_job(w, t) for w, t in items])
    return [_apply(t, r) for (_, t), r in zip(items, res)]


def word_ends_many(items) -> list[dict | None]:
    """items: [(wav, spoken_text, limit_s or None)] -> [{"end", "score", "n"} or None], one worker process for all.
    Aligns the SPOKEN text (what the voice was asked to say: "four twenty-nine", not "429") inside [0, limit_s]; `end` is
    the end of the last spoken word. Used by voice_takes to cut the tail junk after the last scripted word."""
    jobs = []
    for wav, spoken, limit in items:
        words = spoken.split()
        jobs.append({"wav": str(wav), "words": words, "spans": [[0.0, float(limit), 0, len(words)]] if limit else None})
    out = []
    for j, r in zip(jobs, _run(jobs) if jobs else []):
        last = next((w for w in reversed(r["words"]) if w), None)
        out.append(None if last is None or r["words"][-1] is None else
                   {"end": r["words"][-1]["e"], "score": r["words"][-1]["score"], "n": len(j["words"])})
    return out
