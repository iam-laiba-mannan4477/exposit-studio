"""Sound design made from scratch with numpy: a soft ambient bed, cue sounds, and the final mix.
Nothing is downloaded, so there is no licence question."""
from __future__ import annotations
import numpy as np
import soundfile as sf
from scipy.signal import butter, lfilter, resample_poly

SR = 48000


def _lp(x, cutoff):
    b, a = butter(2, cutoff / (SR / 2), btype="low")
    return lfilter(b, a, x)


def music_bed(duration: float, seed: int = 7) -> np.ndarray:
    """A slow pad on a four-chord loop. Quiet by design."""
    n = int(duration * SR)
    t = np.arange(n) / SR
    chords = [[220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [130.81, 196.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]]
    bar = 6.0
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    for ci in range(int(duration / bar) + 2):
        ch = chords[ci % 4]
        s0 = int((ci * bar - 1.0) * SR)
        ln = int((bar + 2.0) * SR)
        tt = np.arange(ln) / SR
        env = np.clip(tt / 1.6, 0, 1) * np.clip((bar + 2.0 - tt) / 1.6, 0, 1)
        seg = np.zeros(ln)
        for f in ch:
            for det in (-0.25, 0.0, 0.31):
                seg += np.sin(2 * np.pi * (f + det) * tt + rng.uniform(0, 6.28)) / 12
            seg += np.sin(2 * np.pi * f * 2 * tt) / 60
        seg *= env
        a, b = max(0, s0), min(n, s0 + ln)
        if b > a:
            out[a:b] += seg[a - s0: b - s0]
    out = _lp(out, 1800) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.08 * t))
    return out.astype(np.float32)


def blip(freq: float = 880.0, dur: float = 0.22) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * freq * t) * np.exp(-t * 22) * 0.5 + np.sin(2 * np.pi * freq * 1.5 * t) * np.exp(-t * 30) * 0.2).astype(np.float32)


def whoosh(dur: float = 0.7, seed: int = 3) -> np.ndarray:
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(n)
    t = np.arange(n) / n
    env = np.sin(np.pi * t) ** 2
    lo = _lp(x, 900)
    hi = _lp(x, 3500)
    return ((lo * (1 - t) + hi * t) * env * 0.35).astype(np.float32)


def tick() -> np.ndarray:
    t = np.arange(int(0.05 * SR)) / SR
    return (np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 90) * 0.25).astype(np.float32)


