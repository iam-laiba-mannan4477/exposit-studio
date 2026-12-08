r"""Pronunciation playback: speaks each term in its script sentence and on its own (am_michael, 1.1) into
out/pronunciations.wav (1 s apart) and prints the phonemes Kokoro actually used.
Usage: .venv\Scripts\python docs\plans\wtd-devops-1\pron_check.py"""
import sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2]))
import numpy as np, soundfile as sf
from exposit import tts
TERMS = [("Kubernetes", "This is Kubernetes."), ("API", "This is an API gateway."), ("APIs", "A gateway is the front door for your APIs."),
         ("CPU", "Vertical gives one server more CPU and memory."), ("VM", "A VM.")]
k = tts.kokoro()
out = []
for term, sent in TERMS:
    for text in (term + ".", sent):
        ph = k.tokenizer.phonemize(tts.spoken(text), "en-us")
        a = tts.synth_sentence(text, "am_michael", 1.1, "en-us", None)
        out += [a, np.zeros(tts.SR, np.float32)]
        print(f"{text!r:50} -> {tts.spoken(text)!r:50} /{ph}/")
(H / "out").mkdir(exist_ok=True)
sf.write(str(H / "out" / "pronunciations.wav"), np.concatenate(out), tts.SR)
print("->", H / "out" / "pronunciations.wav")
