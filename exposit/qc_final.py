"""Final QC suite (pro upgrade 10, 2026-12-11): every check runs on the exported file, with FFmpeg filters we already
have (no install). run(mp4, expect, ...) -> [{"check", "ok", "level", "value", "rule"}]; report_md(checks).

  spec          error  codec h264 / yuv420p, the expected size and fps, AAC at 48 kHz, faststart, under 2 GB
  loudness      error  EBU R128 integrated -15..-13 LUFS (YouTube normalises to about -14) and true peak <= -1.0 dBTP
  banding       warn   CAMBI (Netflix libvmaf; 0 none .. 24 severe) on sample windows: mean <= 5
  vmaf          warn   VMAF of the export against a lossless master of the same windows (if given): >= 93
  levels        warn   <= 1% of luma / chroma samples outside the broadcast range on every sampled frame
  end_screen    error  long-form: the bottom-right ~20% must be calm in the last 20 s (YouTube end-screen elements)
  bottom_text   warn   long-form: little detail in the bottom 12% (key text there is covered by the player bar)
  thumbnail     error  each thumbnail at 168x94 (YouTube's small size): contrast between its dark and light text
                       tones >= 4.5:1 (WCAG AA), and the image is not mush (enough edges)
  black/freeze/silence come from compose.checks (unchanged) and e2e sync from each production's e2e_sync.py.
"""
from __future__ import annotations
import json, re, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from . import config


def _ff(args, timeout=3600, cwd=None):
    return subprocess.run([config.ffmpeg_exe(), "-hide_banner", "-nostats", *args], capture_output=True, text=True,
                          timeout=timeout, encoding="utf-8", errors="ignore", cwd=cwd)


def _probe(path):
    """Stream facts from `ffmpeg -i` (this FFmpeg build has no ffprobe)."""
    from . import compose
    d = compose.probe(str(path))
    o = _ff(["-i", str(path)]).stderr
    m = re.search(r"Video: \w+[^\n]*?, (yuv\w+|rgb\w+|gray\w*)", o)
    d["pix_fmt"] = m.group(1) if m else ""
    return d


def _c(name, ok, value, rule, level="error"):
    return {"check": name, "ok": bool(ok), "level": level, "value": value, "rule": rule}


def spec(path, w=1920, h=1080, fps=30):
    d = _probe(path)
    f = d["fps"]
    size = Path(path).stat().st_size
    with open(path, "rb") as fh:                              # faststart: moov before mdat
        head = fh.read(1 << 16)
    moov_first = head.find(b"moov") != -1 and (head.find(b"mdat") == -1 or head.find(b"moov") < head.find(b"mdat"))
    val = dict(codec=d["vcodec"], pix=d["pix_fmt"], size=f"{d['width']}x{d['height']}", fps=round(f, 3),
               audio=d["acodec"], rate=d["sample_rate"], mb=round(size / 2 ** 20, 1), faststart=moov_first)
    ok = (val["codec"] == "h264" and val["pix"] == "yuv420p" and val["size"] == f"{w}x{h}" and abs(f - fps) < 0.01
          and val["audio"] == "aac" and str(val["rate"]) == "48000" and size < 2 * 2 ** 30 and moov_first)
    return _c("spec", ok, val, f"h264 yuv420p {w}x{h} {fps} fps, AAC 48 kHz, faststart, < 2 GB")


