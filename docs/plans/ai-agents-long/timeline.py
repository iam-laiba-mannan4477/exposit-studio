"""The ONE timeline table (G3). Every cue time, chapter time, the audio mix and the preview cut come from here.
Line WAVs have ~0.4 s of lead silence (Chatterbox): each line is cut to start 0.10 s before its first measured word, so
absolute word time = line start + (measured time - cut). Gaps follow voice.breath_gap (by the last punctuation) and a
longer one at chapter boundaries (chapter card + sting). Word times are measured (CTC, measure.py).

  TL = Timeline(ids)                       ids: line ids in order (a preview or the whole video)
  TL.start[id], TL.dur[id], TL.end         absolute start of the (cut) line, its used length, total length
  TL.word(id, "tools", occ=1) -> (start, end)   by ON-SCREEN word (resolved through the line's `disp` map)
  TL.chapters                               [(chapter id, title, t)]  for chapter markers / OTIO
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import lines as LL

A = P / "audio" / "lines"
LEAD = 0.10                     # seconds of silence kept before the first word
FIRST = 0.60                    # the first line starts here (the hook is already on screen in frame 1)
PAUSE_AFTER = {"ch10_04": 1.9}   # "Pause and think.": the quiz timer needs about 3 s in all
CH_GAP = 1.0                    # gap before a chapter: a whoosh and a quick fly-through of the diagram (owner, G3 feedback)
END_TAIL = 1.2


def norm(w: str) -> str:
    return re.sub(r"[^a-z0-9']", "", w.lower().replace("’", "'"))


def breath_gap(text: str) -> float:
    from exposit import voice
    return voice.breath_gap(text.replace("|", "").strip())


def all_lines():
    """[(uid, chapter id, chapter title, emotion, text)] for the whole script."""
    out = []
    for cid, title, _t, ls in LL.CHAPTERS:
        for k, ln in enumerate(ls, 1):
            out.append((f"{cid}_{k:02d}", cid, title, ln[0], ln[1]))
    return out


class Timeline:
    def __init__(self, ids: list[str]):
        meta = {u: (c, t, e, x) for u, c, t, e, x in all_lines()}
        self.ids, self.meta = ids, meta
        self.tm, self.cut, self.start, self.dur, self.chapters = {}, {}, {}, {}, []
        t, prev_c = FIRST, None
        for i, u in enumerate(ids):
            c, title, emo, text = meta[u]
            if u == "outro_02" or text == LL.END_LINE:
                tj = json.loads((P / "end-yt.timing.json").read_text(encoding="utf-8"))
                tj = dict(tj, disp=None)
            else:
                tj = json.loads((A / f"{u}.timing.json").read_text(encoding="utf-8"))
            self.tm[u] = tj
            first = tj["words"][0]["s"]
            self.cut[u] = max(0.0, first - LEAD)
            self.dur[u] = tj["duration"] - self.cut[u]
            if i:
                pu = ids[i - 1]
                gap = max(breath_gap(meta[pu][3]), PAUSE_AFTER.get(pu, 0.0))
                if c != prev_c:
                    gap = max(gap, CH_GAP)
                t = self.start[pu] + self.dur[pu] + gap
            if c != prev_c:
                self.chapters.append((c, title, t))
            self.start[u], prev_c = t, c
        last = ids[-1]
        self.end = self.start[last] + self.dur[last] + END_TAIL

    def _disp(self, u):
        tj = self.tm[u]
        if tj.get("disp"):
            return tj["disp"]
        return [{"w": w["w"], "a": i, "b": i + 1} for i, w in enumerate(tj["words"])]

    def word(self, u: str, word: str, occ: int = 1) -> tuple[float, float]:
        """Absolute (start, end) of the on-screen word (the first spoken word of its expansion .. the last)."""
        tj, off = self.tm[u], self.start[u] - self.cut[u]
        n = 0
        for d in self._disp(u):
            if norm(d["w"]) == norm(word):
                n += 1
                if n == occ:
                    ws = tj["words"]
                    return off + ws[d["a"]]["s"], off + ws[d["b"] - 1]["e"]
        raise KeyError(f"{u}: word {word!r} occurrence {occ} not found in {[d['w'] for d in self._disp(u)]}")

    def line_end(self, u):
        return self.start[u] + self.dur[u]

    def spans(self):
        return [(u, self.start[u], self.start[u] + self.dur[u]) for u in self.ids]


def preview_ids():
    ids = []
    for u, c, *_ in all_lines():
        if c in ("cold", "ch1", "ch2"):
            ids.append(u)
    return ids


if __name__ == "__main__":
    tl = Timeline(preview_ids())
    for c, title, t in tl.chapters:
        print(f"{t:7.2f}  {c}  {title}")
    print("end", round(tl.end, 2))
