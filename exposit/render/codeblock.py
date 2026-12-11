"""Code blocks for DevOps scenes (pro upgrade 6, 2026-12-11): YAML, Dockerfile, bash, JSON, Python, HCL ...

Technique from Motion Canvas's Code component (MIT; packages/2d/src/lib/code/diff.ts): diff the two versions'
tokens; kept tokens slide from their old place to their new one, deleted tokens fade out, inserted tokens fade in.
We use difflib.SequenceMatcher on (text) tokens (Motion Canvas uses a patience diff; the result for code edits is
the same in practice). Highlighting by Pygments (BSD-2, already installed), in the editor palette of render/ide.py.

  Code(src, lang, x, y, size)               a laid-out block: tokens with (line, col, x, y, color)
  draw(c, code, t0=None, cps=None, focus=None, focus_k=1, a=1)
        typing: with t0/cps, characters appear at cps chars/s from t0 (with a caret), in reading order
        focus:  a set of 1-based line numbers; the others dim to 30% (focus_k 0..1 eases it in)
  draw_morph(c, old, new, k)                diff morph between two Code blocks at progress k (0..1)
  typing_done(code, t0, cps) -> seconds     when typing finishes (for cue timing)
"""
from __future__ import annotations
import difflib
import skia
from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Token
from . import assets

PAL = {"bg": 0xFF1F1F1F, "gutter": 0xFF8B8B8B, "text": 0xFFCCCCCC, "key": 0xFF4FC1FF, "string": 0xFFCE9178,
       "comment": 0xFF6A9955, "number": 0xFFB5CEA8, "keyword": 0xFFC586C0, "builtin": 0xFFDCDCAA,
       "punct": 0xFFCCCCCC, "focus": 0xFF2A2D2E, "caret": 0xFFAEAFAD}


def _color(tt) -> int:
    if tt in Token.Comment:
        return PAL["comment"]
    if tt in Token.Literal.String:
        return PAL["string"]
    if tt in Token.Literal.Number:
        return PAL["number"]
    if tt in Token.Keyword:
        return PAL["keyword"]
    if tt in Token.Name.Tag or tt in Token.Name.Attribute or tt in Token.Name.Label:
        return PAL["key"]
    if tt in Token.Name.Builtin or tt in Token.Name.Function:
        return PAL["builtin"]
    return PAL["text"]


class Code:
    def __init__(self, src: str, lang: str = "yaml", x: float = 0, y: float = 0, size: float = 34,
                 line_h: float = 1.45, gutter: bool = True):
        self.src, self.lang, self.x, self.y, self.size = src.rstrip("\n"), lang, x, y, size
        self.font = skia.Font(assets.typeface("Mono"), size)
        self.cw = self.font.measureText("M")
        self.lh = size * line_h
        self.gx = self.x + (self.cw * 3.5 if gutter else 0)
        self.gutter = gutter
        self.tokens = []                                   # dicts: text, line, col, x, y, color, i (char index)
        line, col, idx = 1, 0, 0
        for tt, val in lex(self.src, get_lexer_by_name(lang)):
            parts = val.split("\n")
            for k, part in enumerate(parts):
                if k:
                    line, col = line + 1, 0
                    idx += 1
                if part:
                    for piece in _split_ws(part):
                        if not piece.isspace():
                            self.tokens.append(dict(text=piece, line=line, col=col, x=self.gx + col * self.cw,
                                                    y=self.y + line * self.lh, color=_color(tt), i=idx))
                        col += len(piece); idx += len(piece)
        self.lines = self.src.count("\n") + 1                 # Pygments appends a newline; count the source itself
        self.chars = len(self.src)

    def rect(self) -> skia.Rect:
        w = max((t["x"] + len(t["text"]) * self.cw for t in self.tokens), default=self.gx) - self.x
        return skia.Rect.MakeXYWH(self.x - 24, self.y - 10, w + 48, self.lines * self.lh + self.lh * 0.6)


def _split_ws(s: str):
    out, cur = [], ""
    for ch in s:
        if cur and (ch.isspace() != cur[-1].isspace()):
            out.append(cur); cur = ""
        cur += ch
    if cur:
        out.append(cur)
    return out


def _paint(color, a):
    return skia.Paint(AntiAlias=True, Color=(int(255 * max(0, min(1, a))) << 24) | (color & 0xFFFFFF))


