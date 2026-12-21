r"""G4 for the Rattle short, run in Laiba's PowerShell window (no studio needed; the studio is never started):
  1080x1920 content clips (resumable: a finished clip in out/final/clips is reused), the two end slides (the APPROVED end.wav /
  end-yt.wav from p7d3d7219a3), narration + effects + score mixed per export at -14 LUFS, CRF 23 encode, the post texts,
  cover.png (TechHub) and thumbnail-youtube.png (Tech with Laiba).
Outputs in out/export/: video-instagram.mp4 cover.png caption-instagram.txt video-youtube-short.mp4 thumbnail-youtube.png youtube.txt
Usage: final.py            everything
       final.py clips      only the content clips
       final.py texts      only the post texts and the two covers (fast)"""
import json, shutil, subprocess, sys, time
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
import skia
from exposit import compose, config, director, sound, align_ctc
from exposit.render import engine, music

TH, MOOD, W, HH, FPS = "claude-orange-dark", "suspense", 1080, 1920, 30
O = H / "out" / "final"; CL = O / "clips"; EX = H / "out" / "export"
for d in (CL, EX):
    d.mkdir(parents=True, exist_ok=True)
SRC = R / "data" / "productions" / "p7d3d7219a3" / "audio"
board = [dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]]
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
RS = dict(w=W, h=HH, fps=FPS, voice="", speed=1.0, theme=TH, captions=False, engine="", caption_style="phrase")
mode = sys.argv[1] if len(sys.argv) > 1 else "all"

# ---------------------------------------------------------------- the post texts (facts as checked in sources.md)
REPO = "https://github.com/anthropics/rattle"
TITLE = "Anthropic Just Created a New Programming Language: Rattle #Shorts"
DESC = ["Anthropic released Rattle, an open-source (Apache 2.0) programming language that is Rust-like and dependently typed.",
        "Every function carries a contract, and the proofs are checked down to the x86 machine code (the proofs end at a formal model of x86 and Linux).",
        "It aims to rebuild your code in under 100 ms (incremental builds), but it is a research preview: not maintained, not security audited, x86-64 Linux only, not for production.",
        f"Repo: {REPO}"]
TAGS = "#Shorts #Anthropic #AI #Programming #Rust"
PINNED = "Would you trust AI-written code if it came with a mathematical proof? Yes or no?"
DISC = ["Statuses as published in the repository on 2026-12-20; check it for updates.",
        "Product names belong to their owners. Not affiliated with or endorsed by them."]
YT = (f"Title: {TITLE}\n\nDescription:\n" + "\n".join(DESC) + f"\n\nSources:\n- Rattle repository (README, rattle/docs/GUIDE.md): {REPO}\n\n"
      "Disclaimers:\n" + "\n".join(f"- {x}" for x in DISC) + f"\n\nHashtags: {TAGS}\n\nPinned comment:\n{PINNED}\n")
IG = ("Anthropic just released its own programming language: Rattle.\n\n" + "\n".join(DESC[:3]) + f"\n\n{PINNED}\n\nSource: {REPO}\n" +
      "\n".join(DISC) + "\n\n#Anthropic #AI #Programming #Rust #Tech\n")


def texts():
    assert len(TITLE) < 70 and len(TAGS.split()) <= 5
    for d in (EX, H / "posts"):
        d.mkdir(exist_ok=True)
        (d / "youtube.txt").write_text(YT, encoding="utf-8"); (d / "caption-instagram.txt").write_text(IG, encoding="utf-8")


def cover():
    """The RATTLE title frame (scene 1, just after the slam settles) + series-free brand badge, everything inside y 240..1680."""
    sp, t_ = board[0], tm("s1")
    t = sp.get("pad_start", 0) + next(w["s"] for w in t_["words"] if engine.norm_word(w["w"]) == "rattle") + 0.75
    img = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(engine.render_still(sp, t_, t, W, HH, TH, False)))
    from exposit.render import assets
    for brand, name in ((director.store.get_settings().get("end_slide_lines", [{}])[-1].get("text", "TechHub"), "cover.png"),
                        (director.store.get_settings().get("youtube_brand") or "Tech with Laiba", "thumbnail-youtube.png")):
        surf = skia.Surface(W, HH); c = surf.getCanvas(); c.drawImage(img, 0, 0)
        f = skia.Font(assets.typeface("Rounded"), 38); bw = f.measureText(brand) + 64
        r = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(540 - bw / 2, 1420, bw, 72), 36, 36)
        p = skia.Paint(AntiAlias=True, Color=0xE6171615); c.drawRRect(r, p)
        p = skia.Paint(AntiAlias=True, Color=0xFFD97757, Style=skia.Paint.kStroke_Style, StrokeWidth=3); c.drawRRect(r, p)
        c.drawSimpleText(brand, 540 - f.measureText(brand) / 2, 1420 + 50, f, skia.Paint(AntiAlias=True, Color=0xFFF4F1EA))
        surf.makeImageSnapshot().save(str(EX / name)); print("wrote", EX / name, flush=True)


