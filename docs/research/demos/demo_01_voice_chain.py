"""Demo 1: the broadcast voice chain + room tone + breath gaps, on the Chatterbox lines of wtd-devops-1 s5 + s6.
BEFORE: joined as before the upgrade (0.12 s fixed gaps, raw). AFTER: tts.narrate_scene(gap="auto", polish=True)."""
import sys, tempfile
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import tts
import demo_tools as D

CB = R / "docs" / "plans" / "wtd-devops-1" / "audio" / "cb"
LINES = [("s5", ["This is vertical scaling.", "This is horizontal scaling.", "What's the difference?"]),
         ("s6", ["Vertical gives one server more CPU and memory.", "Horizontal adds more servers.", "Vertical hits a ceiling.",
                 "Horizontal usually needs a load balancer."])]
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    raw, files = [], {}
    for sid, ls in LINES:
        for i, t in enumerate(ls):
            f = Path(__file__).parents[3] / "docs" / "plans" / "voice-samples" / "question_pick.wav" if t.endswith("?") else CB / f"{sid}_{i}.wav"
            a, _ = sf.read(str(f), dtype="float32")
            files[t] = tts._trim(a)
    texts = [t for _, ls in LINES for t in ls]
    before = np.concatenate([np.concatenate([files[t], np.zeros(int(0.12 * tts.SR), np.float32)]) for t in texts])
    sf.write(str(d / "before.wav"), before, tts.SR)
    tts.synth_sentence = lambda s, *a, **k: files[s]
    tts.narrate_scene(texts, d / "after.wav", "chatterbox", 1.0, measure=False)
    D.audio_ab(d / "before.wav", d / "after.wav", H / "01_voice_chain.mp4", "1. Broadcast voice chain",
               ["Raw Chatterbox lines, fixed 0.12 s gaps,", "digital silence between lines"],
               ["High-pass 80 Hz, presence EQ, de-esser, compressor,", "limiter, -16 LUFS voice stem; room tone;",
                "breath gaps by punctuation (? 0.35 s, . 0.30 s)"])
print(H / "01_voice_chain.mp4")
