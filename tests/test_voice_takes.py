"""Pro upgrade 2: automatic best-take selection (exposit/voice_takes.py). The recogniser is faked."""
import json
import numpy as np
import soundfile as sf
from exposit import voice_takes as VT

SR = 24000


def tone(seconds, f0=140.0, f1=None, amp=0.3):
    """A voiced line: harmonics gliding from f0 to f1 (a rise when f1 > f0)."""
    t = np.arange(int(seconds * SR)) / SR
    f = np.linspace(f0, f1 or f0, len(t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (amp * sum(np.sin(k * ph) / k for k in range(1, 6))).astype(np.float32)


def write(p, a):
    sf.write(str(p), a, SR)
    return p


def fake(words_with_times):
    return lambda a: [{"w": w, "s": s, "e": e} for w, s, e in words_with_times]


def test_pitch_tracker_sees_a_rise():
    # a 120 -> 150 Hz glide: median of the last fifth (~147 Hz) minus median of the first half (~127.5 Hz) = +2.46 st
    rise, rng = VT.pitch_stats(tone(1.2, 120, 150), SR)
    assert 2.0 < rise < 2.9
    flat, _ = VT.pitch_stats(tone(1.2, 130), SR)
    assert abs(flat) < 0.7


def test_word_errors_and_tail_artefact(tmp_path):
    text = "What's the difference?"
    clean = write(tmp_path / "a.wav", np.concatenate([tone(0.8), np.zeros(int(0.3 * SR), np.float32)]))
    junk = write(tmp_path / "b.wav", np.concatenate([tone(0.8), np.zeros(int(0.2 * SR), np.float32), tone(0.5)]))
    good = VT.score(clean, text, recognise=fake([("What's", 0.0, 0.25), ("the", 0.25, 0.35), ("difference?", 0.35, 0.78)]))
    bad = VT.score(junk, text, recognise=fake([("What's", 0.0, 0.25), ("the", 0.25, 0.35), ("difference?", 0.35, 0.78),
                                               ("different.", 1.0, 1.3), ("7", 1.35, 1.45)]))
    assert good["words"] == 0 and good["tail"] == 0
    assert bad["words"] > 0 and bad["tail"] > 0.2
    assert bad["score"] > good["score"]


def test_numbers_match_spoken_digits(tmp_path):
    w = write(tmp_path / "n.wav", tone(1.0))
    s = VT.score(w, "at three in the morning", recognise=fake([("at", 0, .1), ("3", .1, .3), ("in", .3, .4), ("the", .4, .5), ("morning", .5, .9)]))
    assert s["words"] == 0


def test_pick_prefers_the_curious_rise_and_writes_scores(tmp_path):
    text = "So they're competitors?"
    rec = fake([("So", 0, .2), ("they're", .2, .45), ("competitors?", .45, 1.1)])
    falling = write(tmp_path / "f.wav", tone(1.1, 150, 120))
    rising = write(tmp_path / "r.wav", tone(1.1, 120, 150))
    best = VT.pick([falling, rising], text, "curious", out=tmp_path / "line.wav", recognise=rec)
    assert best["wav"] == str(rising)
    j = json.loads((tmp_path / "line.takes.json").read_text())
    assert j["picked"] == str(rising) and len(j["takes"]) == 2
    assert (tmp_path / "line.wav").exists()


def test_misread_word_loses(tmp_path):
    text = "Kubernetes runs them"
    a = write(tmp_path / "a.wav", tone(1.0)); b = write(tmp_path / "b.wav", tone(1.0))
    ok = VT.score(a, text, recognise=fake([("Kubernetes", 0, .5), ("runs", .5, .7), ("them", .7, .95)]))
    misread = VT.score(b, text, recognise=fake([("Cooper", 0, .25), ("Netties", .25, .5), ("runs", .5, .7), ("them", .7, .95)]))
    assert misread["score"] > ok["score"]


def test_curious_prefers_natural_rise_over_dramatic(tmp_path):
    text = "So they're competitors?"
    rec = fake([("So", 0, .2), ("they're", .2, .45), ("competitors?", .45, 1.1)])
    natural = write(tmp_path / "n.wav", tone(1.1, 120, 160))      # ~+3.5 st by the tracker's measure
    dramatic = write(tmp_path / "d.wav", tone(1.1, 110, 230))     # ~+9 st
    best = VT.pick([dramatic, natural], text, "curious", recognise=rec)
    assert best["wav"] == str(natural)
