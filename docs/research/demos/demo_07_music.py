"""Demo 7: the mix. Narration: wtd-devops-1 s5 + s6 (Chatterbox), with the ambient bed and cue effects.
BEFORE: the old path (synthesised effects, envelope duck, no master; mux normalised to -16 LUFS one-pass).
AFTER: Kenney CC0 effects, FFmpeg sidechain ducking, a two-pass -14 LUFS / -1 dBTP master, then a library
chapter sting and the outro cue."""
import sys, tempfile
from pathlib import Path
import numpy as np, soundfile as sf
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import music_lib as L, sound
import demo_tools as D

A = R / "docs" / "plans" / "wtd-devops-1" / "audio"
d5 = sf.info(str(A / "s5.wav")).duration
nar = [(0.3, str(A / "s5.wav")), (0.3 + d5 + 0.4, str(A / "s6.wav"))]
dur = 0.3 + d5 + 0.4 + sf.info(str(A / "s6.wav")).duration + 1.0
ev = [(0.4, "pop"), (2.0, "highlight"), (d5 * 0.6, "ding"), (d5 + 1.2, "thud"), (d5 + 3.0, "pop"), (dur - 2.5, "chime")]

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    real = (L.sfx, L.duck, L.master, L.measure)
    L.sfx = lambda n: None
    L.duck = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("old path"))
    L.master = lambda x, *a, **k: x
    L.measure = lambda *a, **k: {}
    sound.mix(nar, ev, dur, str(d / "b.wav"))
    L.sfx, L.duck, L.master, L.measure = real
    L._SFX_CACHE.clear()
    b, _ = sf.read(str(d / "b.wav"), dtype="float32")
    b = L.master(b, L.SR, -16.0, -1.5)                    # what mux did before (approximated with two-pass)
    sf.write(str(d / "before.wav"), b, L.SR)
    info = sound.mix(nar, ev, dur, str(d / "a.wav"))
    a, _ = sf.read(str(d / "a.wav"), dtype="float32")
    sting, _ = L.cue("sting"); outro, _ = L.cue("outro")
    tail = np.concatenate([np.zeros(int(0.5 * L.SR), np.float32), sting, np.zeros(int(0.4 * L.SR), np.float32), outro[: 8 * L.SR]])
    tail = L.master(np.stack([tail, tail], 1), L.SR, -20.0, -1.0)   # library cues sit under the -14 voice master
    sf.write(str(d / "after.wav"), np.concatenate([a, tail]), L.SR)
    print("after mix:", {k: info[k] for k in ("lufs", "true_peak_db")})
    D.audio_ab(d / "before.wav", d / "after.wav", H / "07_music.mp4", "7. Mix: -14 LUFS, sidechain, library, Kenney SFX",
               ["Synthesised effects; envelope duck;", "-16 LUFS"],
               [f"Kenney CC0 effects; FFmpeg sidechain ducking;", f"two-pass master: {info['lufs']} LUFS, {info['true_peak_db']} dBTP;",
                "then a library chapter sting and the outro cue"])
print(H / "07_music.mp4")
