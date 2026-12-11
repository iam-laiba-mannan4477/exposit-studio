"""Demo 12: chapters + OpenTimelineIO. Demos 01-11 joined into one reel (12_reel.mp4) with an MP4 chapter per upgrade
(BEFORE: the joined file has no chapters; AFTER: 12_chapters.mp4 has them), the YouTube description timestamps
(12_timestamps.txt) and an editable timeline (12_reel.otio) for Kdenlive / Resolve."""
import subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import compose, otio_export as OT
import demo_tools as D

NAMES = ["Voice chain", "Best take", "Lip-flap", "Camera and emphasis", "Draw-on and morph", "Code blocks", "Mix and SFX",
         "Word aligner", "Script linter", "Final QC", "Reviewer tools"]
srcs = sorted(p for p in H.glob("[01][0-9]_*.mp4") if not p.name.startswith("12_"))
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    parts, chapters, t = [], [], 0.0
    for i, s in enumerate(srcs):
        info = compose.probe(str(s))
        n = d / f"n{i}.mp4"
        a = ["-i", str(s)] if info["acodec"] else ["-i", str(s), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        m = ["-map", "0:v", "-map", "0:a"] if info["acodec"] else ["-map", "0:v", "-map", "1:a", "-shortest"]
        subprocess.run([D.FF, "-v", "error", "-y", *a, *m, "-vf", "scale=960:540,fps=30,format=yuv420p", "-c:v", "libx264",
                        "-crf", "20", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(n)], check=True)
        dur = compose.probe(str(n))["duration"]
        chapters.append((round(t, 2), f"{i + 1}. {NAMES[i] if i < len(NAMES) else s.stem}"))
        parts.append((n, dur)); t += dur
    (d / "l.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p, _ in parts))
    subprocess.run([D.FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "l.txt"), "-c", "copy",
                    str(H / "12_reel.mp4")], check=True)
    print("errors:", compose.check_chapters(chapters, t))
    compose.add_chapters(str(H / "12_reel.mp4"), chapters, str(H / "12_chapters.mp4"))
    (H / "12_timestamps.txt").write_text(compose.youtube_timestamps(chapters) + "\n", encoding="utf-8")
    OT.write(H / "12_reel.otio", 30, [(str(s), dur) for s, (_, dur) in zip(srcs, parts)], chapters=chapters,
             name="Pro upgrade demo reel")
print("before:", compose.read_chapters(str(H / "12_reel.mp4")))
print("after:", compose.read_chapters(str(H / "12_chapters.mp4")))
print((H / "12_timestamps.txt").read_text())
