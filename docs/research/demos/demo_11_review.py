"""Demo 11: the reviewer tools on the long-form script (docs/plans/wtd-devops-long): source tiers, claim coverage,
and every quote checked against a cached snapshot of its page. Report: docs/research/demos/11_review_report.md.
BEFORE card: what the reviewer had (free-text issues). AFTER card: the measured coverage and quote results."""
import subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
P = R / "docs" / "plans" / "wtd-devops-long"
sys.path.insert(0, str(R)); sys.path.insert(0, str(H)); sys.path.insert(0, str(P))
from exposit import review_tools as RT
import demo_tools as D
import lines as LL

src = RT.parse_sources(P / "sources_base.md", P / "sources.md")
lines = [{"text": t, "claims": c, "kind": "q" if t == LL.Q else None}
         for _, _, _, ls in LL.CHAPTERS for (_s, _e, t, c, _n) in ls]
cov = RT.coverage(lines, src)
q = RT.verify_quotes(src)
found = sum(1 for r in q if r["found"]); missing = [r for r in q if r["found"] is False]; err = [r for r in q if r["found"] is None]
tiers = Counter(min(s["tier"] for s in c["sources"]) for c in src.values() if c["sources"])
md = ["# Demo 11: reviewer tools on wtd-devops-long", "", RT.coverage_md(cov),
      f"Best tier per claim: {dict(sorted(tiers.items()))} (1 official, 2 vendor/engineering blog, 3 news, 4 forum).", "",
      f"## Quotes against snapshots: {found} found, {len(missing)} not found, {len(err)} fetch errors", "",
      "| Claim | Found | Quote | URL |", "|---|---|---|---|"]
md += [f"| {r['claim']} | {'yes' if r['found'] else 'NO' if r['found'] is False else 'error: ' + r['error']} | {r['quote']} | {r['url']} |"
       for r in q if r["found"] is not True]
md += ["", "Uncited factual lines (the reviewer decides whether each needs a claim id):", ""]
md += [f"- line {n}: {lines[n - 1]['text']}" for n in cov["uncited_factual_lines"]]
(H / "11_review_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    cards = [("BEFORE", ["Reviewer output: passed + free-text issues;", "quotes and tiers checked by hand each time"], 0xFF8A8A8A),
             ("AFTER", [f"{len(src)} claims parsed; best tiers {dict(sorted(tiers.items()))}",
                        f"{cov['claims_used']} claim ids used; {len(cov['uncited_factual_lines'])} uncited factual lines",
                        f"quotes vs snapshots: {found} found, {len(missing)} not found, {len(err)} errors",
                        "+ 1-5 rubric with a fix per score in the schema"], 0xFF2FA84F)]
    parts = []
    for i, (tag, ls, col) in enumerate(cards):
        (d / f"c{i}.png").write_bytes(D.card("11. Reviewer upgrade", ls, tag, col))
        subprocess.run([D.FF, "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "6", "-i", str(d / f"c{i}.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / f"p{i}.mp4")], check=True)
        parts.append(d / f"p{i}.mp4")
    (d / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    subprocess.run([D.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "l.txt"), "-c", "copy", str(H / "11_review.mp4")], check=True)
print("\n".join(md[:14]))
print(H / "11_review.mp4")
