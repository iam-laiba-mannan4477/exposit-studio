"""Full-video stages for ai-agents-long (G4/G5). Called by run_all.sh, in the container from /app, one stage per call:
  full.py check | render <chapter> <i/n> | join | stills | qc | export | srt | thumbs | meta
Everything runs on 2 CPUs / 8 GB: one heavy job at a time, ffmpeg -threads 2. Env AGENTS_FULL=1 switches render_preview.py,
audio_mix.py and calibrate.py from the 130 s preview to the whole video (scenes.Full, the same interface as scenes.Preview)."""
from __future__ import annotations
import json, math, os, re, subprocess, sys, time
from pathlib import Path

P = Path(__file__).parent
sys.path.insert(0, str(P.parents[2])); sys.path.insert(0, str(P))
import lines as LL
import timeline

FULL = os.environ.get("AGENTS_FULL") == "1"
FPS = 30
OUT = P / "out" / "full"
EXPORT = P / "export"
MP4 = EXPORT / "video-youtube-long.mp4"
THREADS = "2"


def ids():
    return [u for u, *_ in timeline.all_lines()] if FULL else timeline.preview_ids()


def build():
    import scenes
    tl = timeline.Timeline(ids())
    return tl, (scenes.Full(tl) if FULL else scenes.Preview(tl))


def ff(args, **kw):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-threads", THREADS, *args], capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"ffmpeg failed: {r.stderr[-600:]}")


def chunks(tl):
    """[(chapter id, first frame, last frame + 1)]: one chunk per chapter, cut at the chapter's start time."""
    ts = [(c, math.floor(t * FPS)) for c, _t, t in tl.chapters]
    ts[0] = (ts[0][0], 0)
    total = int(tl.end * FPS) + 1
    return [(c, f, (ts[i + 1][1] if i + 1 < len(ts) else total)) for i, (c, f) in enumerate(ts)]


def need_audio():
    miss = [u for u in ids() if u != "outro_02" and not (timeline.A / f"{u}.wav").exists()]
    miss += [u for u in ids() if u != "outro_02" and not (timeline.A / f"{u}.timing.json").exists()]
    return miss


def cmd_check(scenes_too=True):
    """Preflight: fail with a clear message before any hours of rendering."""
    global FULL
    FULL = True
    problems = []
    miss = need_audio()
    if miss:
        problems.append(f"{len(miss)} narration files missing (first: {miss[:3]}); run narrate.py, then measure.py")
    if scenes_too:
        import chapters_full
        todo = chapters_full.missing()
        if todo:
            problems.append("scenes.Full is incomplete: no scene code yet for " + ", ".join(todo))
        else:
            _, pv = build()
            if pv.missing_shots:
                problems.append(f"Blender shots not rendered yet: {pv.missing_shots} (run_all.sh step 3)")
    from exposit.render import blender3d
    if not blender3d.available():
        problems.append("Blender is not available (/opt/blender/blender)")
    if not (P / "end-yt.wav").exists():
        problems.append("end-yt.wav (the approved end line) is missing")
    if problems:
        sys.exit("PREFLIGHT FAILED:\n - " + "\n - ".join(problems))
    tl, _ = build()
    print(f"preflight ok: {len(tl.ids)} lines, {tl.end:.1f} s, {len(chunks(tl))} chapter chunks")


def cmd_render(cid, part):
    import numpy as np, skia
    from kit import W, H
    tl, pv = build()
    i, n = map(int, part.split("/"))
    c0, lo0, hi0 = next(c for c in chunks(tl) if c[0] == cid)
    lo, hi = lo0 + (i - 1) * (hi0 - lo0) // n, lo0 + i * (hi0 - lo0) // n
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{cid}_{i}of{n}.mp4"
    tmp = dst.with_suffix(".part.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "17", "-threads", "1", "-pix_fmt", "yuv420p",
                          str(tmp)], stdin=subprocess.PIPE)
    surf, t0 = skia.Surface(W, H), time.time()
    for f in range(lo, hi):
        c = surf.getCanvas(); c.clear(0xFF0B0B0F); pv.draw(c, f / FPS)
        img = surf.makeImageSnapshot()
        p.stdin.write(np.array(img.convert(alphaType=skia.kUnpremul_AlphaType)).tobytes())
        if (f - lo) % 300 == 0:
            print(f"{cid} {part} frame {f - lo}/{hi - lo} {time.time() - t0:.0f}s", flush=True)
    p.stdin.close()
    if p.wait():
        sys.exit(f"ffmpeg failed on {cid} {part}")
    tmp.rename(dst)                                   # a finished chunk only ever appears under its final name
    print("done", dst, f"{time.time() - t0:.0f}s")


