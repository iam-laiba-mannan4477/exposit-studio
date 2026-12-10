"""Generated score: a fully synthesised music bed (numpy/scipy only, nothing downloaded, so no licence question).

score(duration, markers, mood) returns mono float32 at 48 kHz. The structure follows markers, (time, name) pairs that
productions place on their scenes as cue actions "score:<name>":
  sec:<section>  switch the layer mix (drone, pulse, thin, dark, resolve, build, swell, end). Section changes start
                 0.15 s early (a J-cut: the music moves before the picture cuts).
  boom           a deep sub boom.            gap    0.4 s of near-silence (tension gap).
  riser          a ~3 s riser that lands with a soft hit at the marker (ends there).
  swell          a short reverse swell into the marker (before a reveal).
  major          one bar in the parallel major (a moment of clarity), then back to minor.
Moods: "suspense-soft" (D minor, 56 BPM, a quiet documentary: ONLY a warm sine/triangle pad on Dm - Bb - F - A, two
bars per chord, and a sparse felt-piano note every 2-4 s with long reverb; markers: "swell" = one soft low swell into
the marker, "major" = one bar of D major, "fade" = a gentle fade from the marker; everything else is ignored),
"suspense" (D minor, 72 BPM, dark tech-thriller), "uplifting" (D major, 96 BPM, brighter), "calm" (F major,
64 BPM, soft). Layers: a low drone (sine + filtered saw, slow filter sweep), a pulse (muted heartbeat kick on beats 1
and 3 + a ticking click), a sparse 4-note motif every 4 bars (felt-piano/pluck with long reverb), textures (filtered
noise air, reverse swells), and a low string-like pad in the darker sections. All layers sit on one beat grid from t=0.
"""
from __future__ import annotations
import numpy as np
from scipy.signal import butter, lfilter, fftconvolve

SR = 48000
MOODS = {
    "suspense-soft": dict(bpm=56, root=36.71, minor=True, motif=[], bright=0.0, air=0.0),   # see score_soft
    "suspense": dict(bpm=72, root=36.71, minor=True, motif=[293.66, 349.23, 440.0, 554.37], bright=0.0, air=1.0),   # D1; D-F-A-C#
    "uplifting": dict(bpm=96, root=36.71, minor=False, motif=[293.66, 369.99, 440.0, 587.33], bright=0.6, air=0.6),   # D-F#-A-D
    "calm": dict(bpm=64, root=43.65, minor=False, motif=[349.23, 440.0, 523.25, 659.25], bright=0.3, air=0.8),       # F-A-C-E
    "lofi-uplifting": dict(bpm=84, root=43.65, minor=False, motif=[349.23, 440.0, 523.25, 587.33], bright=0.25, air=0.45),   # F major, light and soft (paper-explainer)
}
# layer gains per section: drone, tick, kick, motif, pad, air
SECTIONS = {"drone": (1.0, 0.8, 0.0, 0.0, 0.0, 0.5), "pulse": (1.0, 0.8, 1.0, 1.0, 0.0, 0.6), "thin": (1.0, 0.7, 0.0, 0.0, 0.0, 0.4),
            "dark": (1.1, 0.5, 0.9, 1.0, 1.0, 0.5), "resolve": (1.0, 0.5, 0.6, 1.0, 0.8, 0.6), "build": (1.0, 0.9, 1.0, 1.0, 0.5, 0.7),
            "swell": (1.25, 1.0, 1.1, 1.2, 1.0, 1.0), "end": (0.6, 0.0, 0.0, 0.0, 0.0, 0.3)}
J_CUT = 0.15


def _filt(x, f, kind="low", order=2):
    f = np.atleast_1d(f) / (SR / 2)
    b, a = butter(order, f if len(f) > 1 else f[0], btype=kind)
    return lfilter(b, a, x)


def _saw(f, t):
    return 2 * ((f * t) % 1.0) - 1


