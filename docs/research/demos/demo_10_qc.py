"""Demo 10: the final QC suite on a real export (data/productions/pbefe34368b, a 74 s vertical Short, made before the
pro upgrade). BEFORE: what compose.checks reported. AFTER: qc_final.run (spec, loudness, CAMBI banding, levels,
thumbnail legibility). Report: docs/research/demos/10_qc_report.md."""
import subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import compose, qc_final as Q
import demo_tools as D

E = R / "data" / "productions" / "pbefe34368b" / "export"
mp4 = E / "video.mp4"
old = compose.checks(str(mp4), {"width": 1080, "height": 1920, "fps": 30, "duration": 73.8})
new = Q.run(mp4, {"w": 1080, "h": 1920, "fps": 30}, thumbnails=[E / "thumbnail-youtube.png", E / "cover.png"])
(H / "10_qc_report.md").write_text("# Demo 10: final QC on pbefe34368b\n\n### Before (compose.checks)\n\n"
                                   + "\n".join(f"- {c['name']}: {'ok' if c['passed'] else 'FAIL'} ({c['detail']})" for c in old)
                                   + "\n\n### After (qc_final)\n\n" + Q.report_md(new), encoding="utf-8")


def short(v):
    return ", ".join(f"{k}={v[k]}" for k in list(v)[:3]) if isinstance(v, dict) else str(v)


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    cards = [("BEFORE", [f"{'ok  ' if c['passed'] else 'FAIL'} {c['name']}: {str(c['detail'])[:44]}" for c in old][:7], 0xFF8A8A8A),
             ("AFTER", [f"{'ok  ' if c['ok'] else 'FAIL'} {c['check'][:22]}: {short(c['value'])[:40]}" for c in new][:7], 0xFF2FA84F)]
    parts = []
    for i, (tag, lines, col) in enumerate(cards):
        (d / f"c{i}.png").write_bytes(D.card("10. Final QC suite", lines, tag, col))
        subprocess.run([D.FF, "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-t", "6", "-i", str(d / f"c{i}.png"),
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(d / f"p{i}.mp4")], check=True)
        parts.append(d / f"p{i}.mp4")
    (d / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    subprocess.run([D.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "l.txt"), "-c", "copy",
                    str(H / "10_qc.mp4")], check=True)
print((H / "10_qc_report.md").read_text())
print(H / "10_qc.mp4")
