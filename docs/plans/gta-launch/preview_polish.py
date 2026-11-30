"""Polish-pass preview: scenes rendered like the studio does (transitions from the previous scene, no fade before a
cut), joined, with the narration and the new sound design mixed by exposit.sound. 3D scenes use the shot folders given.
Usage: preview_polish.py <s5 shot dir> <s3 shot dir> [w h] [scenes...]   (default 540 960 s1 s2 s3 s4 s5)"""
import json, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
from exposit import config, sound
from exposit.render import engine
from exposit.director import SFX_FOR
H = Path(__file__).parent
TH = "midnight-launch"
O = H / "out" / "gate"
O.mkdir(parents=True, exist_ok=True)
s5_dir, s3_dir = sys.argv[1], sys.argv[2]
w, h = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (540, 960)
ids = sys.argv[5:] or ["s1", "s2", "s3", "s4", "s5"]
board = {s["id"]: s for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
order = [s for s in board]


def tm(sid):
    return json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))


def spec(sid):
    sp = dict(board[sid], theme=TH)
    if sp.get("treatment") == "blender3d":
        sp.update(seconds=round(engine.Scene(sp, tm(sid), TH).dur, 2), _shot_dir={"s5": s5_dir, "s3": s3_dir}[sid])
    return sp


clips, narr, events, t0 = [], [], [], 0.0
for sid in ids:
    i = order.index(sid)
    prev = {"spec": spec(order[i - 1]), "timing": tm(order[i - 1])} if i > 0 else None
    nxt = board[order[i + 1]] if i + 1 < len(order) else {}
    fade_out = not (nxt and (engine.needs_prev(nxt) or nxt.get("transition") == "cut"))
    out = O / f"{sid}_{h}.mp4"
    info = engine.render_clip(spec(sid), tm(sid), str(out), w, h, 30, TH, False, prev=prev, fade_out=fade_out)
    sc = engine.Scene(board[sid], tm(sid), TH)
    narr.append((t0 + sc.pad0, str(H / "audio" / f"{sid}.wav")))
    if board[sid].get("transition") != "cut":
        events.append((t0, "transition"))
    events += [(t0 + e["t"], SFX_FOR[e["action"]]) for e in sc.events if e["action"] in SFX_FOR]
    clips.append(out)
    t0 += info["frames"] / 30
    print(sid, info, flush=True)
lst = O / "concat.txt"
lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips))
silent = O / f"preview_{'_'.join(ids)}_{h}_silent.mp4"
subprocess.run([config.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(silent)], check=True)
wav = O / "preview_mix.wav"
print(sound.mix(narr, events, t0, str(wav), music=False, sfx=True))
final = O / f"preview_{'_'.join(ids)}_{h}.mp4"
subprocess.run([config.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(silent), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-shortest", str(final)], check=True)
silent.unlink()
print(final)