def _reverb(x, secs=2.6, seed=11, wet=0.45):
    rng = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (SR * secs / 6.5))
    ir = _filt(ir, 3500)
    ir /= np.sqrt(np.sum(ir ** 2))
    return x * (1 - wet) + fftconvolve(x, ir)[: len(x)] * wet * 1.4


def _env_from(markers, n, beat):
    """Per-sample gains for the 6 layers, following sec:* markers (0.15 s early, 0.6 s crossfades)."""
    g = np.zeros((6, n), dtype=np.float32)
    secs = sorted((max(0.0, t - J_CUT), nm[4:]) for t, nm in markers if nm.startswith("sec:") and nm[4:] in SECTIONS)
    if not secs or secs[0][0] > 0:
        secs.insert(0, (0.0, "drone"))
    cur = np.array(SECTIONS[secs[0][1]], dtype=np.float32)
    idx = np.arange(n) / SR
    for i, (t0, nm) in enumerate(secs):
        t1 = secs[i + 1][0] if i + 1 < len(secs) else n / SR + 1
        new = np.array(SECTIONS[nm], dtype=np.float32)
        a, b = int(t0 * SR), min(n, int(t1 * SR))
        if b <= a:
            continue
        k = np.clip((idx[a:b] - t0) / 0.6, 0, 1)
        g[:, a:b] = cur[:, None] * (1 - k) + new[:, None] * k
        cur = new
    return g


def _tri(f, t):
    """A soft triangle: three odd harmonics only (no buzz)."""
    w = 2 * np.pi * f * t
    return (np.sin(w) - np.sin(3 * w) / 9 + np.sin(5 * w) / 25) * 0.81


SOFT_CHORDS = [[146.83, 174.61, 220.0], [116.54, 146.83, 174.61], [174.61, 220.0, 261.63], [110.0, 138.59, 164.81]]   # Dm Bb F A
D_MAJOR = [146.83, 185.0, 220.0]