def cmd_join():
    """Chapter chunks (two halves each) + the mixed audio -> out/full/joined.mp4 (video stream copied)."""
    tl, _ = build()
    parts = []
    for cid, lo, hi in chunks(tl):
        for i in (1, 2):
            f = OUT / f"{cid}_{i}of2.mp4"
            if not f.exists():
                sys.exit(f"missing chunk {f.name}")
            parts.append(f)
    (OUT / "parts.txt").write_text("".join(f"file '{f.name}'\n" for f in parts), encoding="utf-8")
    wav = P / "out" / "full_audio.wav"
    if not wav.exists():
        sys.exit("missing out/full_audio.wav (audio_mix.py with AGENTS_FULL=1)")
    ff(["-f", "concat", "-safe", "0", "-i", str(OUT / "parts.txt"), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", str(OUT / "joined.mp4")])
    print("joined", OUT / "joined.mp4")


def cmd_stills():
    from PIL import Image, ImageDraw
    tl, _ = build()
    d = P / "stills" / "full"; d.mkdir(parents=True, exist_ok=True)
    ts = sorted({round(t + 1.0, 1) for _c, _t, t in tl.chapters} | {float(x) for x in range(5, int(tl.end), 20)})
    shots = []
    for t in ts:
        f = d / f"q_{t:07.1f}.png"
        ff(["-ss", str(t), "-i", str(OUT / "joined.mp4"), "-frames:v", "1", "-vf", "scale=480:270", str(f)])
        shots.append((t, f))
    cols = 6
    rows = math.ceil(len(shots) / cols)
    sheet = Image.new("RGB", (cols * 480, rows * 290), "#0B0B0F")
    dr = ImageDraw.Draw(sheet)
    for k, (t, f) in enumerate(shots):
        x, y = (k % cols) * 480, (k // cols) * 290
        sheet.paste(Image.open(f), (x, y)); dr.text((x + 6, y + 273), f"{t:.1f}s", fill="#EDEDF2")
    sheet.save(d / "qa-stills-sheet-full.png")
    print(f"{len(shots)} stills, sheet {d / 'qa-stills-sheet-full.png'}")


def cmd_export():
    EXPORT.mkdir(exist_ok=True)
    tmp = MP4.with_suffix(".part.mp4")
    ff(["-i", str(OUT / "joined.mp4"), "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "copy",
        "-movflags", "+faststart", str(tmp)])
    tmp.rename(MP4)
    print(f"exported {MP4} {MP4.stat().st_size / 1e6:.0f} MB")


def cmd_qc():
    from exposit import qc_final
    tl, _ = build()
    src = MP4 if MP4.exists() else OUT / "joined.mp4"
    thumbs = [str(p) for p in (EXPORT / "thumbnail-a.png", EXPORT / "thumbnail-b.png") if p.exists()]
    ch = qc_final.run(str(src), expect=dict(w=1920, h=1080, fps=30, duration=tl.end), long_form=True, thumbnails=thumbs)
    rep = qc_final.report_md(ch)
    flat = [f.stem for f in sorted((P / "out" / "blender").glob("shot*.json")) if not json.loads(f.read_text())["dir"]]
    rep += "\n\n3D shots: " + (f"used 2D fallback for {', '.join(flat)}." if flat else "all rendered in Blender.") + "\n"
    (P / "out" / "qc-report-full.md").write_text(rep, encoding="utf-8")
    print(rep)
    bad = [c for c in ch if c["level"] == "error" and not c["ok"]]
    if bad:
        sys.exit("QC FAILED: " + "; ".join(c["name"] for c in bad))


def display_timing(tl, u):
    """Caption words: the ON-SCREEN words of a line with the spoken times (so "GPUs" shows as GPUs, not G P Use)."""
    tj = tl.tm[u]; off = tl.start[u] - tl.cut[u]
    words, si = [], 0
    for d in tl._disp(u):
        s, e = tj["words"][d["a"]]["s"] + off, tj["words"][d["b"] - 1]["e"] + off
        words.append({"w": d["w"], "s": s, "e": e, "si": si})
        if re.search(r"[.?!]$", d["w"]):
            si += 1
    return {"words": words}


def cmd_srt():
    from exposit import compose
    tl, _ = build()
    items = [(0.0, display_timing(tl, u)) for u in tl.ids]
    srt, vtt = compose.subtitles(items)
    EXPORT.mkdir(exist_ok=True)
    (EXPORT / "subtitles.srt").write_text(srt, encoding="utf-8")
    (EXPORT / "subtitles.vtt").write_text(vtt, encoding="utf-8")
    print(f"{srt.count(' --> ')} caption cues")


def cmd_thumbs():
    import skia
    import kit
    from kit import rgb, text, paint, LAYER, rrect
    EXPORT.mkdir(exist_ok=True)
    W, H = 1280, 720

    def base():
        s = skia.Surface(W, H); c = s.getCanvas(); c.clear(rgb("#0B0B0F"))
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial((W * 0.75, H * 0.3), 700,
                   [rgb("#26264A"), rgb("#0B0B0F")])))
        return s, c

    def layers(c, x0, y0):                              # the growing diagram as stacked layer bars (one colour per layer)
        for k, key in enumerate(["infra", "obs", "security", "tools", "knowledge", "core"]):
            rrect(c, x0, y0 + k * 74, 430 - k * 30, 56, 14, fill=LAYER[key], a=0.92 if key != "core" else 1.0)

    s, c = base()                                       # A: the promise
    text(c, "HOW COMPANIES", 70, 215, 100, kit.TEXT, "ExtraBold")
    text(c, "BUILD AI AGENTS", 70, 330, 100, kit.TEXT, "ExtraBold")
    text(c, "from zero to production", 74, 410, 46, LAYER["knowledge"], "SemiBold")
    layers(c, 780, 160)
    s.makeImageSnapshot().save(str(EXPORT / "thumbnail-a.png"))
    s, c = base()                                       # B: the hook (the cold open's failure)
    text(c, "REFUNDED TWICE.", 70, 230, 104, LAYER["security"], "ExtraBold")
    text(c, "Leaked a phone number.", 70, 340, 74, kit.TEXT, "ExtraBold")
    text(c, "An engineering problem.", 74, 430, 48, LAYER["warn"], "SemiBold")
    layers(c, 780, 400)
    s.makeImageSnapshot().save(str(EXPORT / "thumbnail-b.png"))
    print("thumbnail-a.png, thumbnail-b.png in", EXPORT)


def stamp(t):
    t = int(round(t)); return f"{t // 60}:{t % 60:02d}"


def cmd_meta():
    tl, _ = build()
    ch = list(tl.chapters)
    ch[0] = (ch[0][0], ch[0][1], 0.0)                   # YouTube needs the first chapter at 0:00
    titles = {"cold": "The failure (cold open)", "outro": "Outro"}
    chap = "\n".join(f"{stamp(t)} {titles.get(c, title)}" for c, title, t in ch)
    src = (P / "sources.md").read_text(encoding="utf-8")
    urls = list(dict.fromkeys(re.findall(r"https?://[^\s)>\]]+", src)))
    t = [("How Companies Build AI Agents: From Zero to Production (Full Guide)"),
         ("AI Agents Explained: The Whole System, One Layer at a Time"),
         ("Your AI Agent Refunded Twice. Here's the Engineering Behind Agents That Don't")]
    desc = (f"How does a company go from \"we want an AI agent\" to a secure, tested, monitored agent running in production? "
            f"One running example (Northwind Outfitters, a fictional store), one architecture diagram that grows chapter by chapter: "
            f"the model, the loop, RAG, tools, memory, guardrails, evals, production infrastructure and safe rollout.\n\n"
            f"CHAPTERS\n{chap}\n\nSOURCES (checked 2026-12-16)\n" + "\n".join(urls) +
            "\n\nNorthwind Outfitters is invented for this video; no real company is shown.\n#AIAgents #LLM #SoftwareEngineering")
    tags = ["ai agents", "how to build ai agents", "ai agent architecture", "llm agents", "rag", "retrieval augmented generation",
            "tool calling", "mcp", "prompt injection", "ai guardrails", "llm evals", "ai in production", "agent loop",
            "system design", "ai engineering", "tech with laiba"]
    pinned = ("Which layer would break first in your own agent: knowledge, tools, memory, guardrails or evals? "
              "Tell me in a reply and I'll cover the most-voted one next. The chapter list is in the description.")
    txt = ("TITLES (pick one)\n" + "\n".join(f"{i}. {x}" for i, x in enumerate(t, 1)) + "\n\nDESCRIPTION\n" + desc +
           "\n\nTAGS\n" + ", ".join(tags) + "\n\nPINNED COMMENT\n" + pinned + "\n")
    EXPORT.mkdir(exist_ok=True)
    (EXPORT / "youtube-long.txt").write_text(txt, encoding="utf-8")
    print(chap)


if __name__ == "__main__":
    a = sys.argv[1:]
    {"check": lambda: cmd_check(), "check-early": lambda: cmd_check(False), "render": lambda: cmd_render(a[1], a[2]), "join": cmd_join, "stills": cmd_stills,
     "qc": cmd_qc, "export": cmd_export, "srt": cmd_srt, "thumbs": cmd_thumbs, "meta": cmd_meta,
     "chunks": lambda: print("\n".join(c for c, *_ in chunks(build()[0])))}[a[0]]()
