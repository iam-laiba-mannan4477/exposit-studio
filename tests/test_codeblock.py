"""Pro upgrade 6: code blocks with typing, line focus and diff morph (exposit/render/codeblock.py)."""
import skia
from exposit.render import codeblock as CB

V1 = "spec:\n  replicas: 1\n  image: web:1.0\n"
V2 = "spec:\n  replicas: 3\n  image: web:1.1\n  strategy: RollingUpdate\n"


def ink(fn, w=900, h=400):
    s = skia.Surface(w, h); c = s.getCanvas(); c.clear(0xFFFFFFFF); fn(c)
    return int((s.makeImageSnapshot().toarray()[..., :3].min(axis=-1) < 200).sum())


def test_highlighting_colours_keys_and_values_differently():
    code = CB.Code(V1, "yaml", 40, 20)
    col = {t["text"]: t["color"] for t in code.tokens}
    assert col["replicas"] != col["1"]
    assert code.lines == 3 and code.chars == len(V1.rstrip("\n"))


def test_dockerfile_and_bash_lex():
    d = CB.Code("FROM python:3.13-slim\nRUN pip install flask\n", "docker")
    assert {t["text"] for t in d.tokens} >= {"FROM", "RUN"}
    assert CB.Code("kubectl get pods -n web", "bash").tokens


def test_typing_reveals_progressively():
    code = CB.Code(V1, "yaml", 40, 20)
    a = ink(lambda c: CB.draw(c, code, 0.3, t0=0.0, cps=20, panel=False))
    b = ink(lambda c: CB.draw(c, code, 1.0, t0=0.0, cps=20, panel=False))
    full = ink(lambda c: CB.draw(c, code, 9, t0=0.0, cps=20, panel=False))
    assert 0 < a < b <= full + 50
    assert CB.typing_done(code, 0.0, 20) == code.chars / 20


def test_focus_dims_other_lines():
    code = CB.Code(V1, "yaml", 40, 20)
    def line_ink(focus):
        s = skia.Surface(900, 400); c = s.getCanvas(); c.clear(0xFFFFFFFF)
        CB.draw(c, code, focus=focus, panel=False)
        arr = s.makeImageSnapshot().toarray()[..., :3].min(axis=-1)
        y = int(code.y + 3 * code.lh)                                  # line 3 baseline
        return int((arr[y - 25:y + 5] < 200).sum())
    assert line_ink({2}) < line_ink(None) * 0.8


def test_diff_keeps_moves_and_inserts():
    a, b = CB.Code(V1, "yaml", 40, 20), CB.Code(V2, "yaml", 40, 20)
    kept, dele, ins = CB.match(a, b)
    assert {t["text"] for t in dele} >= {"1", "web:1.0"} or {t["text"] for t in dele} >= {"1"}
    assert "strategy" in {t["text"] for t in ins}
    assert "replicas" in {t0["text"] for t0, _ in kept}
    s0 = ink(lambda c: CB.draw_morph(c, a, b, 0.0))
    s1 = ink(lambda c: CB.draw_morph(c, a, b, 1.0))
    assert s1 > s0                                                  # the bigger block at the end
