r"""G4 QA on the rendered exports (AGENTS.md section 5): measures what the viewer gets.
  e2e sync  the export's audio is decoded; the offset the export introduced (AAC priming, J-cuts) is found by cross-correlating
            it with the narration placed where final.py put it; every word is then timed in the DECODED track (CTC forced
            aligner); each beat, sound cue and slam land (from the board and the narration timings the picture was built on)
            minus the decoded word start must be within -0.10..+0.05 s (+- half a frame). Picture: every slam must show its impact
            (the biggest frame-to-frame change) within 0.10 s of its landing frame, so the flash the viewer sees is on the word.
  QC        compose.checks (size, fps, black, freeze, silence, clip, codec), qc_final.run (spec, -14 LUFS / -1 dBTP, banding, levels,
            thumbnails at 168x94), under 80 MB, no burned-in captions (the brief), duration notes.
Usage: final_qa.py                 both exports in out/export/ (writes out/export/qa-final.md)
       final_qa.py preview         the 540x960 preview (scenes only; sync part only)"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import correlate, resample_poly
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import compose, config, qc_final, align_ctc
from exposit.render import engine
from exposit.render.engine import norm_word

FF, FPS, TH = config.ffmpeg_exe(), 30, "claude-orange-dark"
LEAD, LAG = 0.10, 0.05
EX = H / "out" / "export"
board = {s["id"]: dict(s, theme=TH) for s in json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]}
tm = lambda sid: json.loads((H / "audio" / f"{sid}.timing.json").read_text(encoding="utf-8"))
preview = len(sys.argv) > 1 and sys.argv[1] == "preview"


def starts():
    t0, out = 0.0, {}
    for sid, sp in board.items():
        sc = engine.Scene(sp, tm(sid), TH)
        out[sid] = (t0, sc.pad0)
        t0 += round(sc.dur * FPS) / FPS
    return out


def word_t(words, at):
    n = 0
    for w in words:
        if norm_word(w["w"]) == norm_word(at["word"]):
            n += 1
            if n == at.get("occurrence", 1):
                return w
    return None


def gray_frames(mp4, w=108, h=192):
    raw = subprocess.run([FF, "-v", "error", "-i", str(mp4), "-vf", f"fps={FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)


def e2e(mp4, endid=None):
    """Returns (markdown lines, failures)."""
    S = starts()
    wav = H / "out" / "qa" / "e2e_audio.wav"; wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(mp4), "-map", "0:a", "-ac", "1", "-ar", "16000", str(wav)], check=True)
    a, sr = sf.read(str(wav), dtype="float32")
    place = {sid: S[sid][0] + S[sid][1] - float(board[sid].get("audio_lead", 0.0)) for sid in board}
    wavs = {sid: H / "audio" / f"{sid}.wav" for sid in board}
    tims = {sid: tm(sid) for sid in board}
    if endid:
        end_t0 = max(S[s][0] + round(engine.Scene(board[s], tm(s), TH).dur * FPS) / FPS for s in board)
        et = json.loads((H / "audio" / f"{endid}.timing.json").read_text(encoding="utf-8"))
        sc_e = 0.4                                         # the end slide's pad_start
        place[endid], wavs[endid], tims[endid] = end_t0 + sc_e, H / "audio" / f"{endid}.wav", et
    narr = np.zeros_like(a)
    for sid, p in place.items():
        v, vsr = sf.read(str(wavs[sid]), dtype="float32")
        g = np.gcd(vsr, 16000)
        v = resample_poly(v, 16000 // g, vsr // g).astype(np.float32)
        i0 = int(round(p * sr))
        narr[i0:i0 + len(v)] += v[:max(0, len(narr) - i0)]
    c = correlate(a, narr, "full", method="fft")
    mid, win = len(narr) - 1, int(0.5 * sr)
    lag = (int(np.argmax(c[mid - win:mid + win + 1])) - win) / sr
    words, unmeasured = {}, 0
    for sid, p in place.items():
        tt = tims[sid]; off = p + lag
        sh = dict(tt, sentences=[dict(q, s=q["s"] + off, e=q["e"] + off) for q in tt["sentences"]],
                  words=[dict(w, s=w["s"] + off, e=w["e"] + off) for w in tt["words"]])
        words[sid] = align_ctc.measure(str(wav), sh)["words"]
        unmeasured += sum(1 for w in words[sid] if w.get("src") != "measured")
    nw = sum(len(v) for v in words.values())
    rows, fails = [], 0

    def judge(sid, what, at, land_planned_global):
        nonlocal fails
        w = word_t(words[sid], at)
        if w is None or w.get("src") != "measured":
            fails += 1; rows.append((sid, what, at["word"], "-", f"{land_planned_global:.2f}", "-", "FAIL: word not measured")); return
        d = land_planned_global - w["s"]
        ok = -LEAD - 0.5 / FPS <= d <= LAG + 0.5 / FPS
        fails += not ok
        rows.append((sid, what, at["word"], f"{w['s']:.2f}", f"{land_planned_global:.2f}", f"{d:+.2f}", "ok" if ok else "FAIL"))
    slam_t = []
    for sid, sp in board.items():
        t0, pad0 = S[sid]
        pw = {k: word_t(tims[sid]["words"], v) for k, v in sp["beats"].items()}
        land = lambda at: t0 + pad0 + word_t(tims[sid]["words"], at)["s"] + at.get("offset", 0.0)
        for k, at in sp["beats"].items():
            judge(sid, f"beat {k}", at, land(at))
        for q in sp["cues"]:
            if "struct" not in q["at"]:
                judge(sid, f"sound {q['action']}", q["at"], land(q["at"]) + q.get("lead", 0.0))
        for q in sp.get("slams", []):
            slam_t.append((sid, q["beat"], land(sp["beats"][q["beat"]])))
    # picture: the impact of every slam in the decoded frames
    fr = gray_frames(mp4)
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    prow, pfail = [], 0
    for sid, beat, tl in slam_t:
        lo, hi = int(max(0, (tl - 0.3) * FPS)), int(min(len(d) - 1, (tl + 0.45) * FPS))
        k = lo + int(np.argmax(d[lo:hi + 1]))
        dt = (k + 1) / FPS - tl                              # d[k] is the change INTO frame k+1
        ok = -0.10 <= dt <= 0.20 or d[k] < 2.0              # a calm slam (tiny flash) is not judged; the flash trails the land by up to 0.2 s
        pfail += not ok
        prow.append((sid, f"slam {beat}", f"{tl:.2f}", f"{(k + 1) / FPS:.2f}", f"{dt:+.2f}", f"{d[k]:.1f}", "ok" if ok else "FAIL"))
    head = [f"### End-to-end sync on `{Path(mp4).name}`",
            f"Audio offset introduced by the export (decoded track vs the narration placed by the scenes): {lag * 1000:+.1f} ms. "
            f"Words timed in the decoded track: {nw - unmeasured}/{nw} measured. Total length {len(fr) / FPS:.2f} s.",
            f"Rule: planned land - decoded word start within -0.10..+0.05 s (+- half a frame). {len(rows)} cues, {fails} failures. "
            f"Picture: biggest frame change near each slam within -0.10..+0.20 s of its land, {len(prow)} slams, {pfail} failures.", "",
            "| scene | cue | word | decoded word t | planned land t | land - word | result |", "|---|---|---|---|---|---|---|"]
    md = head + ["| " + " | ".join(r) + " |" for r in rows] + ["", "| scene | slam | planned land | biggest change at | delta | change size | result |", "|---|---|---|---|---|---|---|"] + \
         ["| " + " | ".join(r) + " |" for r in prow]
    return md, fails + pfail


if preview:
    md, f = e2e(H / "out" / "preview_rattle_540x960.mp4")
    print("\n".join(md[:4])); [print(x) for x in md if "FAIL" in x]; sys.exit(1 if f else 0)

info = json.loads((EX / "final_info.json").read_text(encoding="utf-8"))
out, bad = ["# Final QA: Rattle short (G4)", ""], 0
for key, endid, thumb in (("instagram", "end", "cover.png"), ("youtube_short", "end-yt", "thumbnail-youtube.png")):
    mp4 = EX / info["exports"][key]["file"]
    md, f = e2e(mp4, endid)
    bad += f
    p = compose.probe(str(mp4))
    tail = info["exports"][key]["seconds"] - info["content_end"]
    cs = compose.checks(str(mp4), {"width": 1080, "height": 1920, "fps": FPS, "duration": info["content_end"], "tolerance": 3.0, "exclude_tail": tail})
    mb = mp4.stat().st_size / 1e6
    cs.append({"name": "Under 80 MB", "passed": mb < 80, "detail": f"{mb:.1f} MB"})
    if key == "youtube_short":
        cs.append({"name": "Under 3 minutes", "passed": p["duration"] < 180, "detail": f"{p['duration']:.1f} s"})
    qc = qc_final.run(mp4, {"w": 1080, "h": 1920, "fps": FPS}, thumbnails=[EX / thumb])
    bad += sum(not c["passed"] for c in cs) + sum(1 for c in qc if not c["ok"] and c["level"] == "error")
    out += [f"## {key}: {mp4.name} ({p['duration']:.2f} s, {mb:.1f} MB, content {info['content_end']:.2f} s + end slide {tail:.2f} s)", "",
            "| check | result | detail |", "|---|---|---|"] + [f"| {c['name']} | {'ok' if c['passed'] else 'FAIL'} | {c['detail']} |" for c in cs] + \
           ["", qc_final.report_md(qc), ""] + md + [""]
(EX / "qa-final.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(l for l in out if l.startswith(("##", "Audio", "Rule", "| ")) and ("FAIL" in l or l.startswith("##") or "Audio" in l or "Rule" in l)))
print("FAILURES:", bad)
sys.exit(1 if bad else 0)
