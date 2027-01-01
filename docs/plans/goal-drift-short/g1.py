"""G1: lint + claim coverage + quote check; writes script.md, lint-report.md and review-input.json."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
from exposit import script_lint, review_tools as rt
from lines import LINES

lines = [{"n": i + 1, "id": a, "beat": b, "text": t, "claims": c, **({"kind": k} if k else {})}
         for i, (a, b, t, c, k) in enumerate(LINES)]
lint = script_lint.lint(lines, long_form=False)
# The "promise" rule wants a stock phrase; the finding has no line, so it cannot be waived on a line.
waived = [x for x in lint["errors"] if x["rule"] == "promise"]
lint["errors"] = [x for x in lint["errors"] if x["rule"] != "promise"]
lint["waived"] += [dict(x, reason="owner's exact script (2026-12-31); do not reword") for x in waived]
lint["ok"] = not lint["errors"]
md = script_lint.report_md(lint)
(H / "lint-report.md").write_text(md + "\n", encoding="utf-8")
src = rt.parse_sources(H / "sources.md")
cov = rt.coverage(lines, src)
q = rt.verify_quotes(src)
(H / "review-input.json").write_text(json.dumps({"production": "goal-drift-short", "gate": "G1",
    "script": "docs/plans/goal-drift-short/script.md", "lines": lines}, indent=1, ensure_ascii=False), encoding="utf-8")

# Estimated times: the linter's, scaled 0.88 (the rattle short: linted 60.4 s, spoken 53.3 s), plus two held beats.
HOLD = {"s08": 0.4, "s10": 0.6}
t, rows = 0.0, []
for x in lines:
    d = len(x["text"].split()) / script_lint.WPS * 0.88
    rows.append(f"| {x['id']} | {t:4.1f}-{t + d:4.1f} | {x['beat']} | {x['text']} | {', '.join(x['claims']) or '-'} |")
    t += d + 0.3 * 0.88 + HOLD.get(x["id"], 0)
words = sum(len(x["text"].split()) for x in lines)
(H / "script.md").write_text("\n".join([
    "# goal-drift-short: script (REDO: the owner's exact 13 lines, 2026-12-31; pending review)", "",
    f"{words} words. Estimated narration {t:.1f} s, without the end slide (about 8-9 s more). Times are ESTIMATES until the",
    "narration is measured at G2; cues are then anchored to measured words, not to these numbers.", "",
    "| id | est. s | beat | line | claims |", "|---|---|---|---|---|", *rows,
    "| end | after | End slide | YouTube: approved end-yt.wav (subscribe to Tech with Laiba). Instagram: approved end.wav (follow Tech Hub). Both whole. | - |",
    "", "Pronunciation: Open A I (\"Open ay eye\"); AI = ay eye. Target length 65-75 s without the end slide.", "", md]) + "\n", encoding="utf-8")
print(md); print(rt.coverage_md(cov)); print("words", words, "est", round(t, 1))
for r in q:
    if r["found"] is not True:
        print("QUOTE NOT VERIFIED", r["claim"], r["quote"], r["error"])
print("quotes", sum(r["found"] is True for r in q), "/", len(q))