def score_soft(duration: float, markers: list[tuple[float, str]], seed: int = 7) -> np.ndarray:
    """suspense-soft: a warm pad and sparse felt piano, nothing else."""
    n = int(duration * SR)
    t = np.arange(n) / SR
    bar = 4 * 60.0 / 56
    seg = 2 * bar                                         # one chord every 2 bars
    majors = [tt for tt, nm in markers if nm == "major"]
    pad = np.zeros(n)
    xf = 1.6                                              # slow crossfades between chords
    for ci in range(int(duration / seg) + 2):
        a0 = ci * seg - xf
        chord = SOFT_CHORDS[ci % 4]
        a, b = max(0, int(a0 * SR)), min(n, int((ci + 1) * seg * SR + xf * SR))
        if b <= a:
            continue
        tt = t[a:b]
        env = np.clip((tt - a0) / (2 * xf), 0, 1) * np.clip(((ci + 1) * seg + xf - tt) / (2 * xf), 0, 1)
        env = np.sin(env * np.pi / 2) ** 2
        for k, f in enumerate(chord):
            pad[a:b] += (np.sin(2 * np.pi * f * tt) * 0.6 + _tri(f * 0.5, tt) * 0.25 + np.sin(2 * np.pi * f * 2 * tt + k) * 0.05) * env / 3
    for tm in majors:                                     # one bar of D major, blended over the minor chord
        a, b = int(max(0, tm - 0.4) * SR), int(min(duration, tm + bar + 0.6) * SR)
        if b <= a:
            continue
        tt = t[a:b]
        env = np.clip((tt - (tm - 0.4)) / 0.6, 0, 1) * np.clip((tm + bar + 0.6 - tt) / 0.8, 0, 1)
        maj = sum(np.sin(2 * np.pi * f * tt) * 0.6 + _tri(f * 0.5, tt) * 0.25 for f in D_MAJOR) / 3
        pad[a:b] = pad[a:b] * (1 - env) + maj * env
    pad = _filt(pad, 1400) * (0.9 + 0.1 * np.sin(2 * np.pi * t / 11.0))
    # sparse felt piano: one soft note every 2-4 s from the current chord, an octave up, long gentle reverb
    rng = np.random.default_rng(seed)
    piano = np.zeros(n)
    pn = int(3.5 * SR)
    pt = np.arange(pn) / SR
    tm = 1.2
    while tm < duration - 0.5:
        ci = int(tm / seg) % 4
        chord = D_MAJOR if any(m - 0.2 <= tm <= m + bar for m in majors) else SOFT_CHORDS[ci]
        f = chord[int(rng.integers(0, 3))] * 2
        note = (np.sin(2 * np.pi * f * pt) + 0.18 * np.sin(2 * np.pi * f * 2 * pt) * np.exp(-pt * 4)) * np.exp(-pt * 1.1)
        note *= np.clip(pt / 0.012, 0, 1)
        i = int(tm * SR)
        piano[i:i + pn] += _filt(note, 1800)[: max(0, n - i)] * (0.75 + 0.25 * rng.random())
        tm += 2.0 + 2.0 * rng.random()
    piano = _reverb(piano, 4.0, seed + 1, 0.55) * 0.35
    out = pad * 0.55 + piano
    for tm2, nm in markers:
        if nm == "swell":                                 # one soft low swell into the marker (sines only)
            a = max(0, int((tm2 - 2.2) * SR))
            i = min(n, int((tm2 + 0.6) * SR))
            tt = t[a:i] - (tm2 - 2.2)
            env = np.where(tt < 2.2, (tt / 2.2) ** 2, np.clip(1 - (tt - 2.2) / 0.6, 0, 1))
            out[a:i] += (np.sin(2 * np.pi * 73.42 * t[a:i]) * 0.5 + np.sin(2 * np.pi * 110.0 * t[a:i]) * 0.25) * env * 0.5
        elif nm == "fade":                                # a gentle fade under the final diagram
            a = int(tm2 * SR)
            if a < n:
                out[a:] *= np.clip(1 - (t[a:] - tm2) / 5.0, 0.35, 1)
        elif nm == "sec:end":                             # the end slide: the pad alone, quiet
            a = int(tm2 * SR)
            if a < n:
                out[a:] = pad[a:] * 0.55 * 0.35 + piano[a:] * 0.2
    fade = np.clip(t / 2.0, 0, 1) * np.clip((duration - t) / 2.0, 0, 1)
    out = out * fade
    pk = float(np.max(np.abs(out)) or 1.0)
    return (out / pk * 0.9).astype(np.float32)


