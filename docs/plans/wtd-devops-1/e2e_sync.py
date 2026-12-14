r"""END-TO-END sync check on a rendered MP4 (owner, 2026-12-11): measures what the viewer gets, not what the board says.
  audio: the MP4's audio track is decoded; the offset the export introduced (AAC priming, edit lists, J-cuts) is
         measured by cross-correlating it with the narration placed where the scenes put it; then every word is timed
         in the DECODED track with the CTC forced aligner (exposit/align_ctc.py; faster-whisper only if CTC is missing: its
         word starts are off by up to 0.4 s), one sentence at a time;
  video: for every cue, the renderer draws its LANDED state (land.py: the pointer/finger tip within 10 px of its
         target, a pose 90% complete, a label slam settled, a diagram element half visible, a Blender keyframe change
         half done, a 3D label 90% in), and the check searches the MP4's decoded frames for when that state appears,
         inside the cue's own region (where the landed frame differs from the frame before the cue): the first frame
         whose difference from the landed image is within 5% of the closest match. That frame is when the viewer
         sees it land.
Rule: land - word start in -0.10..+0.05 s (+-half a frame: the video has 30 frames per second).
Sounds are audio: they ride on the measured export offset. Usage:
  e2e_sync.py out\preview_s1_s2_s3_s4.mp4 s1 s2 s3 s4   -> out/qa/e2e_sync.md and the table in qa-report.md"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import ndimage
from scipy.signal import correlate, resample_poly
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import config, align, align_ctc
from exposit.render import engine, blender3d
from exposit.render.engine import norm_word
import land

TH, FPS, W, HH = "paper-explainer", 30, 540, 960
LEAD, LAG = 0.10, 0.05
FF = config.ffmpeg_exe()


def tim(sid):
    return json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))


def boards(sids):
    """The specs exactly as gate.py renders them (a rendered Blender shot with its overlays, else the 2D version)."""
    board = {s["id"]: dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
    pid = (H / "pid.txt").read_text().strip() if (H / "pid.txt").exists() else ""
    out = {}
    for sid in sids:
        sp, tm = board[sid], tim(sid)
        if sp.get("treatment") == "blender3d":
            sec = round(engine.Scene(sp, tm, TH).dur, 2)
            d = R / "data" / "productions" / pid / "shots" / sid / "3d" / blender3d.shot_hash(dict(sp, seconds=sec), *blender3d.render_size(1080, 1920), 30)
            sp = dict(sp, _shot_dir=str(d), seconds=sec) if pid and (d / "done.json").exists() else dict(blender3d.fallback_spec(sp), theme=TH, audio_lead=sp.get("audio_lead", 0.0))
        out[sid] = sp
    return out


def frames(mp4):
    p = subprocess.Popen([FF, "-v", "error", "-i", str(mp4), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = W * HH * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(HH, W, 3)
    p.wait()


def cue_list(sid, sp, tm, full):
    """Every word-anchored visual cue of a scene with its start and land (scene seconds). `full` is the board spec
    (a Blender scene keeps its 3D labels and frame cues there)."""
    sc = engine.Scene(sp, tm, TH)
    is3d = bool(sp.get("_shot_dir"))
    sl = land.stick_lands(full, tm)
    dl = land.diagram_lands([full], {sid: tm})
    wc = lambda at: isinstance(at, dict) and "word" in at
    out = []
    for k, at in (full.get("ev") or {}).items():
        if wc(at) and not (is3d and k not in ("lslam", "rslam")):     # a 3D shot does not draw the 2D diagram
            out.append((f"diagram: {k}", at, land.land_of("diagram", full, k, sl, dl)))
    out += [(f"text: {k['text']}", k["at"], land.TEXT) for k in full.get("kin", []) if wc(k["at"])]
    for i, a in enumerate((full.get("stick") or {}).get("acts", [])):
        if wc(a["at"]):
            out.append((f"Stick: {a.get('pose') or 'hop'}" + (f" -> {a['aim']}" if isinstance(a.get("aim"), str) else ""), a["at"], sl[i]))
    if is3d:
        out += [(f"3D label: {l['text']}", l["at"], land.LABEL3D) for l in full["params"]["paper"].get("labels", []) if wc(l.get("at"))]
        for q in full.get("sync3d", []):
            at = {"word": q["word"], "occurrence": q["occ"]}
            out.append((q["what"], dict(at, t=q["frame"] / 30.0), land.FRAME3D[q["param"]] / 30.0))
    res = []
    for what, at, ld in out:
        t = at["t"] if "t" in at else sc.cue_time(at)
        res.append(dict(what=what, word=at["word"], occ=at.get("occurrence", 1), start=t, land=t + ld))
    return res


def run(mp4, sids):
    full = {s["id"]: s for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
    sp_, tm_ = boards(sids), {s: tim(s) for s in sids}
    sc_ = {s: engine.Scene(sp_[s], tm_[s], TH) for s in sids}
    t0, x = {}, 0.0
    for s in sids:                                      # gate.py: each clip is a whole number of frames
        t0[s] = x
        x += round(sc_[s].dur * FPS) / FPS
    qa = H / "out" / "qa"; qa.mkdir(parents=True, exist_ok=True)
    # ---- audio: decode, export offset, word times in the decoded track
    wav = qa / "e2e_audio.wav"
    subprocess.run([FF, "-v", "error", "-y", "-i", str(mp4), "-map", "0:a", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    a, sr = sf.read(str(wav), dtype="float32")
    narr = np.zeros_like(a)
    for s in sids:
        v, vsr = sf.read(str(H / "audio" / f"{s}.wav"), dtype="float32")
        g = np.gcd(vsr, 16000)
        v = resample_poly(v, 16000 // g, vsr // g).astype(np.float32)
        i0 = int(round((t0[s] + sc_[s].pad0 - float(sp_[s].get("audio_lead", 0.0))) * sr))
        narr[i0:i0 + len(v)] += v[:max(0, len(narr) - i0)]
    c = correlate(a, narr, "full", method="fft")
    mid, win = len(narr) - 1, int(0.5 * sr)
    lag = (int(np.argmax(c[mid - win:mid + win + 1])) - win) / sr
    words, unmeasured = {}, 0
    for s in sids:
        off = t0[s] + sc_[s].pad0 - float(sp_[s].get("audio_lead", 0.0)) + lag
        tm = tm_[s]
        sh = dict(tm, sentences=[dict(q, s=q["s"] + off, e=q["e"] + off) for q in tm["sentences"]],
                  words=[dict(w, s=w["s"] + off, e=w["e"] + off) for w in tm["words"]])
        words[s] = (align_ctc if align_ctc.available() else align).measure(str(wav), sh)["words"]
        unmeasured += sum(1 for w in words[s] if w.get("src") != "measured")

    def word_at(s, word, occ):
        n = 0
        for w in words[s]:
            if norm_word(w["w"]) == norm_word(word):
                n += 1
                if n == occ:
                    return w["s"], w.get("src") == "measured"
        return None, False
    # ---- the landed image of every cue, and its region
    cues = []
    for s in sids:
        tr = engine.build(sp_[s], tm_[s], TH, portrait=True)
        for q in cue_list(s, sp_[s], tm_[s], full[s]):
            img = land._render(tr, q["land"], W, HH)
            pre = land._render(tr, q["start"] - 2 / FPS, W, HH)
            m = ndimage.binary_dilation(np.abs(img - pre).sum(axis=2) > 40, iterations=3)
            q.update(s=s, img=img, mask=m, still=m.sum() < 30, t_start=t0[s] + q["start"], t_land=t0[s] + q["land"],
                     lo=t0[s] + max(0.0, q["start"] - 0.35), hi=min(t0[s] + sc_[s].dur - 1 / FPS, t0[s] + q["land"] + 0.6))
            cues.append(q)
    # ---- one pass over the decoded frames: each cue's distance to its landed image, frame by frame
    dist = {i: {} for i in range(len(cues))}
    for f, fr in enumerate(frames(mp4)):
        t = f / FPS
        frr = None
        for i, q in enumerate(cues):
            if q["still"] or not (q["lo"] - 1e-6 <= t <= q["hi"] + 1e-6):
                continue
            frr = fr.astype(np.int16) if frr is None else frr
            dist[i][f] = float(np.abs(frr[q["mask"]] - q["img"][q["mask"]]).mean())
    rows, fails = [], 0
    for i, q in enumerate(cues):
        wt, measured = word_at(q["s"], q["word"], q["occ"])
        wd = q["word"] + (f" #{q['occ']}" if q["occ"] > 1 else "")
        if q["still"]:                                   # already in place (e.g. the pointer stays on the same target)
            lt, how = q["t_start"], "no visible change (already in place): lands at its start"
        else:
            d = dist[i]
            fs = sorted(d)
            f_start = next((f for f in fs if f / FPS >= q["t_start"] - 1e-6), fs[0])
            cand = [f for f in fs if f >= f_start - 1] or fs     # only frames from the cue's start on (an earlier, closer match is not its landing)
            dmin, d0 = min(d[f] for f in cand), d[cand[0]]
            lf = next(f for f in cand if d[f] <= dmin + 0.05 * max(1e-6, d0 - dmin))
            lt, how = lf / FPS, f"video frame matches the landed image (min diff {dmin:.1f})"
        if wt is None:
            fails += 1
            rows.append((q["s"], q["what"], wd, "-", f"{q['t_start']:.2f}", f"{q['t_land']:.2f}", f"{lt:.2f}", "-", how, "FAIL: word not found"))
            continue
        dd = lt - wt
        ok = -LEAD - 0.5 / FPS <= dd <= LAG + 0.5 / FPS
        fails += not ok
        rows.append((q["s"], q["what"], wd, f"{wt:.2f}" + ("" if measured else "*"), f"{q['t_start']:.2f}", f"{q['t_land']:.2f}",
                     f"{lt:.2f}", f"{dd:+.2f}", how, "ok" if ok else "FAIL (allowed -0.10..+0.05)"))
    nw = sum(len(v) for v in words.values())
    head = [f"End-to-end sync check on `{Path(mp4).name}` ({', '.join(sids)}): {len(rows)} visual cues, {fails} failures.",
            f"Audio offset introduced by the export (decoded track vs the narration placed by the scenes, cross-correlation): "
            f"{lag * 1000:+.1f} ms. Words timed in the decoded track: {nw - unmeasured}/{nw} measured (* = interpolated).",
            "Rule: the moment the viewer sees the action land (found in the decoded frames) minus the spoken word's start "
            "(found in the decoded audio) is within -0.10..+0.05 s (+-half a frame at 30 fps).", "",
            "| scene | cue | word | word at (s) | starts (s) | lands, planned (s) | lands, in the video (s) | land - word | measured by | result |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    md = head + ["| " + " | ".join(r) + " |" for r in rows]
    (qa / "e2e_sync.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    rep = H / "qa-report.md"
    txt = rep.read_text(encoding="utf-8") if rep.exists() else "# QA report\n"
    block = "<!-- e2e-sync:start -->\n## End-to-end sync (rendered MP4)\n\n" + "\n".join(md) + "\n<!-- e2e-sync:end -->"
    txt = re.sub(r"<!-- e2e-sync:start -->.*?<!-- e2e-sync:end -->", lambda m: block, txt, flags=re.S) if "e2e-sync:start" in txt else txt.rstrip() + "\n\n" + block + "\n"
    rep.write_text(txt, encoding="utf-8")
    print(md[0]); print(md[1])
    for r in rows:
        if r[-1].startswith("FAIL"):
            print("  ", " | ".join(r))
    return fails


if __name__ == "__main__":
    mp4 = Path(sys.argv[1])
    if not mp4.is_absolute():
        mp4 = H / mp4
    sys.exit(1 if run(mp4, sys.argv[2:]) else 0)
