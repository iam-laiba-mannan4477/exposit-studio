"""G3 material for the Rattle short: stills of every scene (1080x1920) + a contact sheet, and a 540x960 preview with the
narration, sound effects and the generated score (mood "suspense", -14 LUFS, ducked under the voice).
Usage: gate.py stills [s1:3.9 s3:6.0 ...] | gate.py preview [s1 s2 ... (default: all)] | gate.py sheet s3 <t0> <t1> <n>"""
import json, subprocess, sys, time
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
import numpy as np, skia
from exposit import config, sound
from exposit.render import engine

O = H / "out"; O.mkdir(exist_ok=True)
TH, MOOD = "claude-orange-dark", "suspense"
board = {s["id"]: dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
FF = config.ffmpeg_exe()
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
dur = lambda sid: engine.Scene(board[sid], tm(sid), TH).dur
args = sys.argv[1:]


def sheet(files, name, cols=5, cw=360, ch=640):
    n = len(files); rows = (n + cols - 1) // cols
    surf = skia.Surface(cols * cw, rows * ch); c = surf.getCanvas(); c.clear(0xFF000000)
    for i, f in enumerate(files):
        c.drawImageRect(skia.Image.open(str(f)), skia.Rect.MakeXYWH((i % cols) * cw, (i // cols) * ch, cw, ch), skia.SamplingOptions(skia.FilterMode.kLinear))
    surf.makeImageSnapshot().save(str(O / name))


if args and args[0] == "stills":
    picks = args[1:] or [f"{s}:end" for s in board]
    files = []
    for p in picks:
        sid, at = p.split(":")
        d = dur(sid)
        t = d - 0.6 if at == "end" else float(at)
        f = O / f"still_{sid}_{at}.png"
        t0 = time.time()
        f.write_bytes(engine.render_still(board[sid], tm(sid), t, 1080, 1920, TH, False))
        files.append(f)
        print(sid, f"t={t:.2f}/{d:.2f}", f"{time.time() - t0:.1f}s", flush=True)
    sheet(files, "stills_sheet.png")

if args and args[0] == "sheet":                      # a strip of one scene every 0.5 s (QA: nothing static > 1 s, no overlaps)
    sid, t0, t1, n = args[1], float(args[2]), float(args[3]), int(args[4])
    files = []
    for k in range(n):
        t = t0 + (t1 - t0) * k / max(1, n - 1)
        f = O / f"strip_{sid}_{k:02d}.png"
        f.write_bytes(engine.render_still(board[sid], tm(sid), t, 540, 960, TH, False)); files.append(f)
    sheet(files, f"strip_{sid}.png", cols=min(n, 8), cw=270, ch=480)

if args and args[0] == "preview":
    from exposit.render import music
    ids = args[1:] or list(board)
    parts, narr, events, markers, t0 = [], [], [], [], 0.0
    for sid in ids:
        sp, t_ = board[sid], tm(sid)
        silent = O / f"{sid}_silent.mp4"
        tw = time.time()
        engine.render_clip(sp, t_, str(silent), 540, 960, 30, TH, False)
        sc = engine.Scene(sp, t_, TH)
        narr.append((t0 + sc.pad0 - float(sp.get("audio_lead", 0.0)), str(H / "audio" / f"{sid}.wav")))
        for e in sc.events:
            if e["action"].startswith("score:"):
                markers.append((t0 + e["t"], e["action"][6:]))
            elif e["action"] in sound.SFX:
                events.append((t0 + e["t"], e["action"]))
        parts.append(silent)
        print(sid, f"{sc.dur:.2f}s", f"{time.time() - tw:.1f}s wall", flush=True)
        t0 += round(sc.dur * 30) / 30
    lst = O / "concat.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
    joined = O / "joined_silent.mp4"
    subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    wav = O / "preview_mix.wav"
    info = sound.mix(narr, events, t0, str(wav), True, True, score=music.score(t0, sorted(markers), MOOD))
    out = O / "preview_rattle_540x960.mp4"
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(joined), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-t", f"{t0:.3f}",
                    "-c:v", "libx264", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
    print("mix:", info, "->", out, f"({t0:.2f} s)")