def typing_done(code: Code, t0: float, cps: float) -> float:
    return t0 + code.chars / cps


def draw(c, code: Code, t: float = 0.0, t0: float | None = None, cps: float | None = None, focus=None,
         focus_k: float = 1.0, a: float = 1.0, panel: bool = True):
    if panel:
        c.drawRoundRect(code.rect(), 16, 16, _paint(PAL["bg"], a))
    shown = None if (t0 is None or cps is None) else (t - t0) * cps
    dim = 1 - 0.7 * max(0.0, min(1.0, focus_k)) if focus else 1.0
    if focus:
        for ln in focus:
            r = skia.Rect.MakeXYWH(code.x - 24, code.y + (ln - 0.78) * code.lh, code.rect().width(), code.lh)
            c.drawRect(r, _paint(PAL["focus"], a * max(0.0, min(1.0, focus_k))))
    if code.gutter:
        last = code.lines if shown is None else max([t_["line"] for t_ in code.tokens if t_["i"] < shown] or [1])
        for ln in range(1, last + 1):
            k = a * (1.0 if not focus or ln in focus else dim)
            s = str(ln)
            c.drawString(s, code.x + code.cw * 2.2 - code.font.measureText(s), code.y + ln * code.lh, code.font,
                         _paint(PAL["gutter"], 0.7 * k))
    caret = None
    for tk in code.tokens:
        k = a * (1.0 if not focus or tk["line"] in focus else dim)
        txt = tk["text"]
        if shown is not None:
            n = int(shown - tk["i"])
            if n <= 0:
                continue
            if n < len(txt):
                txt = txt[:n]
                caret = (tk["x"] + n * code.cw, tk["y"])
            else:
                caret = (tk["x"] + len(txt) * code.cw, tk["y"])
        c.drawString(txt, tk["x"], tk["y"], code.font, _paint(tk["color"], k))
    if shown is not None and caret and shown < code.chars + 30 and int(t * 2.5) % 2 == 0:
        c.drawRect(skia.Rect.MakeXYWH(caret[0] + 2, caret[1] - code.size * 0.85, 3, code.size * 1.05), _paint(PAL["caret"], a))


def _ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def match(old: Code, new: Code):
    """(kept [(old_tok, new_tok)], deleted [old_tok], inserted [new_tok]) by a token-level diff."""
    a, b = [t["text"] for t in old.tokens], [t["text"] for t in new.tokens]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    kept, dele, ins = [], [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            kept += list(zip(old.tokens[i1:i2], new.tokens[j1:j2]))
        else:
            dele += old.tokens[i1:i2]
            ins += new.tokens[j1:j2]
    return kept, dele, ins


def draw_morph(c, old: Code, new: Code, k: float, a: float = 1.0, m=None):
    """Deleted tokens fade out in the first third, kept tokens move in the middle, inserted fade in the last third.
    The panel resizes with the move. Pass m=match(old, new) to avoid re-diffing every frame."""
    kept, dele, ins = m or match(old, new)
    ra, rb = old.rect(), new.rect()
    km = _ease((k - 0.25) / 0.5)
    r = skia.Rect.MakeLTRB(*(p + (q - p) * km for p, q in zip((ra.left(), ra.top(), ra.right(), ra.bottom()),
                                                                (rb.left(), rb.top(), rb.right(), rb.bottom()))))
    c.drawRoundRect(r, 16, 16, _paint(PAL["bg"], a))
    lines = round(old.lines + (new.lines - old.lines) * km)
    for ln in range(1, max(1, lines) + 1):
        s = str(ln)
        c.drawString(s, new.x + new.cw * 2.2 - new.font.measureText(s), new.y + ln * new.lh, new.font, _paint(PAL["gutter"], 0.7 * a))
    fo = 1 - _ease(k / 0.3)
    for t in dele:
        if fo > 0:
            c.drawString(t["text"], t["x"], t["y"], old.font, _paint(t["color"], a * fo))
    for t0, t1 in kept:
        c.drawString(t1["text"], t0["x"] + (t1["x"] - t0["x"]) * km, t0["y"] + (t1["y"] - t0["y"]) * km, new.font,
                     _paint(t1["color"], a))
    fi = _ease((k - 0.7) / 0.3)
    for t in ins:
        if fi > 0:
            c.drawString(t["text"], t["x"], t["y"], new.font, _paint(t["color"], a * fi))
