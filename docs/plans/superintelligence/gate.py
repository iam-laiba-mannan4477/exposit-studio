"""Gate material: stills of every scene (1080x1920) + a contact sheet, and 540x960 preview clips with narration and the
generated sound effects. S3 renders its Blender shot on demand at preview size (one foreground Blender process).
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
TH = "proof-noir"
board = {s["id"]: dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
FF = config.ffmpeg_exe()
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
dur = lambda sid: engine.Scene(board[sid], tm(sid), TH).dur
for _sid, _sp in board.items():                              # Blender shots get the scene's real length, as the studio does
    if _sp.get("treatment") == "blender3d":
        _sp["seconds"] = round(dur(_sid), 2)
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
    surf = skia.Surface(cols * 360, rows * 640); c = surf.getCanvas(); c.clear(0xFF000000)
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
        narr.append((t0 + sc.pad0, str(H / "audio" / f"{sid}.wav")))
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
    info = sound.mix(narr, events, t0, str(wav), True, True, score=music.score(t0, sorted(markers), "suspense-soft"))
    out = O / ("preview_" + "_".join(args[1:]) + ".mp4")
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(joined), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-t", f"{t0:.3f}",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
    print("mix:", info, "->", out)

if args and args[0] == "musictest":
    # 20 s of score alone (suspense-soft): pad + felt piano, the soft swell at 6 s, D major at 11 s, the fade from 15 s, at -23 LUFS (in the video it sits 22-30 dB under the voice)
    from exposit.render import music
    mk = [(6.0, "swell"), (11.0, "major"), (15.0, "fade")]
    x = music.score(20.0, mk, "suspense-soft")
    for _ in range(3):
        x = music.limit(x * 10 ** ((-23 - music.lufs(x)) / 20), -1.5)   # -23 LUFS: a comfortable listening level for the music alone
    f = O / "music_test_20s.wav"
    sf.write(str(f), np.stack([x, x], axis=1), 48000)
    print("music test:", f, "LUFS", round(music.lufs(x), 2), "peak dB", round(20 * np.log10(np.max(np.abs(x))), 2))
