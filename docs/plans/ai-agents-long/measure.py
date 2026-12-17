"""G3: measured word times for every narrated line (CTC forced alignment of the SPOKEN text, one model load).
Writes audio/lines/<id>.timing.json: {duration, words:[{w,s,e,conf}] (spoken words), disp:[{w, a, b}] (each on-screen
word -> the spoken word indexes a..b-1 it was spoken as, e.g. "GPUs" -> "G P Use" = 3 words), alignment}.
Cues are written against the on-screen word; timeline.py resolves them through `disp`.
The end line copies end-yt.timing.json (the approved file, measured by end_slide.py).
Run in the container from /app: /opt/venv/bin/python docs/plans/ai-agents-long/measure.py"""
import json, re, sys
from pathlib import Path
import soundfile as sf

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import lines as LL
import narrate as N
from exposit import align_ctc

A = P / "audio" / "lines"


def disp_map(text, uid=None):
    """On-screen words of a line -> spoken-word index ranges (PRON expansions make one word several)."""
    out, n = [], 0
    for tok in text.replace("|", " ").split():
        k = max(1, len(LL.tts_spoken(tok, uid).split()))
        out.append({"w": tok, "a": n, "b": n + k})
        n += k
    return out, n


def main():
    assert align_ctc.available(), "CTC weights missing"
    items, units = [], []
    for u in N.units():
        if u["end"]:
            continue
        wav = A / f"{u['uid']}.wav"
        tj = A / f"{u['uid']}.timing.json"
        if tj.exists() and "--all" not in sys.argv and tj.stat().st_mtime >= wav.stat().st_mtime \
                and json.loads(tj.read_text(encoding="utf-8")).get("spoken") == u["spoken"]:
            continue                                   # up to date: same spoken text, wav not newer than its timing
        dur = sf.info(str(wav)).duration
        sp = u["spoken"].split()
        disp, n = disp_map(u["text"], u["uid"])
        assert n == len(sp), (u["uid"], n, len(sp), u["spoken"])
        t = {"duration": round(dur, 3), "words": [{"w": w, "s": 0.0, "e": 0.0, "si": 0} for w in sp],
             "sentences": [{"text": u["spoken"], "s": 0.0, "e": dur}]}
        items.append((wav, t)); units.append((u, disp))
    if not items:
        print("all timings up to date (use --all to measure again)"); return
    res = align_ctc.measure_many(items)
    bad = []
    for (u, disp), t in zip(units, res):
        al = t["alignment"]
        if al["measured"] != al["words"]:
            bad.append(u["uid"])
        out = {"uid": u["uid"], "duration": t["duration"], "text": u["text"], "spoken": u["spoken"],
               "words": [{"w": w["w"], "s": w["s"], "e": w["e"], "conf": w.get("conf")} for w in t["words"]],
               "disp": disp, "alignment": al["engine"]}
        (A / f"{u['uid']}.timing.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{len(res)} lines measured; not fully measured: {bad or 'none'}")
    assert not bad


if __name__ == "__main__":
    main()
