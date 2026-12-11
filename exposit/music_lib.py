"""Music library, sound-effect library and the YouTube master (pro upgrade 7, 2026-12-11).

Music library: cues generated once by render/music.py and cached (data/cache/music/<key>.wav + .json tags), so
every production reuses them instead of re-synthesising:
  CUES = intro (an 8 s rise into the first beat), sting (a 2.5 s chapter sting), thinking (a soft 30 s loop bed),
         outro (a 12 s resolve and fade). Each is tagged with mood and BPM.
  cue(kind, mood="lofi-uplifting", seconds=None, seed=7) -> (mono float32 at 48 kHz, tags)

Sound effects: the Kenney CC0 packs (exposit/assets/sfx/kenney/, licence in exposit/assets/LICENSES.md) replace our
synthesised effects where a recorded one exists (KENNEY map); the synthesised one is the fallback.
  sfx(name) -> mono float32 at 48 kHz, or None

YouTube master:
  duck(voice, music, sr) -> music ducked by FFmpeg sidechaincompress, keyed by the voice
      (threshold -30 dB, ratio 6, attack 20 ms, release 300 ms)
  master(x, sr, lufs=-14, tp=-1) -> two-pass linear loudnorm (EBU R128 integrated loudness; true peak)
"""
from __future__ import annotations
import hashlib, json, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from . import config

SR = 48000
CACHE = config.DATA / "cache" / "music"
KENNEY_DIR = config.ROOT / "exposit" / "assets" / "sfx" / "kenney"

CUES = {
    "intro":    dict(seconds=8.0, markers=[(0.0, "thin"), (4.0, "build"), (7.0, "swell")], fade_in=0.3, fade_out=0.6),
    "sting":    dict(seconds=2.5, markers=[(0.0, "swell"), (1.6, "end")], fade_in=0.02, fade_out=0.8),
    "thinking": dict(seconds=30.0, markers=[(0.0, "drone")], fade_in=1.0, fade_out=1.0),
    "outro":    dict(seconds=12.0, markers=[(0.0, "resolve"), (8.0, "end")], fade_in=0.5, fade_out=3.0),
}

# our effect name -> Kenney file (pack/file stem). Chosen by ear-free rule: the same role (click, confirm, error ...).
KENNEY = {
    "pop": "interface-sounds/drop_002", "type": "interface-sounds/click_002", "keyclick": "interface-sounds/click_004",
    "highlight": "interface-sounds/select_002", "enter": "interface-sounds/maximize_006",
    "ding": "interface-sounds/confirmation_002", "chime": "interface-sounds/confirmation_001",
    "buzz": "interface-sounds/error_006", "glitch": "interface-sounds/glitch_002", "flip": "interface-sounds/switch_002",
    "soft": "interface-sounds/pluck_001", "callout": "interface-sounds/bong_001",
    "thud": "impact-sounds/impactSoft_heavy_001", "clunk": "impact-sounds/impactMetal_light_002",
    "stamp": "impact-sounds/impactPunch_medium_000", "splat": "impact-sounds/impactSoft_medium_002",
}


def _ff(args, data: bytes | None = None):
    return subprocess.run([config.ffmpeg_exe(), "-hide_banner", "-nostats", *args], input=data, capture_output=True, check=True)


def _fade(x, sr, fi, fo):
    n = len(x)
    e = np.ones(n, np.float32)
    a, b = int(fi * sr), int(fo * sr)
    if a: e[:a] = np.linspace(0, 1, a)
    if b: e[n - b:] = np.minimum(e[n - b:], np.linspace(1, 0, b))
    return x * e


def cue(kind: str, mood: str = "lofi-uplifting", seconds: float | None = None, seed: int = 7):
    from .render import music as M
    spec = CUES[kind]
    secs = float(seconds or spec["seconds"])
    key = hashlib.sha1(json.dumps([kind, mood, secs, seed, spec], sort_keys=True).encode()).hexdigest()[:16]
    wav, meta = CACHE / f"{kind}_{key}.wav", CACHE / f"{kind}_{key}.json"
    tags = dict(kind=kind, mood=mood, bpm=M.MOODS.get(mood, M.MOODS["suspense"])["bpm"], seconds=secs, seed=seed)
    if wav.exists():
        a, _ = sf.read(str(wav), dtype="float32")
        return a, json.loads(meta.read_text())
    a = M.score(secs, spec["markers"], mood, seed)[: int(secs * SR)]
    a = _fade(a.astype(np.float32), SR, spec["fade_in"], spec["fade_out"])
    CACHE.mkdir(parents=True, exist_ok=True)
    sf.write(str(wav), a, SR, subtype="FLOAT")
    meta.write_text(json.dumps(tags, indent=1))
    return a, tags


