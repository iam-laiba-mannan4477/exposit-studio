"""Lip-flap (pro upgrade 3, 2026-12-11): mouth shapes from the measured word times + the narration's loudness.

Rhubarb Lip Sync's idea (mouth shapes driven by the audio), simplified for stick characters and with no CLI:
  - the mouth may only open inside a measured word (timing.json "words": s..e, shifted by the scene offset);
  - how far it opens follows the RMS envelope of the audio (10 ms hop, 40 ms smoothing), normalised to the
    95th percentile of the speech frames;
  - four shapes: 0 closed (< 0.12), 1 small (< 0.40), 2 open (< 0.75), 3 wide;
  - each shape holds at least 2 video frames (no 1-frame flicker), and the mouth closes for 1 frame between words
    separated by 0.12 s or more (a visible "beat").
Mouth.open(t) -> 0..1 (the shape's openness), Mouth.shape(t) -> 0..3. Drawing is up to the character
(Stick.talk = Mouth(...); Byte uses the same object)."""
from __future__ import annotations
import numpy as np

OPEN = (0.0, 0.3, 0.65, 1.0)
CUTS = (0.12, 0.40, 0.75)


class Mouth:
    def __init__(self, words: list, audio: np.ndarray | None = None, sr: int = 24000, offset: float = 0.0,
                 fps: int = 30, duration: float | None = None):
        self.fps = fps
        ws = [(float(w["s"]) + offset, float(w["e"]) + offset) for w in words if w.get("e", 0) > w.get("s", 0)]
        end = duration or (max((e for _, e in ws), default=0.0) + 0.5)
        n = int(end * fps) + 2
        tt = np.arange(n) / fps
        if audio is not None and len(audio):
            hop = sr // 100
            a = np.asarray(audio, dtype=np.float32)
            fr = a[: len(a) // hop * hop].reshape(-1, hop)
            rms = np.sqrt((fr ** 2).mean(axis=1))
            rms = np.convolve(rms, np.ones(4) / 4, "same")
            idx = np.clip(((tt - offset) * 100).astype(int), 0, len(rms) - 1)
            env = rms[idx]
            env[(tt - offset) < 0] = 0
            env[((tt - offset) * 100).astype(int) >= len(rms)] = 0
        else:
            env = np.ones(n, np.float32)
        inside = np.zeros(n, bool)
        for s, e in ws:
            inside[(tt >= s) & (tt < e)] = True
        sp = env[inside]
        ref = float(np.percentile(sp, 95)) if len(sp) else 1.0
        lvl = np.clip(env / (ref or 1.0), 0, 1) * inside
        shape = np.digitize(lvl, CUTS)
        shape[inside & (shape == 0)] = 1                       # inside a word, never fully shut
        for (s0, e0), (s1, e1) in zip(ws, ws[1:]):             # a beat between separated words
            if s1 - e0 >= 0.12:
                k = int(round(e0 * fps))
                if 0 <= k < n:
                    shape[k] = 0
        out = shape.copy()                                      # hold every shape >= 2 frames
        i = 0
        while i < n:
            j = i
            while j < n and shape[j] == shape[i]:
                j += 1
            if j - i == 1 and i > 0:
                out[i] = out[i - 1]
            i = j
        self.shapes = out

    def shape(self, t: float) -> int:
        k = int(t * self.fps)
        return int(self.shapes[k]) if 0 <= k < len(self.shapes) else 0

    def open(self, t: float) -> float:
        return OPEN[self.shape(t)]