def score(duration: float, markers: list[tuple[float, str]] | None = None, mood: str = "suspense", seed: int = 7) -> np.ndarray:
    if mood == "suspense-soft":
        return score_soft(duration, sorted(markers or []), seed)
    M = MOODS.get(mood, MOODS["suspense"])
    markers = sorted(markers or [])
    n = int(duration * SR)
    t = np.arange(n) / SR
    beat = 60.0 / M["bpm"]
    bar = 4 * beat
    rng = np.random.default_rng(seed)
    G = _env_from(markers, n, beat)
    majors = [tt for tt, nm in markers if nm == "major"]
    major_mask = np.zeros(n, dtype=np.float32)
    for tt in majors:                                     # one bar of the parallel major, eased in and out
        a, b = int(tt * SR), int(min(n, (tt + bar) * SR))
        if b > a:
            major_mask[a:b] = 1.0
    major_mask = _filt(major_mask, 3) if majors else major_mask
    dark = np.clip(G[4] / 1.0, 0, 1)                         # the pad marks the darker sections: motif an octave down
    # 1. drone: sine + filtered saw on root and fifth, with a slow filter sweep
    r, fifth = M["root"], M["root"] * 1.5
    sweep = 0.5 + 0.5 * np.sin(2 * np.pi * t / (bar * 4))
    saw = _saw(r, t) + 0.7 * _saw(fifth, t)
    drone = (np.sin(2 * np.pi * r * t) * 0.6 + np.sin(2 * np.pi * fifth * t) * 0.35
             + _filt(saw, 180) * (1 - sweep) * 0.5 + _filt(saw, 520) * sweep * 0.35)
    third = r * 4 * (2 ** (3 / 12) if M["minor"] else 2 ** (4 / 12))     # a quiet third two octaves up, minor/major
    third_maj = r * 4 * 2 ** (4 / 12)
    drone += (np.sin(2 * np.pi * third * t) * (1 - major_mask) + np.sin(2 * np.pi * third_maj * t) * major_mask) * 0.12
    drone = _filt(drone, 900) * 0.32
    # 2. pulse: a muted heartbeat kick on beats 1 and 3, and a ticking click on every beat
    kick = np.zeros(n)
    tick = np.zeros(n)
    kn = int(0.35 * SR)
    kt = np.arange(kn) / SR
    k_one = np.sin(2 * np.pi * (48 + 40 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 11)
    k_one = _filt(k_one, 160) * 0.9
    cn = int(0.03 * SR)
    c_one = _filt(rng.standard_normal(cn), [5000, 11000], "band") * np.exp(-np.arange(cn) / cn * 7) * 0.25
    for b_i in range(int(duration / beat) + 1):
        i = int(b_i * beat * SR)
        if i >= n:
            break
        if b_i % 4 in (0, 2):
            kick[i:i + kn] += k_one[: n - i] * (1.0 if b_i % 4 == 0 else 0.75)
            i2 = i + int(0.18 * SR)                          # the heartbeat's second, softer thump
            kick[i2:i2 + kn] += k_one[: max(0, n - i2)] * 0.45
        tick[i:i + cn] += c_one[: n - i] * (1.0 if b_i % 2 == 0 else 0.6)
    # 3. motif: four sparse plucks over the first bar of every 4 bars, long reverb
    motif = np.zeros(n)
    pn = int(2.2 * SR)
    pt = np.arange(pn) / SR
    for m_i in range(int(duration / (bar * 4)) + 1):
        for j, f in enumerate(M["motif"]):
            i = int((m_i * bar * 4 + j * beat) * SR)
            if i >= n:
                break
            down = 0.5 if dark[i] > 0.5 else 1.0
            ff = f * down
            if M["minor"] and j == 1 and major_mask[i] > 0.5:  # F -> F# in the major bar
                ff *= 2 ** (1 / 12)
            note = (np.sin(2 * np.pi * ff * pt) + 0.35 * np.sin(2 * np.pi * ff * 2 * pt) * np.exp(-pt * 6)
                    + 0.12 * np.sin(2 * np.pi * ff * 3 * pt) * np.exp(-pt * 10))
            note *= np.exp(-pt * 2.4) * np.clip(pt / 0.006, 0, 1)
            motif[i:i + pn] += _filt(note, 2600)[: n - i] * (0.8 if j else 1.0)
    motif = _reverb(motif, 3.2, seed + 1, 0.55) * 0.22
    # pad: low string-like saws on root, fifth and third (minor, or major in the major bar), slow attack
    pad_f = [r * 2, fifth * 2, r * 4 * 2 ** (3 / 12)]
    pad = sum(_saw(f * (1 + d), t) for f in pad_f[:2] for d in (-0.003, 0.004)) * 0.5
    pad += (_saw(pad_f[2], t) * (1 - major_mask) + _saw(r * 4 * 2 ** (4 / 12), t) * major_mask) * 0.4
    pad = _filt(pad, 700) * 0.09 * (0.85 + 0.15 * np.sin(2 * np.pi * t / 5.3))
    # 4. textures: filtered noise air (always, quiet), reverse swells and risers, booms, gaps
    air = _filt(rng.standard_normal(n), [300, 2400], "band") * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9.1)) * 0.025 * M["air"]
    out = drone * G[0] + tick * G[1] * 0.9 + kick * G[2] * 0.55 + motif * G[3] + pad * G[4] + air * G[5]
    for tt, nm in markers:
        i = int(tt * SR)
        if nm == "boom":                                    # a deep sub boom
            bn = int(2.2 * SR)
            bt = np.arange(bn) / SR
            boom = np.sin(2 * np.pi * (34 + 24 * np.exp(-bt * 8)) * bt) * np.exp(-bt * 2.2) * 0.9
            boom += _filt(rng.standard_normal(bn), 120) * np.exp(-bt * 9) * 0.6
            out[i:i + bn] += boom[: max(0, n - i)]
        elif nm in ("riser", "swell"):                      # ends AT the marker
            ln = 3.0 if nm == "riser" else 1.4
            a = max(0, int((tt - ln) * SR))
            m = i - a
            if m <= 0:
                continue
            rt = np.arange(m) / SR
            k = rt / ln
            noise = _filt(rng.standard_normal(m), [400, 6000], "band") * k ** 2.2 * 0.22
            if nm == "riser":
                f = 110 * 2 ** (k * 2)
                noise += np.sin(2 * np.pi * np.cumsum(f) / SR) * k ** 2 * 0.12
            out[a:i] += noise[: max(0, min(m, n - a))]
            if nm == "riser" and i < n:                    # the soft hit where it lands
                hn = int(1.6 * SR)
                ht = np.arange(hn) / SR
                hit = (np.sin(2 * np.pi * 55 * ht) * 0.6 + _filt(rng.standard_normal(hn), 2500) * 0.25) * np.exp(-ht * 3.5)
                out[i:i + hn] += _reverb(hit, 2.0, seed + 3, 0.4)[: n - i] * 0.7
    for tt, nm in markers:                                  # gaps last: near-silence for 0.4 s
        if nm == "gap":
            a, b = int(tt * SR), int(min(n, (tt + 0.4) * SR))
            ramp = int(0.04 * SR)
            gmask = np.ones(n)
            gmask[a:b] = 0.06
            gmask[max(0, a - ramp):a] = np.linspace(1, 0.06, a - max(0, a - ramp))
            gmask[b:b + ramp] = np.linspace(0.06, 1, len(gmask[b:b + ramp]))
            out = out * gmask
    fade = np.clip(t / 1.2, 0, 1) * np.clip((duration - t) / 1.5, 0, 1)
    out = out * fade
    pk = float(np.max(np.abs(out)) or 1.0)
    return (out / pk * 0.9).astype(np.float32)