def library() -> list[dict]:
    """Every cached cue's tags (for the agents to choose from)."""
    return [dict(json.loads(p.read_text()), wav=str(p.with_suffix(".wav"))) for p in sorted(CACHE.glob("*.json"))]


_SFX_CACHE: dict = {}


def sfx(name: str):
    if name in _SFX_CACHE:
        return _SFX_CACHE[name]
    out = None
    rel = KENNEY.get(name)
    if rel:
        p = KENNEY_DIR / f"{rel}.ogg"
        if p.exists():
            a, sr = sf.read(str(p), dtype="float32", always_2d=True)
            a = a.mean(axis=1)
            if sr != SR:
                a = resample_poly(a, SR, sr).astype(np.float32)
            out = (a / (float(np.max(np.abs(a))) or 1.0) * 0.9).astype(np.float32)
    _SFX_CACHE[name] = out
    return out


def duck(voice: np.ndarray, music: np.ndarray, sr: int = SR, threshold_db: float = -30.0, ratio: float = 6.0,
         attack_ms: float = 20.0, release_ms: float = 300.0) -> np.ndarray:
    """FFmpeg sidechaincompress: music is the main input, the voice is the key. Same length as `music`."""
    import tempfile
    n = len(music)
    v = np.zeros(n, np.float32); v[: min(n, len(voice))] = voice[:n]
    with tempfile.TemporaryDirectory() as d:
        mv, vv = Path(d) / "m.wav", Path(d) / "v.wav"
        sf.write(str(mv), music.astype(np.float32), sr, subtype="FLOAT")
        sf.write(str(vv), v, sr, subtype="FLOAT")
        thr = 10 ** (threshold_db / 20)
        p = _ff(["-i", str(mv), "-i", str(vv), "-filter_complex",
                 f"[0:a][1:a]sidechaincompress=threshold={thr:.5f}:ratio={ratio}:attack={attack_ms}:release={release_ms}:makeup=1",
                 "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"])
    y = np.frombuffer(p.stdout, np.float32).copy()
    return np.pad(y, (0, max(0, n - len(y))))[:n]


def master(x: np.ndarray, sr: int = SR, lufs: float = -14.0, tp: float = -1.0, channels: int = 1) -> np.ndarray:
    """Two-pass linear loudnorm. x: mono (n,) or stereo (n, 2). Returns the same shape."""
    x = np.asarray(x, np.float32)
    ch = 1 if x.ndim == 1 else x.shape[1]
    raw = np.ascontiguousarray(x).tobytes()
    inp = ["-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "-"]
    m1 = _ff([*inp, "-af", f"loudnorm=I={lufs}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"], raw)
    m = json.loads(re.findall(r"\{[^{}]*\}", m1.stderr.decode("utf-8", "ignore"))[-1])
    af = (f"loudnorm=I={lufs}:TP={tp}:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample={sr}")
    p = _ff([*inp, "-af", af, "-f", "f32le", "-ac", str(ch), "-ar", str(sr), "-"], raw)
    y = np.frombuffer(p.stdout, np.float32).copy()
    y = y.reshape(-1, ch) if ch > 1 else y
    n = len(x)
    if len(y) < n:
        y = np.concatenate([y, np.zeros((n - len(y),) + y.shape[1:], np.float32)])
    return y[:n]


def measure(x: np.ndarray, sr: int = SR) -> dict:
    """EBU R128 integrated loudness and true peak (FFmpeg ebur128, peak=true)."""
    x = np.asarray(x, np.float32)
    ch = 1 if x.ndim == 1 else x.shape[1]
    p = _ff(["-f", "f32le", "-ar", str(sr), "-ac", str(ch), "-i", "-", "-af", "ebur128=peak=true", "-f", "null", "-"],
            np.ascontiguousarray(x).tobytes())
    log = p.stderr.decode("utf-8", "ignore")
    tail = log[log.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    tpk = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail).group(1))
    return {"lufs": i, "true_peak_db": tpk}
