"""G1: lint (script_lint), claim coverage and quotes against page snapshots (review_tools), script.md and the package
for the independent reviewer. Run in the container from /app: /opt/venv/bin/python docs/plans/ai-agents-long/g1.py"""
import json, re, sys
from pathlib import Path
P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
from exposit import script_lint as SL, review_tools as RT
import lines as LL

GLOSS = {"context window": "", "embedding": "", "vector database": "", "prompt injection": "", "model gateway": "",
         "eval": "", "PII": "", "canary": "", "shadow mode": "", "p99": "", "schema": "", "chunks": ""}
E = [(cid, title, k, len(ls), ln) for cid, title, _t, ls in LL.CHAPTERS for k, ln in enumerate(ls)]
L = [dict({"text": LL.spoken(ln[1]), "note": ln[3], "chapter": c if k == m - 1 else None},
          **(ln[4] if len(ln) > 4 else {})) for c, _ti, k, m, ln in E]
lint = SL.lint(L, GLOSS)
lint_md = SL.report_md(lint)
(P / "lint-report.md").write_text("# ai-agents-long: script lint (G1)\n\n" + lint_md, encoding="utf-8")
src = RT.parse_sources(P / "sources.md")
rl = [{"text": l["text"], "claims": e[4][2], "kind": {"hook": "story", "promise": "story"}.get(l.get("kind"), l.get("kind"))} for l, e in zip(L, E)]
cov = RT.coverage(rl, src)
quotes = RT.verify_quotes(src)
nf = [q for q in quotes if q["found"] is False]
er = [q for q in quotes if q["found"] is None]
found = sum(1 for q in quotes if q["found"])
rmd = ["# ai-agents-long: reviewer tools (G1)", "", RT.coverage_md(cov),
       f"## Quotes against snapshots: {found} found, {len(nf)} not found, {len(er)} fetch errors", ""]
rmd += [f"- {q['claim']}: {'NOT FOUND' if q['found'] is False else 'error ' + str(q.get('error'))}: {q['quote']} ({q['url']})" for q in nf + er]
rmd += ["", "Uncited factual lines: " + (str(cov["uncited_factual_lines"]) if cov["uncited_factual_lines"] else "none"),
        "", "Lines marked story / opinion / transition / cta (the reviewer checks each mark):", ""]
rmd += [f"- line {i} [{l['kind']}]: {l['text']}" for i, l in enumerate(rl, 1) if l["kind"] in RT.NOT_FACT]
(P / "review-tools.md").write_text("\n".join(rmd) + "\n", encoding="utf-8")
(P / "review-input.json").write_text(json.dumps({
    "production": "ai-agents-long", "gate": "G1", "script": "docs/plans/ai-agents-long/script.md",
    "lines": [dict(l, n=i + 1, chapter=E[i][0]) for i, l in enumerate(rl)],
    "lint": lint, "waivers_to_check": lint["waived"], "coverage": cov,
    "quotes": {"found": found, "not_found": nf, "errors": er},
    "asks": ["check every waiver and every story/opinion mark", "fail claims backed only by tier 3-4, quotes not found, unknown claim ids",
             "decide every uncited factual line", "fill rubric 1-5 (hook, clarity, pacing, interrupts, payoff, cta) with one concrete fix each, plus quotes_checked / quotes_not_found"]}, indent=1), encoding="utf-8")
words = sum(len(l["text"].split()) for l in L)
pauses = sum(ln[1].count("|") for *_x, ln in E) * 0.3
secs = lint["stats"]["seconds"] + pauses + 3 + 4 * 10      # quiz pause, ten chapter cards / B-roll gaps of ~4 s
out = ["# How companies build AI agents, from scratch to production: script (G1, pending review)", "",
       f"Length: {words} spoken words; estimated ~{secs / 60:.1f} min including chapter gaps (target 9-10 min). Times are estimates until narration.",
       "One narrator. `|` = pause (not spoken). Claims: `sources.md`. Code: `code_blocks.md`.", ""]
n = 0
for cid, title, target, ls in LL.CHAPTERS:
    w = sum(len(LL.spoken(x[1]).split()) for x in ls)
    out += [f"## {title} ({w} words, target ~{target} s)", "", "| # | emotion | line | claims | on screen |", "|---|---|---|---|---|"]
    for ln in ls:
        n += 1
        out.append(f"| {n} | {ln[0]} | {ln[1].replace('|', '‖')} | {', '.join(ln[2]) or '-'} | {ln[3] or '-'} |")
    out.append("")
out += ["# Script lint", "", lint_md]
(P / "script.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print(lint_md); print("\n".join(rmd[:20])); print(f"words {words}, est {secs/60:.2f} min; quotes {found}/{len(quotes)}")
