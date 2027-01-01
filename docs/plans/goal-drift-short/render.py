"""Full render of goal-drift-short. In the container from /app (run_all.sh runs all of it):
  render.py sync | audio | ends | video i/n | join | sheet [step] | covers | qc
DRY=1 runs every code path on a few frames into out/dry. Outputs (export/): video-youtube-short.mp4,
video-instagram.mp4 (same content, the approved end slide of each platform), covers, post texts."""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
import skia
import soundfile as sf

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
import scene as S
from exposit import compose, config, director, otio_export, qc_final, sound
from exposit.render import engine, music

DRY = os.environ.get("DRY") == "1"
FULL = os.environ.get("FULL") == "1"             # with DRY: tiny 3D plates, but every frame (a full-length test)
O = H / "out" / "dry" if DRY else H / "out"
EX = O / "export" if DRY else H / "export"
A = Path(os.environ.get("GD_AUDIO", H / "audio"))        # GD_AUDIO: a layout test on stand-in timings
S.PL = O / "plates"
for d in (O, EX):
    d.mkdir(parents=True, exist_ok=True)
NAMES = {"youtube": "video-youtube-short.mp4", "instagram": "video-instagram.mp4"}
def _grain(i):
    """2 px film grain (sigma 2 levels) plus the rounding dither, for the 16-bit -> 8-bit step. Measured: CAMBI 13.7 -> 0.3."""
    r = np.random.default_rng(i)
    g = r.standard_normal((S.H // 2, S.W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1) * 2.0
    return g + r.random((S.H, S.W, 1), dtype=np.float32)


GRAIN = [_grain(i) for i in range(7)]
GRAIN_X264 = ["-tune", "grain", "-x264-params", "aq-mode=3:aq-strength=1.3:deblock=-3,-3"]
ENDS = {"youtube": ("youtube_short", "end-yt"), "instagram": ("instagram", "end")}


def ff(*args):
    subprocess.run([config.ffmpeg_exe(), "-y", "-loglevel", "error", *args], check=True)


def frame(pv, surf, t):
    c = surf.getCanvas()
    c.save()
    c.scale(surf.width() / S.W, surf.height() / S.H)
    c.clear(0xFF000000)
    pv.draw(c, t)
    c.restore()
    return np.array(surf.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType))


def fresh():
    """Refuse narration made for another script or with a failed check."""
    import narrate
    nj = json.loads((A / "narration.json").read_text(encoding="utf-8"))
    if "GD_AUDIO" not in os.environ:
        assert nj.get("sig") == narrate.signature(), "narration.json is not for the current script: run narrate.py"
        left = nj.get("failed", [])
        assert not left, f"narration checks failed for {left}: listen, then narrate.py --accept {','.join(left)} (or --redo)"


def sync():
    fresh()
    S.Preview()
    rows = ["| cue | line | word | word s | lands s | diff |", "|---|---|---|---|---|---|"]
    bad = []
    for q in S.CUES:
        d = q["land"] - q["word_t"]
        rows.append(f"| {q['name']} | {q['line']} | {q['word']} | {q['word_t']:.2f} | {q['land']:.2f} | {d:+.3f} |")
        if not -0.10 <= d <= 0.05:
            bad.append(q["name"])
    (O / "sync.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"sync: {len(S.CUES)} cues, outside the window: {bad or 'none'} (out/sync.md)")
    assert not bad


def sheet(step=0.5):
    pv = S.Preview()
    surf = skia.Surface(S.W, S.H)
    S.BOXES.clear()
    times = list(np.arange(0.0, pv.dur, step))
    cols, rows, tw, th = 6, 3, 270, 480
    n = 0
    for page in range(0, len(times), cols * rows):
        s2 = skia.Surface(cols * tw, rows * th)
        c = s2.getCanvas()
        for i, t in enumerate(times[page:page + cols * rows]):
            frame(pv, surf, float(t))
            x, y = (i % cols) * tw, (i // cols) * th
            c.drawImageRect(surf.makeImageSnapshot(), skia.Rect.MakeXYWH(x, y, tw, th), skia.SamplingOptions(skia.FilterMode.kLinear))
            c.drawRect(skia.Rect.MakeXYWH(x, y, tw, th), S.paint("#FFFFFF", 0.5, stroke=2))
            c.drawString(f"{t:.1f}s", x + 8, y + 26, S.font(24), S.paint("#FFFF00"))
        n += 1
        s2.makeImageSnapshot().save(str(O / f"sheet{n:02d}.png"))
    for f in range(round(pv.dur * S.FPS)):              # safe area on EVERY frame (a pop can peak between stills)
        c = surf.getCanvas()
        c.save(); c.clipRect(skia.Rect.MakeWH(2, 2)); pv.draw(c, f / S.FPS); c.restore()     # clipped: boxes only, fast
    seen = {}
    for t, s, *r in S.BOXES:
        seen.setdefault(s, (t, r))
    (O / "safe-area.md").write_text("".join(f"- {s!r} at {t}s: {r}\n" for s, (t, r) in seen.items()) or "No text outside the safe area.\n")
    print(f"sheet: {len(times)} stills on {n} sheets; text outside the safe area: {len(seen)} (out/safe-area.md)")
    for s, (t, r) in seen.items():
        print("  OUTSIDE", t, repr(s), r)


def video(part):
    i, n = map(int, part.split("/"))
    pv = S.Preview()
    total = round(pv.dur * S.FPS)
    lo, hi = (i - 1) * total // n, i * total // n
    surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(S.W, S.H, skia.kRGBA_F16_ColorType, skia.kPremul_AlphaType))
    out = np.full((S.H, S.W, 4), 255, np.uint8)
    dst = O / f"content{i}.mp4"
    p = subprocess.Popen([config.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{S.W}x{S.H}",
                          "-r", str(S.FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p",
                          str(dst)], stdin=subprocess.PIPE)
    t0 = time.time()
    for f in (range(lo, lo + 8) if DRY and not FULL else range(lo, hi)):
        c = surf.getCanvas()
        c.save(); c.clear(0xFF000000); pv.draw(c, f / S.FPS); c.restore()
        px = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_F16_ColorType)
        out[..., :3] = np.clip(px[..., 2::-1].astype(np.float32) * 255.0 + GRAIN[f % 7], 0, 255)      # BGR
        p.stdin.write(out.tobytes())
        if (f - lo) % 90 == 0:
            el = time.time() - t0
            print(f"part {i}: frame {f - lo}/{hi - lo}, {el:.0f}s elapsed, {el / max(1, f - lo + 1) * (hi - f):.0f}s left", flush=True)
    p.stdin.close()
    assert p.wait() == 0, "ffmpeg failed"
    print(f"part {i} done in {time.time() - t0:.0f}s", flush=True)


# ---------------------------------------------------------------- effects the studio does not have
def _sfx():
    SR = sound.SR
    t = lambda d: np.arange(int(d * SR)) / SR
    tone = lambda f, d: np.sin(2 * np.pi * np.cumsum(f * np.ones(int(d * SR)) if np.isscalar(f) else f) / SR)
    rng = np.random.default_rng(3)

    def ping():
        x = t(0.35); return tone(1320, 0.35) * np.exp(-x * 14)

    def bell():
        x = t(1.4); return sum(tone(f, 1.4) * np.exp(-x * d) * g for f, d, g in ((880, 2.5, .6), (1760, 4, .3), (2637, 6, .15)))

    def scratch():
        x = t(0.45); return rng.standard_normal(len(x)) * tone(9 + 0 * x, 0.45) * np.exp(-x * 5) * 0.8

    def tape_stop():
        x = t(0.6); return tone(420 * np.exp(-x * 4) + 40, 0.6) * (1 - x / 0.6)

    def power_down():
        x = t(1.0); return tone(300 * np.exp(-x * 3) + 30, 1.0) * np.exp(-x * 2)

    def zap():
        x = t(0.3); return np.sign(tone(180 + 900 * x, 0.3)) * np.exp(-x * 12) * 0.5

    def alarm():
        x = t(1.2); return tone(np.where((x * 5).astype(int) % 2 == 0, 760.0, 570.0), 1.2) * (1 - x / 1.2) * 0.7

    def game():
        return np.concatenate([tone(f, 0.09) * np.exp(-t(0.09) * 8) for f in (523, 659, 784, 1046)])

    def heartbeat():
        x = t(0.18); b = tone(55, 0.18) * np.exp(-x * 20); return np.concatenate([b, np.zeros(int(0.12 * SR)), b * 0.7])

    def sub_drop():
        x = t(1.1); return tone(30 + 70 * np.exp(-x * 4), 1.1) * np.exp(-x * 2.5)

    for f in (ping, bell, scratch, tape_stop, power_down, zap, alarm, game, heartbeat, sub_drop):
        sound.SFX[f.__name__] = (lambda g: (lambda: g().astype(np.float32)))(f)


def end_info(key):
    variant, endid = ENDS[key]
    for name in (f"{endid}.wav", f"{endid}.timing.json"):
        src = A / name if name.endswith(".wav") else H.parent / "rattle" / "audio" / name    # measured word times
        assert src.exists(), f"missing {src}"
    et = json.loads((H.parent / "rattle" / "audio" / f"{endid}.timing.json").read_text(encoding="utf-8"))
    rs = dict(w=S.W, h=S.H, fps=S.FPS, voice="", speed=1.0, theme="claude-orange-dark", captions=False, engine="", caption_style="phrase")
    spec = dict(director.end_slide(rs, None, "", variant)["spec"], theme=rs["theme"], transition="crossfade", no_fade=True,
                safe_area=dict(zip(("x0", "top", "x1", "bottom"), S.SAFE)))         # Reels too, not only Shorts
    return endid, spec, et, engine.Scene(spec, et, rs["theme"])


def ends():
    for key in ENDS:
        endid, spec, et, sc = end_info(key)
        engine.render_clip(spec, et, str(O / f"{endid}.mp4"), S.W, S.H, S.FPS, spec["theme"], False, prev=None, fade_out=False)
        print(f"end slide {key}: {sc.dur:.2f}s", flush=True)


def audio():
    _sfx()
    pv = S.Preview()
    nj = json.loads((A / "narration.json").read_text(encoding="utf-8"))
    assert abs(sf.info(str(A / "narration.wav")).duration - nj["total"]) < 0.3, "narration.wav does not match narration.json"
    content = round(pv.dur * S.FPS) / S.FPS
    missing = sorted({n for _, n in pv.events if n not in sound.SFX})
    assert not missing, f"unknown effects: {missing}"
    for key in ENDS:
        endid, _, _, sc = end_info(key)
        total = content + round(sc.dur * S.FPS) / S.FPS
        marks = [(0.0, "thin")] + [(pv.at[n] - 0.15, m) for n, m in (("agents", "build"), ("model", "swell"), ("why", "thin"),
                                                    ("drift", "build"), ("pay", "resolve"))]
        score = np.array(music.score(total, marks, "suspense"), dtype=np.float32)
        score[int(pv.at["why"] * sound.SR):int(pv.at["setup"] * sound.SR)] *= 0.04     # the music stops at the freeze
        score[int(pv.off * sound.SR):int(pv.hush * sound.SR)] = 0.0                   # and is silent after the power-off
        m = sound.mix([(0.0, str(A / "narration.wav")), (content + sc.pad0, str(A / f"{endid}.wav"))],
                      pv.events + [(content, "transition")], total, str(O / f"mix-{key}.wav"), True, True, score=score)
        x, sr = sf.read(str(O / f"mix-{key}.wav"), dtype="float32")
        gap = x[int((pv.hush - 0.45) * sr):int((pv.hush - 0.15) * sr)]   # ends before the next line's onset
        db = 20 * np.log10(float(np.sqrt(np.mean(gap ** 2))) + 1e-9)
        (O / f"silence-{key}.txt").write_text(f"{db:.1f}")
        print(f"mix {key}: {total:.2f}s {json.dumps(m)}; 0.3 s before s11: {db:.1f} dB", flush=True)


def join():
    for key in ENDS:
        endid = ENDS[key][1]
        dst = EX / NAMES[key]
        tmp = dst.with_suffix(".part.mp4")
        ff("-i", str(O / "content1.mp4"), "-i", str(O / "content2.mp4"), "-i", str(O / f"{endid}.mp4"), "-i", str(O / f"mix-{key}.wav"),
           "-filter_complex", "[2:v]noise=c0s=8:c0f=t+u[e];[0:v][1:v][e]concat=n=3:v=1:a=0[v]", "-map", "[v]", "-map", "3:a", *compose.EXPORT_VIDEO, *GRAIN_X264,
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(tmp))
        tmp.replace(dst)
        print(f"{dst.name}: {dst.stat().st_size / 1e6:.1f} MB", flush=True)
    shutil.copyfile(EX / NAMES["instagram"], EX / "video.mp4")
    pv = S.Preview()
    content = round(pv.dur * S.FPS) / S.FPS
    for key, (_, endid) in ENDS.items():                                    # an editable timeline next to each export
        d = round(end_info(key)[3].dur * S.FPS) / S.FPS
        otio_export.write(EX / (Path(NAMES[key]).stem + ".otio"), S.FPS,
                          [(str(O / "content1.mp4"), content / 2), (str(O / "content2.mp4"), content / 2), (str(O / f"{endid}.mp4"), d)],
                          {"Mix": [(str(O / f"mix-{key}.wav"), 0.0, content + d)]}, name=f"goal-drift-short {key}")


def covers():
    import cover
    cover.make(O, EX, DRY)


def qc():
    pv = S.Preview()
    content = round(pv.dur * S.FPS) / S.FPS
    rep = ["# goal-drift-short: QA report (pending review)", ""]
    fails = []
    for key, name in NAMES.items():
        path = EX / name
        _, _, _, sc = end_info(key)
        end = round(sc.dur * S.FPS) / S.FPS
        base = compose.checks(str(path), dict(width=S.W, height=S.H, fps=S.FPS, duration=content, tolerance=1.0,
                                              exclude_tail=end, end_slide=(content, content + end)))
        final = qc_final.run(str(path), dict(w=S.W, h=S.H, fps=S.FPS))
        dark = qc_final.banding_vmaf(str(path), windows=[(t, 1.0) for t in [pv.at[n] + 0.8 for n in ("agents", "chat", "why", "drift", "fix")] + [content + 2.0]])
        rep += [f"Banding on the darkest scenes and the end slide ({name}): CAMBI {dark[0]['value']['cambi_mean']} (limit 5)."]
        rep += [f"## {name}", "", "| Check | Result | Detail |", "|---|---|---|",
                *[f"| {c['name']} | {'ok' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in base], "", qc_final.report_md(final)]
        fails += [f"{name}: {c['name']}" for c in base if not c["passed"]]
        fails += [f"{name}: {c['check']}" for c in final if not c["ok"] and c["level"] == "error"]
        rep += [f"Warnings: {', '.join(c['check'] for c in final if not c['ok'] and c['level'] != 'error') or 'none'}.", ""]
    for png in ("cover.png", "thumbnail-youtube.png"):
        c = qc_final.thumbnail(str(EX / png))
        rep.append(f"- {png}: {'ok' if c['ok'] else 'FAIL'} ({json.dumps(c['value'])})")
        if not c["ok"] and c["level"] == "error":
            fails.append(png)
    for key in ENDS:
        db = float((O / f"silence-{key}.txt").read_text())
        rep.append(f"- {key}: 0.3 s before s11 measures {db} dB")
        if db > -45:
            fails.append(f"{key}: no silence before s11")
    rep += ["", "## J and L cuts", "", *[f"- J cut: the voice of {line} starts at {v:.2f} s, the picture cuts at {cut:.2f} s ({cut - v:.2f} s early)."
                                       for line, v, cut in pv.jcuts],
            f"- L cut: the wedding bell starts at {pv.lcut[0]:.2f} s and rings on about {1.4 - (pv.lcut[1] - pv.lcut[0]):.1f} s past the cut at {pv.lcut[1]:.2f} s."]
    safe = (O / "safe-area.md").read_text(encoding="utf-8")
    if "No text outside" not in safe:
        fails.append("text outside the safe area")
    rep += ["", "## Safe area (x 70-880, y 300-1300; every frame)", "", safe,
            "## Sync (window -0.10 to +0.05 s; word times measured by CTC alignment)", "", (O / "sync.md").read_text(encoding="utf-8"),
            f"## Verdict: {'FAIL: ' + '; '.join(fails) if fails else 'PASS'}", "",
            "Fixed: '~15,000' (s06) left the safe area at the top of its pop, 27.4 s, both exports: narrower counter.",
            "Fixed: Instagram end slide, first two lines ran past x=880 (not covered by the check above): same safe area as the Short.", "",
            "Still needs a human look: the contact sheets (out/sheet*.png) and listening to both exports."]
    (O / "qa-report.md" if DRY else H / "qa-report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("QC:", "FAIL: " + "; ".join(fails) if fails else "PASS", flush=True)
    if fails and (FULL or not DRY):
        sys.exit(1)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "sheet":
        sheet(float(sys.argv[2]) if len(sys.argv) > 2 else 0.5)
    elif cmd == "video":
        video(sys.argv[2])
    else:
        {"sync": sync, "audio": audio, "ends": ends, "join": join, "covers": covers, "qc": qc}[cmd]()
