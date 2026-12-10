"""Gate material: stills of every scene (1080x1920) + a contact sheet, and 540x960 preview clips with narration and the
generated sound effects (What's the difference? #1). S2/S4 use their 2D versions (this script never starts Blender).
Usage: gate.py stills [s1:4.2 ...] | gate.py preview s1 s2 s3 s4"""
import json, subprocess, sys, time
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
import numpy as np, skia, soundfile as sf
from exposit import config, sound
from exposit.render import engine

O = H / "out"; O.mkdir(exist_ok=True)
TH = "paper-explainer"
MOOD = "lofi-uplifting"
board = {s["id"]: dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
FF = config.ffmpeg_exe()
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
dur = lambda sid: engine.Scene(board[sid], tm(sid), TH).dur
from exposit.render import blender3d
_pid = (H / "pid.txt").read_text().strip() if (H / "pid.txt").exists() else ""
for _sid, _sp in list(board.items()):                        # never starts Blender: a shot the user rendered (render_shot.py)
    if _sp.get("treatment") == "blender3d":                  # is used with its overlays; otherwise the 2D version
        _sec = round(engine.Scene(_sp, tm(_sid), TH).dur, 2)
        _d = R / "data" / "productions" / _pid / "shots" / _sid / "3d" / blender3d.shot_hash(dict(_sp, seconds=_sec), *blender3d.render_size(1080, 1920), 30)
        if _pid and (_d / "done.json").exists():
            board[_sid] = dict(_sp, _shot_dir=str(_d), seconds=_sec)
            print(_sid, "Blender shot:", _d.name, flush=True)
        else:
            board[_sid] = dict(blender3d.fallback_spec(_sp), theme=TH, audio_lead=_sp.get("audio_lead", 0.0))
args = sys.argv[1:]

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
    n = len(files); cols = min(n, 5); rows = (n + cols - 1) // cols
    surf = skia.Surface(cols * 360, rows * 640); c = surf.getCanvas(); c.clear(0xFFF7F1E3)
    for i, f in enumerate(files):
        c.drawImageRect(skia.Image.open(str(f)), skia.Rect.MakeXYWH((i % cols) * 360, (i // cols) * 640, 360, 640), skia.SamplingOptions(skia.FilterMode.kLinear))
    surf.makeImageSnapshot().save(str(O / "stills_sheet.png"))

if args and args[0] == "preview":
    # silent clips, joined; then ONE continuous mix: narration, the scenes' sound effects and the generated score
    # (render/music.py) with its markers, ducked under the voice, -14 LUFS, -1.5 dBFS peak
    from exposit.render import music
    parts, narr, events, markers, t0 = [], [], [], [], 0.0
    for sid in args[1:]:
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
    out = O / ("preview_" + "_".join(args[1:]) + ".mp4")
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(joined), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-t", f"{t0:.3f}",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
    print("mix:", info, "->", out)