# ------------------------------------------------------------------ loudness (ITU-R BS.1770, 48 kHz)
def lufs(x: np.ndarray) -> float:
    """Integrated loudness of a mono signal at 48 kHz (K-weighting, 400 ms blocks, absolute and relative gates)."""
    y = lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x)
    y = lfilter([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621], y)
    blk, hop = int(0.4 * SR), int(0.1 * SR)
    if len(y) < blk:
        return -70.0
    ms = np.array([np.mean(y[i:i + blk] ** 2) for i in range(0, len(y) - blk + 1, hop)])
    ld = -0.691 + 10 * np.log10(ms + 1e-12)
    g = ms[ld > -70]
    if not len(g):
        return -70.0
    rel = -0.691 + 10 * np.log10(np.mean(g)) - 10
    g2 = ms[(ld > -70) & (ld > rel)]
    return float(-0.691 + 10 * np.log10(np.mean(g2) + 1e-12))


def limit(x: np.ndarray, ceiling_db: float = -1.5, look: float = 0.005, release: float = 0.08) -> np.ndarray:
    """A look-ahead peak limiter: no sample above the ceiling, smooth gain changes."""
    c = 10 ** (ceiling_db / 20)
    from scipy.ndimage import maximum_filter1d
    w = max(1, int(look * SR))
    pk = maximum_filter1d(np.abs(x), size=2 * w + 1)
    need = np.minimum(1.0, c / np.maximum(pk, 1e-9))
    a = np.exp(-1.0 / (release * SR))
    g = lfilter([1 - a], [1, -a], need)                    # smooth the release
    g = np.minimum(g, need)                                # but never let a peak through
    y = x * g
    return np.clip(y, -c, c)