def keys(seed: int = 5) -> np.ndarray:
    """Soft keyboard clicks: four short filtered noise ticks over 0.32 s (generated)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(0.36 * SR), dtype=np.float32)
    for j in range(4):
        n = int(0.018 * SR)
        x = _lp(rng.standard_normal(n), 4000) * np.exp(-np.arange(n) / n * 6)
        i = int((0.02 + 0.08 * j + 0.012 * rng.random()) * SR)
        out[i:i + n] += (x * 0.16).astype(np.float32)
    return out


def thud() -> np.ndarray:
    """A low thud: a decaying 58 Hz sine with a short noise attack (generated)."""
    t = np.arange(int(0.45 * SR)) / SR
    body = np.sin(2 * np.pi * 58 * t) * np.exp(-t * 9) * 0.55
    hit = _lp(np.random.default_rng(9).standard_normal(len(t)), 300) * np.exp(-t * 40) * 0.4
    return (body + hit).astype(np.float32)


def ticks(n: int = 9, dur: float = 0.9) -> np.ndarray:
    """Soft ticks for a rolling counter: n ticks that slow down like the roll (ease-out), quieter as they go."""
    out = np.zeros(int((dur + 0.06) * SR), dtype=np.float32)
    tk = tick() * 0.6
    for j in range(n):
        k = j / max(1, n - 1)
        i = int(dur * (1 - (1 - k) ** 2) * SR)
        out[i:i + len(tk)] += tk[: len(out) - i] * (1 - 0.5 * k)
    return out


def rise(dur: float = 7.0) -> np.ndarray:
    """A gentle rising tone (a soft sine glide with a fifth above), fading in and out."""
    t = np.arange(int(dur * SR)) / SR
    f = 196.0 * 2 ** (t / dur)                          # one octave over the sweep
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.clip(t / 1.2, 0, 1) * np.clip((dur - t) / 0.8, 0, 1)
    return ((np.sin(ph) * 0.18 + np.sin(ph * 1.5) * 0.06) * env).astype(np.float32)


def chime() -> np.ndarray:
    """A clean unlock chime: two bell partials, a short ring."""
    t = np.arange(int(0.6 * SR)) / SR
    return (np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 7) * 0.35 + np.sin(2 * np.pi * 1975.5 * t) * np.exp(-t * 10) * 0.18
            + np.sin(2 * np.pi * 2637.0 * t) * np.exp(-t * 16) * 0.08).astype(np.float32)


def buzz() -> np.ndarray:
    """A muted failure buzz: a low square-ish tone through a low-pass, short and soft (generated)."""
    t = np.arange(int(0.32 * SR)) / SR
    x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.5 + np.sin(2 * np.pi * 220 * t) * 0.3
    env = np.clip(t / 0.02, 0, 1) * np.exp(-t * 7)
    return (_lp(x, 700) * env * 0.4).astype(np.float32)


def vault() -> np.ndarray:
    """A deep vault-door thud: a 42 Hz body, a metallic ring and a low noise hit (generated)."""
    t = np.arange(int(0.9 * SR)) / SR
    body = np.sin(2 * np.pi * 42 * t) * np.exp(-t * 5) * 0.6
    ring = (np.sin(2 * np.pi * 410 * t) * 0.10 + np.sin(2 * np.pi * 633 * t) * 0.06) * np.exp(-t * 6)
    hit = _lp(np.random.default_rng(21).standard_normal(len(t)), 240) * np.exp(-t * 30) * 0.5
    return (body + ring + hit).astype(np.float32)


def keyclick() -> np.ndarray:
    """A metallic key-slot click: two bright, very short partials (generated)."""
    t = np.arange(int(0.12 * SR)) / SR
    return ((np.sin(2 * np.pi * 3100 * t) * 0.25 + np.sin(2 * np.pi * 4700 * t) * 0.12) * np.exp(-t * 70)
            + _lp(np.random.default_rng(4).standard_normal(len(t)), 6000) * np.exp(-t * 200) * 0.1).astype(np.float32)


def clunk() -> np.ndarray:
    """A lock clunk with a teal shimmer: a low knock, then a soft high shimmer (generated)."""
    t = np.arange(int(0.8 * SR)) / SR
    knock = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 18) * 0.5 + _lp(np.random.default_rng(6).standard_normal(len(t)), 900) * np.exp(-t * 60) * 0.3
    sh = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate((1760, 2217, 2637))) / 3 * np.clip((t - 0.06) / 0.05, 0, 1) * np.exp(-t * 4) * 0.12
    return (knock + sh).astype(np.float32)


def glitch_fx() -> np.ndarray:
    """A soft digital glitch: four short bit-crushed noise bursts (generated)."""
    rng = np.random.default_rng(13)
    out = np.zeros(int(0.16 * SR), dtype=np.float32)
    for j in range(4):
        n = int(0.025 * SR)
        x = np.round(rng.standard_normal(n) * 3) / 3 * np.exp(-np.arange(n) / n * 3) * 0.12
        out[int(j * 0.035 * SR):int(j * 0.035 * SR) + n] += x.astype(np.float32)
    return out


def stamp_fx() -> np.ndarray:
    """A rubber-stamp hit: a dull low thump with a papery noise slap (generated)."""
    t = np.arange(int(0.3 * SR)) / SR
    return (np.sin(2 * np.pi * 120 * t) * np.exp(-t * 28) * 0.45
            + _lp(np.random.default_rng(8).standard_normal(len(t)), 2500) * np.exp(-t * 45) * 0.3).astype(np.float32)


def pen_fx() -> np.ndarray:
    """A pen scribble on paper: band-passed noise in quick zig-zag strokes (generated)."""
    t = np.arange(int(0.42 * SR)) / SR
    n = np.random.default_rng(31).standard_normal(len(t))
    b, a = butter(2, [1800 / (SR / 2), 6500 / (SR / 2)], btype="band")
    strokes = np.clip(np.sin(2 * np.pi * 11 * t), 0, 1) ** 0.6 * np.clip(t / 0.02, 0, 1) * np.clip((0.42 - t) / 0.08, 0, 1)
    return (lfilter(b, a, n) * strokes * 0.5).astype(np.float32)


def pop_fx() -> np.ndarray:
    """A soft pop for kinetic text: a quick downward pitch blip (generated)."""
    t = np.arange(int(0.12 * SR)) / SR
    f = 900 * np.exp(-t * 18) + 260
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 32) * 0.5).astype(np.float32)


def hmm_fx() -> np.ndarray:
    """A soft "hmm" whoosh: an airy noise swell with a low hummed tone under it (generated)."""
    t = np.arange(int(0.8 * SR)) / SR
    env = np.sin(np.pi * np.clip(t / 0.8, 0, 1)) ** 1.5
    air = _lp(np.random.default_rng(17).standard_normal(len(t)), 1400) * 0.35
    hum = (np.sin(2 * np.pi * 146.8 * t) + 0.4 * np.sin(2 * np.pi * 220.0 * t)) * 0.18 * (1 + 0.1 * np.sin(2 * np.pi * 5 * t))
    return ((air + hum) * env).astype(np.float32)


def ding_fx() -> np.ndarray:
    """A bright "aha" ding: a bell on G6 with an octave partial (generated)."""
    t = np.arange(int(0.9 * SR)) / SR
    return (np.sin(2 * np.pi * 1568 * t) * np.exp(-t * 5) * 0.32 + np.sin(2 * np.pi * 3136 * t) * np.exp(-t * 9) * 0.12
            + np.sin(2 * np.pi * 4704 * t) * np.exp(-t * 14) * 0.05).astype(np.float32)


def tear_fx() -> np.ndarray:
    """A paper tear: a run of crackly high-passed noise grains that speeds up (generated)."""
    rng = np.random.default_rng(23)
    n = int(0.55 * SR)
    out = np.zeros(n, dtype=np.float32)
    pos = 0.0
    while pos < 0.5:
        i, ln = int(pos * SR), int(rng.uniform(0.004, 0.012) * SR)
        g = rng.standard_normal(ln) * np.hanning(ln) * rng.uniform(0.3, 0.8)
        out[i:i + ln] += g[: n - i].astype(np.float32)
        pos += rng.uniform(0.006, 0.02) * (1 - pos)
    b, a = butter(2, 1500 / (SR / 2), btype="high")
    y = lfilter(b, a, out)
    return (y / (np.max(np.abs(y)) or 1.0) * 0.6).astype(np.float32)


def flip_fx() -> np.ndarray:
    """A page flip: a soft paper flutter with a light slap at the end (generated)."""
    t = np.arange(int(0.45 * SR)) / SR
    n = np.random.default_rng(29).standard_normal(len(t))
    flutter = _lp(n, 3500) * (0.5 + 0.5 * np.sin(2 * np.pi * 26 * t)) * np.sin(np.pi * np.clip(t / 0.36, 0, 1)) * 0.35
    slap = _lp(np.random.default_rng(30).standard_normal(len(t)), 2200) * np.exp(-np.clip(t - 0.34, 0, None) * 60) * (t > 0.34) * 0.4
    return (flutter + slap).astype(np.float32)


def splat_fx() -> np.ndarray:
    """An ink splat: a wet low thud with a short spray (generated)."""
    t = np.arange(int(0.4 * SR)) / SR
    body = np.sin(2 * np.pi * 90 * t * (1 - 0.4 * t)) * np.exp(-t * 16) * 0.5
    spray = _lp(np.random.default_rng(37).standard_normal(len(t)), 4000) * np.exp(-t * 22) * 0.25
    return (body + spray).astype(np.float32)


FX_BELOW_VOICE_DB = 18.0                                  # every effect stays at least this far under the voice peak


SFX = {"keys": keys, "thud": thud, "whoosh_soft": lambda: whoosh(0.5) * 0.5,"packet": lambda: blip(740), "highlight": lambda: blip(988, 0.18), "callout": lambda: blip(587, 0.3),
       "count": lambda: blip(1174, 0.16), "enter": lambda: blip(523, 0.3), "transition": whoosh, "type": tick,
       "soft": lambda: blip(660, 0.2) * 0.45, "ticks": ticks, "rise": rise, "chime": chime, "buzz": buzz}         # end-slide lines: quieter than cue sounds
SFX.update(vault=vault, keyclick=keyclick, clunk=clunk, glitch=glitch_fx, stamp=stamp_fx)
SFX.update(pen=pen_fx, pop=pop_fx, hmm=hmm_fx, ding=ding_fx, tear=tear_fx, flip=flip_fx, splat=splat_fx)   # paper-explainer


def bass_hit() -> np.ndarray:
    """A cinematic sub hit: a 70 -> 34 Hz pitch drop with a soft click and a short low tail (generated)."""
    t = np.arange(int(1.1 * SR)) / SR
    f = 34 + 40 * np.exp(-t * 14)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2) * 0.8
    click = _lp(np.random.default_rng(21).standard_normal(len(t)), 900) * np.exp(-t * 60) * 0.35
    return (body + click).astype(np.float32)


def riser_short() -> np.ndarray:
    """A 0.9 s riser: band-passed noise sweeping up with a rising sine; its energy peaks at the very end (generated)."""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(31).standard_normal(n)
    sweep = _lp(noise, 6000) - _lp(noise, 300)
    env = (t / 0.9) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(180 * 2 ** (t / 0.9 * 2.0)) / SR) * 0.25
    return ((sweep * 0.5 + tone) * env * np.clip((0.9 - t) / 0.02, 0, 1)).astype(np.float32)


def music_hit() -> np.ndarray:
    """A low D minor chord stab with a bloom of reverb tail: the musical accent on big beats (generated)."""
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((73.4, 0.5), (110.0, 0.35), (146.8, 0.3), (174.6, 0.22), (220.0, 0.18)))
    return (x * np.exp(-t * 2.6) * np.clip(t / 0.01, 0, 1) * 0.6).astype(np.float32)


def shimmer() -> np.ndarray:
    """A short glassy sparkle for glows and seals (generated)."""
    n = int(0.6 * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d in ((1568, 7), (2093, 9), (2637, 12), (3136, 15)))
    return (x * 0.12).astype(np.float32)


SFX.update(bass_hit=bass_hit, riser_short=riser_short, music_hit=music_hit, shimmer=shimmer)


def mix(narration: list[tuple[float, str]], events: list[tuple[float, str]], duration: float, out_wav: str,
        music: bool = True, sfx: bool = True, recorded: list[tuple[float, str]] | None = None,
        score: np.ndarray | None = None) -> dict:
    """narration: (start_seconds, wav_path) per scene. events: (time, sfx name). Writes a 48 kHz stereo wav.
    With `score` (render/music.py, mono 48 kHz): the score replaces the ambient bed, is side-chain ducked under the
    voice (about 24 dB under it while speaking, about 14 dB under it in gaps), and the master is set to about -14 LUFS
    integrated with a -1.5 dBFS peak limiter (no clipping)."""
    n = int(duration * SR) + SR // 4
    voice = np.zeros(n, dtype=np.float32)
    for start, path in narration:
        a, sr = sf.read(path, dtype="float32")
        if a.ndim > 1:
            a = a.mean(axis=1)
        if sr != SR:
            a = resample_poly(a, SR, sr).astype(np.float32)
        i = int(start * SR)
        voice[i:i + len(a)] += a[: max(0, n - i)]
    peak = float(np.max(np.abs(voice)) or 1.0)
    voice *= 0.89 / peak
    fx = np.zeros(n, dtype=np.float32)
    if sfx:
        cache: dict = {}
        for tm, name in events:
            if name not in SFX:
                continue
            if name not in cache:                                  # a recorded Kenney CC0 effect first (pro upgrade 7)
                from . import music_lib
                rec_ = music_lib.sfx(name) if SR == music_lib.SR else None
                cache[name] = rec_ * 0.6 if rec_ is not None else SFX[name]()
            s = cache[name]
            i = int(tm * SR)
            if 0 <= i < n:
                fx[i:i + len(s)] += s[: n - i]
    fx *= 0.16
    ceiling = 0.89 * 10 ** (-FX_BELOW_VOICE_DB / 20)       # voice peaks at 0.89
    fpk = float(np.max(np.abs(fx))) if sfx else 0.0
    if fpk > ceiling:
        fx *= ceiling / fpk
    bed = np.zeros(n, dtype=np.float32)
    if music:
        bed = music_bed(n / SR)[:n]
        fade = np.clip(np.arange(n) / (1.5 * SR), 0, 1) * np.clip((n - np.arange(n)) / (2.0 * SR), 0, 1)
        try:                                              # FFmpeg sidechaincompress keyed by the voice (pro upgrade 7)
            from . import music_lib
            bed = music_lib.duck(voice, (bed * fade * 0.20).astype(np.float32), SR)
        except Exception:                                 # fallback: the envelope duck
            env = _lp(np.abs(voice), 6)
            bed = bed * (1.0 - 0.6 * np.clip(env / 0.08, 0, 1)) * fade * 0.20
    if score is not None and music:
        return _master(voice, fx, score, n, out_wav, sfx)
    rec = np.zeros(n, dtype=np.float32)                   # recorded sound (footage effects), at its own level
    for start, path in recorded or []:
        a, sr = sf.read(path, dtype="float32")
        if a.ndim > 1:
            a = a.mean(axis=1)
        if sr != SR:
            a = resample_poly(a, SR, sr).astype(np.float32)
        i = int(start * SR)
        rec[i:i + len(a)] += a[: max(0, n - i)]
    out = voice + fx + bed + rec * 0.8
    out = np.tanh(out * 1.05) / np.tanh(1.05) * 0.94
    stereo = np.stack([out, out], axis=1).astype(np.float32)
    meta = {}
    try:                                                  # the YouTube master: -14 LUFS, -1 dBTP (pro upgrade 7)
        from . import music_lib
        stereo = music_lib.master(stereo, SR, TARGET_LUFS, -1.0)
        meta = music_lib.measure(stereo, SR)
    except Exception as e:
        meta = {"master_error": str(e)[:120]}
    sf.write(out_wav, stereo, SR)
    return {"duration": n / SR, "peak": float(np.max(np.abs(stereo))), "music": music, "sfx": sfx, **meta}


SCORE_GAP_DB, SCORE_SPEECH_DB, TARGET_LUFS, PEAK_DB = 22.0, 30.0, -14.0, -1.5   # music: 30 dB under speech, 22 dB under in gaps
SCORE_FX_GAIN = 0.55                                       # effects are softer again with a score (about -5 dB)


def _master(voice, fx, score, n, out_wav, sfx):
    """The score path: side-chain ducking, loudness to TARGET_LUFS and a PEAK_DB look-ahead limiter."""
    from .render import music as M
    bed = np.zeros(n, dtype=np.float32)
    bed[: min(n, len(score))] = score[:n]
    env = np.abs(voice)
    a_att, a_rel = np.exp(-1 / (0.3 * SR)), np.exp(-1 / (0.3 * SR))       # smooth: 300 ms attack and release
    fol = lfilter([1 - a_rel], [1, -a_rel], env)                    # a smoothed voice level
    speaking = np.clip(fol / (0.25 * (np.percentile(fol[fol > 1e-4], 75) if np.any(fol > 1e-4) else 1.0)), 0, 1)
    speaking = lfilter([1 - a_att], [1, -a_att], speaking)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)) or 1e-9)
    act = voice[fol > 0.02]
    v_rms = rms(act) if len(act) else 0.1
    level = v_rms * 10 ** (-SCORE_GAP_DB / 20) / rms(bed[np.abs(bed) > 1e-5] if np.any(np.abs(bed) > 1e-5) else bed)
    duck = 10 ** (-(SCORE_SPEECH_DB - SCORE_GAP_DB) / 20)
    bed = bed * level * (1 - speaking * (1 - duck))
    fx = fx * SCORE_FX_GAIN
    out = voice + (fx if sfx else 0) + bed
    # measured on 100 ms windows (after the 2 s fade-in): speech = voice within 12 dB of its speech level; gap = voice
    # more than 40 dB below it. Both compare the music to the voice's speech level (RMS).
    wn = SR // 10
    k0 = 2 * SR // wn
    vw = np.array([rms(voice[i:i + wn]) for i in range(0, n - wn, wn)])[k0:]
    mw = np.array([rms(bed[i:i + wn]) for i in range(0, n - wn, wn)])[k0:]
    spw, gpw = vw > v_rms * 10 ** (-12 / 20), vw < v_rms * 10 ** (-40 / 20)
    pw = lambda x: float(np.sqrt(np.mean(x ** 2))) if len(x) else None
    under = lambda m: round(float(20 * np.log10(v_rms / m)), 1) if m else None
    levels = {"music_under_voice_speaking_db": under(pw(mw[spw])),
              "music_under_voice_gaps_db": under(pw(mw[gpw])), "gap_windows": int(gpw.sum()),
              "fx_peak_under_voice_peak_db": round(float(20 * np.log10(np.max(np.abs(voice)) / (np.max(np.abs(fx)) + 1e-9))), 1) if sfx else None}
    # The file is stereo with two identical channels: BS.1770 sums both, +3.01 dB over the mono reading. The limiter
    # leaves 0.8 dB for the AAC encoder's overshoot, so the encoded MP4 peaks at about PEAK_DB.
    stereo_lufs = lambda x: M.lufs(x) + 3.01
    for _ in range(3):                                              # loudness, then the limiter, twice over
        out = out * 10 ** ((TARGET_LUFS - stereo_lufs(out)) / 20)
        out = M.limit(out, PEAK_DB - 0.8)
    out = out.astype(np.float32)
    sf.write(out_wav, np.stack([out, out], axis=1), SR)
    pk = float(np.max(np.abs(out)))
    return {"duration": n / SR, "peak": pk, "peak_db": round(float(20 * np.log10(pk + 1e-12)), 2), "lufs": round(float(M.lufs(out) + 3.01), 2),
            "music": True, "sfx": sfx, "score": True, **levels}
