"""Broadcast voice polish (pro upgrade 1, 2026-12-11): makes narration sound produced rather than pasted together.

- breath_gap(sentence): the pause after a sentence, by its punctuation (replaces one fixed gap):
  "?" 0.35 s, "!" 0.30 s, "." 0.30 s, ":" or ";" 0.25 s, "," or a dash 0.18 s, anything else 0.22 s.
  A line ending in "..." (a trailing thought) gets 0.45 s.
- room_tone(seconds): a constant, very low noise floor (-62 dBFS RMS, gently low-passed) under the whole scene,
  including the gaps, so the silence between lines never drops to digital zero.
- chain(audio): the FFmpeg broadcast chain:
    highpass 80 Hz -> presence EQ +2 dB at 3.5 kHz -> de-esser -> compressor 3:1 at -18 dB -> limiter at -1 dBFS
    (latency-compensated) -> two-pass loudnorm (linear) to VOICE_LUFS.
  None of these filters shifts the audio in time (the limiter compensates its lookahead), so measured word times
  stay valid. tests/test_voice.py checks this with cross-correlation.
- polish(audio): chain(), then room_tone added. Used by tts.narrate_scene (polish=True is the default)."""
from __future__ import annotations
import json, re, subprocess
import numpy as np
from . import config

SR = 24000
VOICE_LUFS = -16.0          # the voice stem; the final mix is mastered to -14 LUFS for YouTube
ROOM_DB = -62.0
FILTERS = ("highpass=f=80,"
           "equalizer=f=3500:t=q:w=1.2:g=2,"
           "deesser=i=0.4:m=0.5:f=0.5,"
           "acompressor=threshold=-18dB:ratio=3:attack=10:release=120:makeup=1,"
           "alimiter=limit=0.891:attack=5:release=50:level=false:latency=1")


def breath_gap(sentence: str) -> float:
    s = sentence.rstrip().rstrip('"\'”’)')
    if s.endswith("..."):
        return 0.45
    last = s[-1:] if s else ""
    return {"?": 0.35, "!": 0.30, ".": 0.30, ":": 0.25, ";": 0.25, ",": 0.18, "-": 0.18, "—": 0.18}.get(last, 0.22)


def room_tone(seconds: float, sr: int = SR, level_db: float = ROOM_DB, seed: int = 11, samples: int | None = None) -> np.ndarray:
    """`samples` gives the exact length. Without it the length is round(seconds * sr): int() truncated, so a length
    that came from len(x) / sr could come back one sample short (e.g. 27 samples at 24 kHz)."""
    n = max(1, int(samples) if samples is not None else int(round(seconds * sr)))
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import lfilter
    k = 0.92                                                 # a one-pole low-pass: a soft, warm hiss
    y = lfilter([1 - k], [1, -k], x).astype(np.float32)
    rms = float(np.sqrt(np.mean(y ** 2))) or 1.0
    return (y / rms * 10 ** (level_db / 20)).astype(np.float32)


def _ff(audio: np.ndarray, sr: int, af: str, capture_stderr: bool = False):
    p = subprocess.run([config.ffmpeg_exe(), "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
                        "-af", af, "-f", "f32le", "-ar", str(sr), "-ac", "1", "-"],
                       input=np.ascontiguousarray(audio, dtype=np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).copy(), p.stderr.decode("utf-8", "ignore")


def chain(audio: np.ndarray, sr: int = SR, lufs: float = VOICE_LUFS) -> np.ndarray:
    """The broadcast chain, then two-pass linear loudnorm. Output has the same length as the input."""
    if len(audio) < sr // 10:
        return audio.astype(np.float32)
    pad = np.zeros(sr // 2, dtype=np.float32)                # loudnorm needs some context; trimmed again below
    x = np.concatenate([pad, audio.astype(np.float32), pad])
    y, _ = _ff(x, sr, FILTERS)
    _, log = _ff(y, sr, f"loudnorm=I={lufs}:TP=-1.5:LRA=11:print_format=json")
    m = json.loads(re.findall(r"\{[^{}]*\}", log)[-1])
    ln = (f"loudnorm=I={lufs}:TP=-1.5:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    z, _ = _ff(y, sr, ln + f",aresample={sr}")
    z = z[len(pad):len(pad) + len(audio)]
    if len(z) < len(audio):
        z = np.concatenate([z, np.zeros(len(audio) - len(z), dtype=np.float32)])
    return z.astype(np.float32)


def polish(audio: np.ndarray, sr: int = SR) -> np.ndarray:
    y = chain(audio, sr)
    return (y + room_tone(0, sr, samples=len(y))).astype(np.float32)
