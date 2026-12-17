"""G3 preview audio: voice (line WAVs cut to the timeline, broadcast chain), calm bed from the cached music library,
chapter stings, Kenney CC0 effects on the cues, side-chain ducking, master -14 LUFS / -1 dBTP.
Run in the container from /app: /opt/venv/bin/python docs/plans/ai-agents-long/audio_mix.py
Out: out/preview_audio.wav and out/audio-report.json (loudness, music/effects level under the voice)."""
import json, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import timeline, scenes
from exposit import music_lib as ML, voice as V

SR = ML.SR          # 48 kHz
VSR = V.SR          # 24 kHz (voice chain)


def to48(a, sr):
    if a.ndim > 1:
        a = a.mean(axis=1)
    return (resample_poly(a, SR, sr) if sr != SR else a).astype(np.float32)


def voice_track(tl):
    n = int(tl.end * VSR) + VSR
    out = np.zeros(n, dtype=np.float32)
    for u in tl.ids:
        a, sr = sf.read(str(timeline.A / f"{u}.wav"), dtype="float32")
        if a.ndim > 1:
            a = a.mean(axis=1)
        if sr != VSR:
            a = resample_poly(a, VSR, sr).astype(np.float32)
        a = a[int(tl.cut[u] * VSR):]
        i = int(tl.start[u] * VSR)
        out[i:i + len(a)] += a[: n - i]
    y = V.chain(out, VSR)                      # high-pass, presence, de-ess, compress, limit, -16 LUFS (voice.polish minus its
    return (y + V.room_tone(len(y) / VSR + 1, VSR)[:len(y)]).astype(np.float32)   # off-by-one room tone) + room tone


def events(pv):
    """(time, kind, name): sfx names are music_lib.KENNEY keys; stings are music cues."""
    # word cues are calibrated from pixels (calibrate.py): they land 25 ms before their word; structure cues use their midpoint
    L = lambda cu: cu.word_t - 0.025 if hasattr(cu, "word_t") else cu.t0 + 0.5 * cu.dur
    ev = []
    add = lambda cu, name: ev.append((L(cu), "sfx", name))
    for cu in (pv.b2, pv.b3, pv.b4):
        add(cu, "pop")
    add(pv.dup, "buzz"); add(pv.flag, "buzz"); add(pv.stamp1, "stamp"); add(pv.chat_out, "enter")
    for cu in sum((pv.nin[n][:1] for n in pv.nin), []):
        if cu.name.startswith("montage group"):
            add(cu, "pop")
    for cu in (pv.t_tools, pv.t_mem, pv.h_in, pv.ow, pv.g_in, pv.pages):
        add(cu, "soft")
    for cu in (pv.lp_goal, pv.lp_think, pv.lp_pick, pv.lp_act, pv.lp_obs, pv.lp_stop):
        add(cu, "highlight")
    add(pv.code_in, "type")
    for cu, _ in pv.focus:
        add(cu, "highlight")
    add(pv.q_in, "pop"); add(pv.myth, "stamp")
    for cu in (pv.eq_model, pv.eq_tools, pv.eq_loop, pv.eq_mem):
        add(cu, "pop")
    for cu in (pv.ans1, pv.ans2):
        add(cu, "ding")
    for cu in pv.sc:
        add(cu, "flip")
    add(pv.down, "buzz"); add(pv.desk, "pop"); add(pv.m_box, "pop"); add(pv.ag_morph, "flip")
    ev.append((pv.card1.t0, "sting", ""))
    ev.append((pv.card2.t0, "sting", ""))
    ev.append((pv.card1.t0 + 0.05, "sfx", "chime")); ev.append((pv.card2.t0 + 0.05, "sfx", "chime"))
    return sorted(ev)


def bed(dur):
    """Calm bed: the cached 'thinking' cue (30 s) looped with 2 s crossfades, an 'intro' rise under the cold open."""
    th, _ = ML.cue("thinking", "calm")
    n = int(dur * SR) + SR
    out = np.zeros(n, dtype=np.float32)
    x, xf = len(th), 2 * SR
    pos = 0
    while pos < n:
        seg = th.copy()
        if pos:
            seg[:xf] *= np.linspace(0, 1, xf)
        seg[-xf:] *= np.linspace(1, 0, xf)
        out[pos:pos + len(seg)] += seg[: n - pos]
        pos += x - xf
    intro, _ = ML.cue("intro", "calm")
    out[:len(intro)] = out[:len(intro)] * 0.4 + intro[: n]
    return out


def main():
    tl = timeline.Timeline(timeline.preview_ids())
    pv = scenes.Preview(tl)
    voice = to48(voice_track(tl), VSR)
    n = int((tl.end + 0.5) * SR)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]
    music = bed(tl.end + 0.5)[:n]
    music = ML.duck(voice, music * 0.35, SR)
    fx = np.zeros(n, dtype=np.float32)
    cache = {}
    for t, kind, name in events(pv):
        i = int(t * SR)
        if kind == "sting":
            s, _ = ML.cue("sting", "calm")
            s = s * 0.9
        else:
            if name not in cache:
                cache[name] = ML.sfx(name)
            s = cache[name]
            if s is None:
                continue
        if 0 <= i < n:
            fx[i:i + len(s)] += s[: n - i] * (1.0 if kind == "sting" else 0.7)
    # levels under the voice (AGENTS.md: music >= 28 dB, effects >= 18 dB under)
    rms = lambda x, m: float(np.sqrt(np.mean(x[m] ** 2)) + 1e-9)
    talk = np.abs(voice) > 0.01
    v = rms(voice, talk)
    mus_g = min(1.0, v * 10 ** (-30 / 20) / rms(music, talk))
    fx_pk = float(np.max(np.abs(fx)) or 1.0)
    fx_g = min(1.0, float(np.max(np.abs(voice))) * 10 ** (-19 / 20) / fx_pk)
    mix = voice + music * mus_g + fx * fx_g
    st = ML.master(np.stack([mix, mix], 1).astype(np.float32), SR, -14.0, -1.0)     # master the STEREO signal (dual mono adds 3 LU)
    mono = st[:, 0]
    out = P / "out"; out.mkdir(exist_ok=True)
    sf.write(str(out / "preview_audio.wav"), st, SR)
    m = ML.measure(st, SR)
    rep = dict(duration=round(len(mono) / SR, 2), loudness=m, music_below_voice_db=round(20 * np.log10(v / (rms(music * mus_g, talk))), 1),
               effects_peak_below_voice_peak_db=round(20 * np.log10(float(np.max(np.abs(voice))) / (fx_pk * fx_g)), 1), events=len(events(pv)))
    (out / "audio-report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
