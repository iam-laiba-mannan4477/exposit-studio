"""Pro upgrade 3: lip-flap (exposit/render/lipsync.py) and Stick's talking mouth."""
import numpy as np
import skia
from exposit.render import lipsync, stick as ST

SR = 24000


def speech(words, dur):
    a = np.zeros(int(dur * SR), np.float32)
    for w in words:
        i, j = int(w["s"] * SR), int(w["e"] * SR)
        tt = np.arange(j - i) / SR
        a[i:j] = 0.3 * np.sin(2 * np.pi * 150 * tt) * np.sin(np.pi * tt / (tt[-1] + 1e-9))
    return a


W = [{"w": "Containers", "s": 0.2, "e": 0.8}, {"w": "share", "s": 1.1, "e": 1.5}]


def test_closed_outside_words_open_inside():
    m = lipsync.Mouth(W, speech(W, 2.0))
    assert m.shape(0.05) == 0 and m.shape(1.9) == 0
    assert m.shape(0.5) >= 2                              # mid-word, loud: open
    assert all(m.shape(t) >= 1 for t in np.arange(0.27, 0.73, 1 / 30))


def test_beat_between_separated_words_and_no_one_frame_flicker():
    m = lipsync.Mouth(W, speech(W, 2.0))
    assert min(m.shape(t) for t in np.arange(0.8, 1.1, 1 / 30)) == 0
    s = m.shapes
    runs, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        runs.append(j - i); i = j
    assert min(runs[1:]) >= 2


def test_offset_shifts_the_track():
    a = lipsync.Mouth(W, speech(W, 2.0))
    b = lipsync.Mouth(W, speech(W, 2.0), offset=0.4)
    assert b.shape(0.9) == a.shape(0.5)


def test_words_only_without_audio():
    m = lipsync.Mouth(W)
    assert m.shape(0.5) == 3 and m.shape(0.95) == 0


def _mouth_ink(talk, t):
    st = ST.Stick(x=200, y=560, scale=1.0)
    st.talk = talk
    s = skia.Surface(400, 600)
    s.getCanvas().clear(0xFFFFFFFF)
    a = st.draw(s.getCanvas(), t)
    hx, hy = a["head"]
    img = s.makeImageSnapshot().toarray()[int(hy) + 10:int(hy) + 50, int(hx) - 30:int(hx) + 30, 0]
    return int((img < 100).sum())


def test_stick_draws_an_open_mouth_while_talking():
    m = lipsync.Mouth(W)
    assert _mouth_ink(m, 0.5) > _mouth_ink(None, 0.5) + 40
