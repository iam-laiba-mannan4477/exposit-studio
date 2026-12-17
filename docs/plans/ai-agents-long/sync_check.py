"""G3 sync check (AGENTS.md section 5). For every cue tied to a spoken word: the word, its measured start, the time the action
LANDS (half visible, found by sampling the cue's own curve) and the difference. FAILS if any is outside -0.10 .. +0.05 s.
Structure cues (card holds, montage staggers, camera, music) are listed as exempt with the reason.
Run in the container from /app: /opt/venv/bin/python docs/plans/ai-agents-long/sync_check.py   -> out/sync-table.md"""
import sys
from pathlib import Path
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import timeline, scenes, kit

tl = timeline.Timeline(timeline.preview_ids())
pv = scenes.Preview(tl)
rows, bad = [], 0
for cu in kit.CUE_OBJS:
    n = 4000
    land = next(cu.t0 + cu.dur * i / n for i in range(n + 1) if cu.fn(i / n) >= 0.5)
    d = land - cu.word_t
    ok = -0.10 <= d <= 0.05
    bad += not ok
    rows.append(f"| {cu.name} | {cu.line} | {cu.word} | {cu.word_t:.3f} | {land:.3f} | {d * 1000:+.0f} | {'ok' if ok else 'FAIL'} |")
ex = [c for c in kit.CUES if c["exempt"]]
out = ["# Sync table (cold open, chapters 1-2 preview)", "",
       f"Rule: an action lands (half visible) from 0.10 s before to 0.05 s after its word starts. Word times are measured (CTC).",
       f"**{len(rows)} word-anchored cues, {bad} outside the rule.**", "",
       "| cue | line | word | word starts (s) | action lands (s) | diff (ms) | result |", "|---|---|---|---|---|---|---|"] + rows + [
       "", f"## Exempt: structure cues ({len(ex)})", "", "| cue | lands (s) | reason |", "|---|---|---|"] + [f"| {c['name']} | {c['land']} | {c['exempt']} |" for c in ex]
(P / "out").mkdir(exist_ok=True)
(P / "out" / "sync-table.md").write_text("\n".join(out), encoding="utf-8")
print(f"{len(rows)} word cues, {bad} outside the rule; {len(ex)} exempt")
sys.exit(1 if bad else 0)
