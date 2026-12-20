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
    best = VT.pick([falling, rising], text, "curious", out=tmp_path / "line.wav", recognise=rec, trim=False)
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
    best = VT.pick([dramatic, natural], text, "curious", recognise=rec, trim=False)
    assert best["wav"] == str(natural)


# ---- tail trim (2026-12-12): Chatterbox adds junk words after the line ("kernel. juvenile. mineral") ----
SR16 = 16000


def two_part(script_s, gap_s, junk_s):
    return np.concatenate([tone(script_s), np.zeros(int(gap_s * SR), np.float32), tone(junk_s, 220)]) if junk_s else tone(script_s)


def junk_recogniser(script_end=1.0, junk_at=1.1, last_clip_at=None):
    """A fake whisper: the script words end at script_end; a junk word is heard if the audio runs past junk_at + 0.2 s;
    the last scripted word is lost if the audio is cut before last_clip_at."""
    def rec(a, _text=None):
        n = len(a) / SR16
        words = [("A", 0.0, 0.2), ("401", 0.2, script_end - 0.4), ("unauthorized", script_end - 0.4, script_end)]
        if last_clip_at is not None and n < last_clip_at:
            words = words[:-1]
        if n > junk_at + 0.2:
            words += [("juvenile.", junk_at, junk_at + 0.3), ("mineral", junk_at + 0.35, junk_at + 0.5)]
        return words if isinstance(words[0], dict) else [{"w": w, "s": s, "e": e} for w, s, e in words]
    return rec


TEXT = "A 401 unauthorized"


def test_trim_cuts_the_junk_after_the_last_word(tmp_path):
    raw = write(tmp_path / "t.wav", two_part(1.0, 0.1, 0.5))          # 1.6 s: script, a gap, junk
    rec = junk_recogniser()
    res = VT.trim_takes([{"wav": raw, "text": TEXT, "spoken": "A four oh one unauthorized"}],
                        recognise=lambda a, t: rec(a), aligner=lambda items: [{"end": 1.0}])[0]
    a, sr = sf.read(res["wav"])
    assert 1.0 < len(a) / sr < 1.2 and res["end_source"] == "ctc" and res["junk_start"] == 1.1
    assert abs(a[-1]) < 1e-3                                           # the 30 ms fade-out ends in silence
    assert sf.info(str(raw)).frames == int(1.6 * SR)                   # the raw take is untouched


def test_pick_after_trimming_prefers_the_clean_take_and_flags_nothing_extra(tmp_path):
    clean = write(tmp_path / "c.wav", two_part(1.0, 0, 0))
    junky = write(tmp_path / "j.wav", two_part(1.0, 0.1, 0.5))
    rec = junk_recogniser()
    best = VT.pick([junky, clean], TEXT, out=tmp_path / "line.wav", recognise=rec, aligner=lambda items: [{"end": 1.0}] * len(items))
    j = json.loads((tmp_path / "line.takes.json").read_text())
    assert best["ok"] and all(t["extra"] == 0 and t["trail_extra"] == 0 for t in j["takes"])    # after trimming: nothing extra
    assert any("juvenile." in t["raw_heard"] for t in j["takes"])                              # and the raw junk was recorded


def test_extra_words_without_a_trim_cost_a_lot(tmp_path):
    junky = write(tmp_path / "j.wav", two_part(1.0, 0.1, 0.5))
    s = VT.score(junky, TEXT, recognise=junk_recogniser())
    assert s["extra"] == 2 and s["trail_extra"] == 2 and not s["rejected"] and s["score"] >= 50


def test_a_clipped_last_word_widens_the_cut(tmp_path):
    raw = write(tmp_path / "t.wav", two_part(1.0, 0.1, 0.5))
    rec = junk_recogniser(last_clip_at=1.03)                           # the aligner ended early: 0.80 + 0.15 clips the last word
    res = VT.trim_takes([{"wav": raw, "text": TEXT, "spoken": "A four oh one unauthorized"}],
                        recognise=lambda a, t: rec(a), aligner=lambda items: [{"end": 0.8}])[0]
    assert res["widened"] >= 1 and res["cut"] >= 1.03


def test_every_take_wrong_means_no_pick_and_a_stale_file_is_removed(tmp_path):
    a = write(tmp_path / "a.wav", tone(1.0)); b = write(tmp_path / "b.wav", tone(1.0))
    out = write(tmp_path / "line.wav", tone(0.3))                      # an old pick from an untrimmed run
    rec = fake([("A", 0, .2), ("four", .2, .5), ("oh", .5, .7), ("one", .7, 1.0)])      # "unauthorized" is missing
    best = VT.pick([a, b], TEXT, out=out, recognise=rec, trim=False)
    assert best["ok"] is False and best["rejected"] and not out.exists()
    assert json.loads(out.with_suffix(".takes.json").read_text())["picked"] is None


def test_compare_ignores_spacing_and_number_formatting():
    ref = VT._words("OAuth 2.0 grants limited access")
    assert not VT.compare(ref, VT._words("OAuth 2 .0 grants limited access"))["missing"]
    assert not VT.compare(VT._words("uses containerd"), VT._words("uses container d"))["missing"]
    assert not VT.compare(VT._words("P99 latency"), VT._words("p 99 latency"))["missing"]
    c = VT.compare(VT._words("answers with a 429"), VT._words("answers with a 429 29"))
    assert not c["extra"] and not c["missing"]            # a number said in pieces is ONE token
    c = VT.compare(VT._words("answers with a 429"), VT._words("answers with a 429 and"))
    assert c["extra"] == [4] and not c["missing"]
    assert VT.compare(VT._words("Too many requests too fast"), VT._words("requests too fast"))["missing"]


def test_wh_question_detection_skips_filler_words():
    from exposit.voice_takes import is_wh_question as w
    assert w("What's the difference?") and w("Why?") and w("So how does it work?") and w("Okay, but which one?")
    assert not w("Is it fast?") and not w("So is it fast?") and not w("How it works.")


def test_x86_matches_x_eighty_six():
    from exposit import voice_takes as V
    c = V.compare(V._words("the x eighty-six machine code"), V._words("the X86 machine code"))
    assert not c["missing"] and not c["extra"]