texts()
if mode == "texts":
    cover(); sys.exit(0)

# ---------------------------------------------------------------- content clips
scenes, t0 = [], 0.0
for i, sp in enumerate(board):
    sid, t_ = sp["id"], tm(sp["id"])
    sc = engine.Scene(sp, t_, TH)
    key = f"{sid}.mp4"
    clip = CL / key
    prev = {"spec": board[i - 1], "timing": tm(board[i - 1]["id"])} if i else None
    if not clip.exists() or clip.stat().st_size < 1000:
        w0 = time.time()
        engine.render_clip(sp, t_, str(clip.with_suffix(".part.mp4")), W, HH, FPS, TH, False, prev=prev, fade_out=False)
        clip.with_suffix(".part.mp4").replace(clip)
        print(f"{sid} rendered {sc.dur:.2f}s in {time.time() - w0:.0f}s", flush=True)
    else:
        print(f"{sid} reused", flush=True)
    scenes.append(dict(sid=sid, sp=sp, tim=t_, sc=sc, clip=clip, t0=t0))
    t0 += round(sc.dur * FPS) / FPS
content_end = t0
if mode == "clips":
    print("clips done"); sys.exit(0)

# ---------------------------------------------------------------- end slides (approved audio from p7d3d7219a3)
last = board[-1]
variants = {}
for key, endid, out in (("instagram", "end", "video-instagram.mp4"), ("youtube_short", "end-yt", "video-youtube-short.mp4")):
    for ext in (".wav", ".hash"):
        shutil.copyfile(SRC / (endid + ext), H / "audio" / (endid + ext))
    et = json.loads((SRC / f"{endid}.timing.json").read_text(encoding="utf-8"))
    mt = H / "audio" / f"{endid}.timing.json"
    if mt.exists():
        et = json.loads(mt.read_text(encoding="utf-8"))
    else:
        et["wav"] = str(H / "audio" / f"{endid}.wav")
        et = align_ctc.measure(H / "audio" / f"{endid}.wav", et)       # real word times, not the stored estimates
        mt.write_text(json.dumps(et, indent=1), encoding="utf-8")
    es = director.end_slide(RS, last, "", key)
    spec = dict(es["spec"], theme=TH, transition="crossfade", no_fade=True)
    sc = engine.Scene(spec, et, TH)
    clip = CL / f"{endid}.mp4"
    if not clip.exists():
        engine.render_clip(spec, et, str(clip.with_suffix(".part.mp4")), W, HH, FPS, TH, False, prev={"spec": last, "timing": tm("s7")})
        clip.with_suffix(".part.mp4").replace(clip)
    variants[key] = dict(out=out, endid=endid, spec=spec, tim=et, sc=sc, clip=clip)
    print(key, "end slide", f"{sc.dur:.2f}s", flush=True)

# ---------------------------------------------------------------- audio + joins, one per export
markers, events, narr0 = [], [], []
for s in scenes:
    narr0.append((s["t0"] + s["sc"].pad0 - float(s["sp"].get("audio_lead", 0.0)), str(H / "audio" / f"{s['sid']}.wav")))
    for e in s["sc"].events:
        if e["action"].startswith("score:"):
            markers.append((s["t0"] + e["t"], e["action"][6:]))
        elif e["action"] in sound.SFX:
            events.append((s["t0"] + e["t"], e["action"]))
info = {}
for key, v in variants.items():
    total = content_end + round(v["sc"].dur * FPS) / FPS
    lst = O / f"{key}.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in [s["clip"] for s in scenes] + [v["clip"]]))
    joined = O / f"{key}_silent.mp4"
    subprocess.run([config.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    narr = narr0 + [(content_end + v["sc"].pad0, str(H / "audio" / f"{v['endid']}.wav"))]
    ev = events + [(content_end, "transition")]
    wav = O / f"{key}_mix.wav"
    mix = sound.mix(narr, ev, total, str(wav), True, True, score=music.score(total, sorted(markers), MOOD))
    compose.mux(str(joined), str(wav), str(EX / v["out"]), normalize=False)
    mb = (EX / v["out"]).stat().st_size / 1e6
    info[key] = dict(file=v["out"], seconds=round(total, 2), mb=round(mb, 1), lufs=mix.get("lufs"), narr=[(round(a, 3), Path(b).name) for a, b in narr])
    print(key, json.dumps({k: x for k, x in info[key].items() if k != "narr"}), flush=True)
    assert mb < 80, "over 80 MB"
shutil.copyfile(EX / "video-instagram.mp4", EX / "video.mp4")
(EX / "final_info.json").write_text(json.dumps(dict(content_end=content_end, scenes=[(s["sid"], s["t0"]) for s in scenes], exports=info), indent=1), encoding="utf-8")
cover()
print("done: ", EX)
