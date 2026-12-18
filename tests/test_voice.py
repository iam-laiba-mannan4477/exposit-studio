"""Pro upgrade 1: the broadcast voice chain, room tone and breath gaps (exposit/voice.py)."""
import numpy as np
import pytest
from exposit import voice as V

SR = V.SR


def _speechlike(seconds=3.0, seed=1):
    """A voiced test signal: a 140 Hz buzz with harmonics, syllable-like amplitude bursts, plus 40 Hz rumble."""
    t = np.arange(int(seconds * SR)) / SR
    buzz = sum(np.sin(2 * np.pi * 140 * k * t) / k for k in range(1, 12))
    env = np.clip(np.sin(2 * np.pi * 3.5 * t), 0, None) ** 2
    rumble = 0.3 * np.sin(2 * np.pi * 40 * t)
    return (0.2 * buzz * env + rumble).astype(np.float32)


def _band_energy(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    p = np.abs(np.fft.rfft(x)) ** 2
    return float(p[(f >= lo) & (f < hi)].sum())


def test_breath_gaps_follow_punctuation():
    assert V.breath_gap("What's the difference?") == 0.35
    assert V.breath_gap("That's a container.") == 0.30
    assert V.breath_gap("Here's the thing:") == 0.25
    assert V.breath_gap("and I froze...") == 0.45
    assert V.breath_gap('He said "yes."') == 0.30
    assert V.breath_gap("no punctuation") == 0.22


def test_room_tone_level_and_never_digital_silence():
    r = V.room_tone(2.0)
    rms_db = 20 * np.log10(np.sqrt(np.mean(r ** 2)))
    assert abs(rms_db - V.ROOM_DB) < 0.5
    assert np.count_nonzero(r == 0) < 10


def test_room_tone_length_is_exact_and_polish_keeps_every_length():
    for n in (27, 49, 54, 61, 98, 24000, 24001, 71999):         # int(n / SR * SR) is n - 1 for 27, 49, 54, 61, 98
        assert len(V.room_tone(n / SR, SR)) == n
        assert len(V.room_tone(0, SR, samples=n)) == n
    x = _speechlike(0.37)[:8883]                                  # not a whole number of milliseconds
    assert len(V.polish(x)) == len(x)


def test_chain_keeps_length_and_timing():
    x = _speechlike()
    assert len(V.chain(x)) == len(x)
    # no time shift: short clicks at known times come out at the same times (within 2 ms; one video frame is 33 ms)
    c = np.zeros(SR * 3, np.float32)
    burst = (np.hanning(48) * 0.5 * np.sin(np.arange(48) * 2 * np.pi * 2000 / SR)).astype(np.float32)
    for t in (0.5, 1.5, 2.5):
        c[int(t * SR):int(t * SR) + 48] = burst
    y = V.chain(c)
    ref = int(np.argmax(np.abs(burst)))
    for t in (0.5, 1.5, 2.5):
        i = int(t * SR)
        assert abs(int(np.argmax(np.abs(y[i - 1200:i + 1200]))) - 1200 - ref) <= 0.002 * SR


def test_chain_cuts_rumble_and_hits_loudness():
    x = _speechlike()
    y = V.chain(x)
    rumble_before = _band_energy(x, 30, 50) / _band_energy(x, 100, 4000)
    rumble_after = _band_energy(y, 30, 50) / _band_energy(y, 100, 4000)
    assert rumble_after < rumble_before / 4                      # the 80 Hz high-pass
    assert np.max(np.abs(y)) <= 0.95                             # the limiter (-1 dBFS) and TP -1.5
    import subprocess, json, re
    from exposit import config
    p = subprocess.run([config.ffmpeg_exe(), "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", "loudnorm=print_format=json", "-f", "null", "-"], input=y.tobytes(), capture_output=True)
    m = json.loads(re.findall(r"\{[^{}]*\}", p.stderr.decode())[-1])
    assert abs(float(m["input_i"]) - V.VOICE_LUFS) < 1.5


def test_polish_adds_room_tone_under_silence():
    x = np.concatenate([_speechlike(1.0), np.zeros(SR, np.float32), _speechlike(1.0)])
    y = V.polish(x)
    gap = y[int(1.2 * SR): int(1.8 * SR)]
    assert np.count_nonzero(gap) == len(gap)                     # never digital zero between lines
    assert 20 * np.log10(np.sqrt(np.mean(gap ** 2))) < -50      # and quiet


def test_narrate_scene_uses_auto_gaps_and_polish(tmp_path, monkeypatch):
    from exposit import tts
    monkeypatch.setattr(tts, "synth_sentence", lambda s, *a, **k: _speechlike(1.0))
    t = tts.narrate_scene(["Is it?", "Yes."], tmp_path / "s.wav", measure=False)
    s0, s1 = t["sentences"]
    assert s1["s"] - s0["e"] == pytest.approx(0.35, abs=0.002)  # "?" -> 0.35 s
    assert t["polish"] is True and t["gap"] == "auto"
