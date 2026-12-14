"""Chatterbox (Resemble AI, MIT, v0.1.7) worker, run with the separate .venv-tts (torch 2.6 CPU). Reads a JSON job list
from argv[1]: [{"text", "out", "ref", "exaggeration", "cfg_weight", "temperature", "pause_before": [word, seconds], "pause_at": char index (optional, wins over the word)}]
and writes each wav (24 kHz). "pause_before" splits the line before that word and joins the halves with silence (the
short emphasis pause before an "aha" key word). Prints one JSON line per job: {"out", "seconds", "wall"}."""
import json, sys, time
import numpy as np, soundfile as sf, torch
from chatterbox.tts import ChatterboxTTS

import os
torch.set_num_threads(max(1, int(os.environ.get("EXPOSIT_THREADS") or (torch.get_num_threads() or 4))))
jobs = json.loads(open(sys.argv[1], encoding="utf-8").read())
m = ChatterboxTTS.from_pretrained(device="cpu")
for j in jobs:
    t0 = time.time()
    kw = dict(audio_prompt_path=j.get("ref"), exaggeration=float(j.get("exaggeration", 0.5)),
              cfg_weight=float(j.get("cfg_weight", 0.5)), temperature=float(j.get("temperature", 0.8)))
    parts, pb = [j["text"]], j.get("pause_before")
    if pb and j.get("pause_at") is not None:                 # split at a character position (a word can occur twice)
        i = int(j["pause_at"])
        parts = [j["text"][:i].strip(), j["text"][i:].strip()]
    elif pb and f" {pb[0]}" in j["text"]:
        i = j["text"].index(f" {pb[0]}")
        parts = [j["text"][:i], j["text"][i + 1:]]
    audio = []
    for k, p in enumerate(parts):
        with torch.inference_mode():
            a = m.generate(p, **kw).squeeze(0).numpy()
        audio.append(a)
        if k < len(parts) - 1:
            audio.append(np.zeros(int(m.sr * float(pb[1])), dtype=np.float32))
    a = np.concatenate(audio)
    sf.write(j["out"], a, m.sr)
    print(json.dumps({"out": j["out"], "seconds": round(len(a) / m.sr, 2), "wall": round(time.time() - t0, 1)}), flush=True)