def loudness(path):
    o = _ff(["-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    tail = o[o.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail).group(1))
    return _c("loudness", -15.0 <= i <= -13.0 and tp <= -1.0, {"lufs": i, "true_peak_db": tp},
              "-15..-13 LUFS integrated, true peak <= -1.0 dBTP")


def _windows(path, n=3, secs=2.0):
    dur = float(_probe(path)["duration"])
    if dur <= secs:
        return [(0.0, dur)]
    return [(round((dur - secs) * (k + 1) / (n + 1), 2), secs) for k in range(n)]


def banding_vmaf(path, master=None, windows=None):
    """CAMBI on the export (reference = itself when there is no master); VMAF only with a master."""
    out = {"cambi": [], "vmaf": []}
    with tempfile.TemporaryDirectory() as d:
        for k, (ss, t) in enumerate(windows or _windows(path)):
            log = Path(d) / f"w{k}.json"
            ref = master or path                                # a relative log name: "C:" breaks filter parsing
            _ff(["-ss", str(ss), "-t", str(t), "-i", str(Path(path).resolve()), "-ss", str(ss), "-t", str(t),
                 "-i", str(Path(ref).resolve()), "-lavfi",
                 f"[0:v][1:v]libvmaf=feature=name=cambi:log_fmt=json:log_path={log.name}:n_threads=2",
                 "-f", "null", "-"], cwd=d)
            if log.exists():
                pm = json.loads(log.read_text())["pooled_metrics"]
                out["cambi"].append(pm["cambi"]["mean"])
                if master:
                    out["vmaf"].append(pm["vmaf"]["mean"])
    cam = round(float(np.mean(out["cambi"])), 2) if out["cambi"] else None
    res = [_c("banding", cam is not None and cam <= 5.0, {"cambi_mean": cam, "windows": len(out["cambi"])},
              "CAMBI mean <= 5 (0 none, 24 severe)", "warn")]
    if master:
        vm = round(float(np.mean(out["vmaf"])), 2) if out["vmaf"] else None
        res.append(_c("vmaf", vm is not None and vm >= 93.0, {"vmaf_mean": vm}, "VMAF >= 93 vs the lossless master", "warn"))
    return res


def levels(path, fps=0.5):
    """Decoded yuv420p planes: the share of luma outside 16-235 and of chroma outside 16-240 (broadcast range),
    measured directly (signalstats BRNG mixes planes and disagreed with a direct count)."""
    d = _probe(path)
    w, h = d["width"], d["height"]
    p = subprocess.run([config.ffmpeg_exe(), "-v", "error", "-i", str(path), "-vf", f"fps={fps},format=yuv420p",
                        "-f", "rawvideo", "-"], capture_output=True)
    n = w * h * 3 // 2
    raw = np.frombuffer(p.stdout, np.uint8)
    worst_y = worst_c = 0.0
    frames = len(raw) // n
    for k in range(frames):
        f = raw[k * n:(k + 1) * n]
        y, c = f[: w * h], f[w * h:]
        worst_y = max(worst_y, float(np.mean((y < 16) | (y > 235))))
        worst_c = max(worst_c, float(np.mean((c < 16) | (c > 240))))
    return _c("levels", worst_y <= 0.01 and worst_c <= 0.01,
              {"frames": frames, "luma_out_worst": round(worst_y, 4), "chroma_out_worst": round(worst_c, 4)},
              "<= 1% of luma (16-235) and chroma (16-240) samples outside broadcast range on every sampled frame", "warn")


def _frames(path, ss, t, fps, w=480, h=270):
    p = subprocess.run([config.ffmpeg_exe(), "-v", "error", "-ss", str(ss), "-t", str(t), "-i", str(path), "-vf",
                        f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8)
    return a[: len(a) // (w * h) * (w * h)].reshape(-1, h, w).astype(np.float32)


def _edges(g):
    gx, gy = np.abs(np.diff(g, axis=1))[:-1, :], np.abs(np.diff(g, axis=0))[:, :-1]
    return float(((gx + gy) > 40).mean())


def end_screen(path, last=20.0, frac=0.2, max_edges=0.02, max_motion=3.0):
    dur = float(_probe(path)["duration"])
    fr = _frames(path, max(0.0, dur - last), last, 2)
    h, w = fr.shape[1:]
    side = frac ** 0.5                                                       # a corner square holding `frac` of the frame
    reg = fr[:, int(h * (1 - side)):, int(w * (1 - side)):]
    e = max((_edges(r) for r in reg), default=0.0)
    m = float(np.mean(np.abs(np.diff(reg, axis=0)))) if len(reg) > 1 else 0.0
    return _c("end_screen", e <= max_edges and m <= max_motion, {"edge_share_max": round(e, 4), "motion_mean": round(m, 2)},
              f"last {last:.0f} s: bottom-right region calm (edges <= {max_edges:.0%}, motion <= {max_motion})")


def bottom_text(path, frac=0.12, max_edges=0.03):
    dur = float(_probe(path)["duration"])
    fr = _frames(path, 0, dur, 0.5)
    h = fr.shape[1]
    e = [_edges(f[int(h * (1 - frac)):, :]) for f in fr]
    busy = float(np.mean([x > max_edges for x in e])) if e else 0.0
    return _c("bottom_text", busy <= 0.1, {"busy_share": round(busy, 3)},
              f"bottom {frac:.0%} detailed (edges > {max_edges:.0%}) on <= 10% of sampled frames", "warn")


def _lum(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def thumbnail(png, min_contrast=4.5, min_edges=0.04):
    """At 168x94: the contrast between the image's two tone classes (Otsu split: text and its background in a
    good thumbnail), and the edge share (detail survives the downscale)."""
    p = subprocess.run([config.ffmpeg_exe(), "-v", "error", "-i", str(png), "-vf", "scale=168:94:flags=area",
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    a = np.frombuffer(p.stdout, np.uint8).reshape(94, 168, 3).astype(np.float32)
    L = _lum(a).ravel()
    # Otsu: split the pixels into a dark and a light tone class (text vs its background); compare the class means
    hist, edges = np.histogram(L, 256, (0, 1))
    w0 = np.cumsum(hist); w1 = w0[-1] - w0
    m = np.cumsum(hist * (edges[:-1] + edges[1:]) / 2)
    mu0 = m / np.maximum(w0, 1); mu1 = (m[-1] - m) / np.maximum(w1, 1)
    k = int(np.argmax(w0 * w1 * (mu0 - mu1) ** 2))
    lo, hi = mu0[k], mu1[k]
    small = min(w0[k], w1[k]) / len(L)                        # a tone class under 2% of the image is noise, not text
    ratio = (hi + 0.05) / (lo + 0.05) if small >= 0.02 else 1.0
    e = _edges(a.mean(axis=2))
    return _c(f"thumbnail {Path(png).name}", ratio >= min_contrast and e >= min_edges,
              {"contrast": round(float(ratio), 2), "edge_share": round(e, 3)},
              f"at 168x94: contrast >= {min_contrast}:1, edges >= {min_edges:.0%}")


def thumbnail_click(png, meta=None):
    """A thumbnail made by render/thumbs.py, checked against its layout data (<png>.json): exact size (and < 2 MB at
    1280x720), 1-3 headline words, each word at least 8 px tall and 4.5:1 when the image is 160 px wide, no two texts overlapping and nothing
    in the bottom-right corner (YouTube draws the duration there)."""
    png = Path(png)
    meta = meta or json.loads(png.with_suffix(".json").read_text(encoding="utf-8"))
    im = Image.open(png).convert("RGB")
    W, H = im.size
    k = 160 / W
    small = np.asarray(im.resize((160, round(H * k)), Image.LANCZOS), np.float32)
    words = [h for h in meta["headline"] if not h.get("sub")]
    caps, ratios = [], []
    for h in words:
        x0, y0, x1, y1 = (v * k for v in h["box"])
        L = _lum(small[max(0, int(y0) - 2):int(y1) + 3, max(0, int(x0) - 2):int(x1) + 3])
        lo, hi = np.percentile(L, 12), np.percentile(L, 88)    # the outline / background against the letter faces
        ratios.append(round(float((hi + 0.05) / (lo + 0.05)), 2))
        caps.append(round(h["cap"] * k, 1))
    corner = (W * 0.80, H * 0.84)
    boxes = [h["box"] for h in meta["headline"] + meta["labels"] + [meta["brand"]]] + meta["objects"]
    intruders = sum(1 for b in boxes if b[2] > corner[0] and b[3] > corner[1])
    texts = [h["box"] for h in meta["headline"] + meta["labels"] + [meta["brand"]]]
    clashes = sum(1 for i, a in enumerate(texts) for b in texts[i + 1:]
                  if min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1]))
    covered = sum(1 for h in words for o in meta["objects"]           # 6 px of slack: the boxes are generous
                  if min(h["box"][2], o[2]) - max(h["box"][0], o[0]) > 6 and min(h["box"][3], o[3]) - max(h["box"][1], o[1]) > 6)
    n_words = sum(len(h["text"].split()) for h in words)
    size_ok = (W, H) in ((1280, 720), (1080, 1920)) and (W < H or png.stat().st_size < 2_000_000)
    ok = size_ok and 1 <= n_words <= 3 and bool(caps) and min(caps) >= 8 and min(ratios) >= 4.5 and not intruders and not clashes and not covered
    return _c(f"thumbnail {png.name}", ok,
              {"size": f"{W}x{H}", "kb": png.stat().st_size // 1000, "words": n_words, "cap_px_at_160": caps,
               "contrast_at_160": ratios, "corner_intruders": intruders, "text_overlaps": clashes, "headline_on_objects": covered},
              "1280x720 < 2 MB or 1080x1920; 1-3 words, >= 8 px and >= 4.5:1 at 160 px wide; bottom-right clear; no text on text; headline clear of the objects")


def run(path, expect: dict | None = None, master=None, thumbnails=(), long_form=False) -> list[dict]:
    e = expect or {}
    out = [spec(path, e.get("w", 1920), e.get("h", 1080), e.get("fps", 30)), loudness(path), *banding_vmaf(path, master),
           levels(path)]
    if long_form:
        out += [end_screen(path), bottom_text(path)]
    out += [thumbnail_click(t) if Path(t).with_suffix(".json").exists() else thumbnail(t) for t in thumbnails]
    return out


def report_md(checks) -> str:
    ok = all(c["ok"] for c in checks if c["level"] == "error")
    rows = [f"## Final QC: {'PASS' if ok else 'FAIL'}", "", "| Check | Result | Level | Value | Rule |", "|---|---|---|---|---|"]
    for c in checks:
        rows.append(f"| {c['check']} | {'ok' if c['ok'] else 'FAIL'} | {c['level']} | `{json.dumps(c['value'])}` | {c['rule']} |")
    return "\n".join(rows) + "\n"
