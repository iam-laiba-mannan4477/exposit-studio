r"""Narrates lines.py with Kokoro (am_michael, speed 1.1) into audio/<sid>.wav + .timing.json, as the studio does, and
writes script.json. Usage: .venv\Scripts\python.exe docs\plans\pqc-https\narrate.py"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
sys.path.insert(0, str(H))
from exposit import tts
from lines import LINES

if __name__ == "__main__":
    script = {"scenes": [{"id": i, "title": t, "sentences": [{"text": x, "claims": cl} for x, cl in s], "terms": []} for i, t, s in LINES]}
    (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
    A = H / "audio"; A.mkdir(exist_ok=True)
    total = 0.0
    for sid, _, sents in LINES:
        d = tts.narrate_scene([x for x, _ in sents], A / f"{sid}.wav", "am_michael", 1.1, gap=0.12).get("duration", 0)
        total += d; print(sid, round(d, 2), "s", flush=True)
    tts.unload()
    print("narration total", round(total, 2), "s")
