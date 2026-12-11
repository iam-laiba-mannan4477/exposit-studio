"""Demo 9: the script linter gate on the long-form script (docs/plans/wtd-devops-long/lines.py).
BEFORE: a typical first-draft opening (slow intro, CTA up front, jargon first). AFTER: the real G1 script.
Writes the full report to docs/research/demos/09_lint_report.md and a before/after card clip."""
import subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H)); sys.path.insert(0, str(R / "docs" / "plans" / "wtd-devops-long"))
from exposit import script_lint as SL
import demo_tools as D
import lines as LL

GLOSS = {"kernel": "", "orchestrator": "", "replica": "", "load balancer": "", "API gateway": "", "latency": "",
         "throughput": "", "percentile": ""}
after = []
for ch, title, _sec, ls in LL.CHAPTERS:
    for k, (spk, emo, text, claims, note) in enumerate(ls):
        after.append({"text": LL.spoken(text) if hasattr(LL, "spoken") else text, "note": note,
                      "chapter": ch if k == len(ls) - 1 else None, "kind": "q" if text == LL.Q else None})
before = [{"text": "Hello everyone and welcome back to the channel, today we are going to be talking about some things."},
          {"text": "Before we start, please subscribe and hit like, it really helps the channel."},
          {"text": "Kubernetes orchestrates containers, and the kernel is shared between them."}] + after[6:]

rb, ra = SL.lint(before, GLOSS), SL.lint(after, GLOSS)
(H / "09_lint_report.md").write_text("# Demo 9: script lint\n\n### Before (first-draft opening)\n\n" + SL.report_md(rb)
                                     + "\n### After (the G1 long-form script)\n\n" + SL.report_md(ra), encoding="utf-8")


def card_lines(r):
    out = [f"{'PASS' if r['ok'] else 'FAIL'}: {len(r['errors'])} errors, {len(r['warnings'])} warnings"]
    out += [f"E {e['rule']}: {e['msg'][:52]}" for e in r["errors"][:4]]
    rest = {}
    for w in r["warnings"]:
        rest[w["rule"]] = rest.get(w["rule"], 0) + 1
    out.append("W " + ", ".join(f"{k} x{v}" for k, v in rest.items())[:60])
    return out


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    parts = []
    for i, (tag, r, col) in enumerate((("BEFORE", rb, 0xFF8A8A8A), ("AFTER", ra, 0xFF2FA84F))):
        (d / f"c{i}.png").write_bytes(D.card("9. Script linter gate", card_lines(r), tag, col))
        subprocess.run([D.FF, "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "5", "-i", str(d / f"c{i}.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / f"p{i}.mp4")], check=True)
        parts.append(d / f"p{i}.mp4")
    (d / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    subprocess.run([D.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "l.txt"), "-c", "copy",
                    str(H / "09_lint.mp4")], check=True)
print(SL.report_md(ra))
print(H / "09_lint.mp4")
