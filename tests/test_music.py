"""The generated score (render/music.py) and its mastering: deterministic, every mood renders, gaps are quiet,
loudness and peak land on target."""
import numpy as np

from exposit.render import music


def test_every_mood_renders_and_is_deterministic():
    for mood in music.MOODS:
        a = music.score(6.0, [(0, "sec:pulse"), (3.0, "boom")], mood)
        b = music.score(6.0, [(0, "sec:pulse"), (3.0, "boom")], mood)
        assert len(a) == 6 * music.SR and np.array_equal(a, b) and np.max(np.abs(a)) <= 0.91


def test_gap_is_near_silent():
    x = music.score(8.0, [(0, "sec:pulse"), (4.0, "gap")])
    rms = lambda s: float(np.sqrt(np.mean(s ** 2)))
    gap = x[int(4.08 * music.SR):int(4.32 * music.SR)]
    before = x[int(3.2 * music.SR):int(3.9 * music.SR)]
    assert rms(gap) < rms(before) * 0.15


def test_mastering_hits_loudness_and_peak():
    x = music.score(10.0, [(0, "sec:swell")])
    for _ in range(3):
        x = music.limit(x * 10 ** ((-14 - music.lufs(x)) / 20), -1.5)
    assert abs(music.lufs(x) - -14) < 0.6
    assert 20 * np.log10(np.max(np.abs(x))) <= -1.49
