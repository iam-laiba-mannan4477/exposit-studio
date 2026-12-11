"""Pro upgrade 7: YouTube master (-14 LUFS, -1 dBTP), sidechain ducking, music library cache, Kenney CC0 effects."""
import numpy as np
import pytest
from exposit import music_lib as L, sound

SR = L.SR


def voice_bursts(sec=6.0):
    t = np.arange(int(sec * SR)) / SR
    v = 0.3 * np.sin(2 * np.pi * 180 * t) * ((t % 2.0) < 1.0)      # 1 s talk, 1 s gap
    return v.astype(np.float32)


def test_master_hits_minus_14_lufs_and_true_peak():
    x = (0.05 * np.random.default_rng(1).standard_normal(SR * 8)).astype(np.float32)
    y = L.master(np.stack([x, x], 1), SR)
    m = L.measure(y, SR)
    assert abs(m["lufs"] - -14.0) < 1.0
    assert m["true_peak_db"] <= -0.9
    assert y.shape == (len(x), 2)


def test_sidechain_ducks_music_under_voice_only():
    v = voice_bursts()
    music = (0.1 * np.sin(2 * np.pi * 220 * np.arange(len(v)) / SR)).astype(np.float32)
    d = L.duck(v, music, SR)
    rms = lambda a: float(np.sqrt(np.mean(a ** 2)))
    talk, gap = d[int(0.4 * SR):int(0.9 * SR)], d[int(1.6 * SR):int(1.95 * SR)]
    assert rms(talk) < rms(gap) * 0.5                               # >= 6 dB lower while the voice speaks
    assert len(d) == len(music)


def test_music_cue_is_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "CACHE", tmp_path)
    a, tags = L.cue("sting")
    assert tags["kind"] == "sting" and tags["bpm"] > 0
    assert len(a) == int(2.5 * SR)
    a, _ = L.cue("sting")                                            # the first read from the cache
    b, _ = L.cue("sting")
    assert np.array_equal(a, b) and len(list(tmp_path.glob("*.wav"))) == 1
    assert L.library()[0]["kind"] == "sting"


def test_every_kenney_mapping_exists_and_is_cc0():
    for name in L.KENNEY:
        s = L.sfx(name)
        assert s is not None and 0.01 < len(s) / SR < 4.0, name
    lic = (L.KENNEY_DIR / "interface-sounds" / "License.txt").read_text()
    assert "Creative Commons Zero, CC0" in lic


def test_mix_masters_to_youtube_loudness(tmp_path):
    import soundfile as sf
    v = voice_bursts(8.0)
    sf.write(str(tmp_path / "v.wav"), v, SR)
    r = sound.mix([(0.5, str(tmp_path / "v.wav"))], [(1.0, "pop"), (3.0, "ding")], 9.0, str(tmp_path / "m.wav"))
    assert abs(r["lufs"] - -14.0) < 1.0 and r["true_peak_db"] <= -0.9
