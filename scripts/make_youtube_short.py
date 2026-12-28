"""Makes the YouTube Short of a production exported before the two-video rule, without re-rendering its content.

It cuts the production's existing export/video.mp4 exactly where the TechHub end slide starts (the end slide's start
in export/manifest.json), renders only the standard YouTube end slide (narrated, same voice, speed and pronunciation
table as every other Short), mixes that end slide's sound the way the studio does, joins the two and encodes
export/video-youtube-short.mp4 with the export settings (compose.EXPORT_VIDEO, AAC 128k). It also writes
thumbnail-youtube.png and youtube.txt and runs the final checks on the Short (export/youtube-short-checks.json).
The Instagram files (video.mp4, cover.png, caption*.txt) are not touched.

Usage: python scripts/make_youtube_short.py <production id> [--title "..."] [--hashtags a,b,c,d] [--disclaimer "..."]...
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exposit import config, store, director, tts, sound, compose            # noqa: E402
from exposit.render import engine                                           # noqa: E402

SR = 48000


def audio_of(video: Path, out: Path) -> np.ndarray:
    subprocess.run([config.ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(video), "-vn", "-ac", "2", "-ar", str(SR), str(out)], check=True)
    a, _ = sf.read(str(out), dtype="float32", always_2d=True)
    return a


def rms(a: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(a)))) if a.size else 0.0


def make(pid: str, title: str = "", hashtags: list[str] | None = None, disclaimers: list[str] | None = None,
         description: str = "") -> dict:
    d = store.pdir(pid)
    ex = d / "export"
    man = store.read_json(pid, "export/manifest.json")
    rs = {**director.render_settings(pid), **man["settings"]}   # older manifests lack newer keys (e.g. "engine")
    src = ex / "video.mp4"                                 # the existing (Instagram) export: read only
    ends = [s for s in man["scenes"] if s.get("end_slide")]
    if len(ends) > 1:
        raise SystemExit(f"{pid}: expected at most one end slide in the manifest, found {len(ends)}")
    # the boundary, from the production's own timeline; a Reel made without an end slide is kept whole
    cut = float(ends[0]["start"]) if ends else float(man["duration"])
    probe = compose.probe(str(src))
    if abs(probe["duration"] - man["duration"]) > 0.1:
        raise SystemExit(f"{pid}: video.mp4 ({probe['duration']} s) does not match its manifest ({man['duration']} s)")
    content = [s for s in man["scenes"] if not s.get("end_slide")]
    assert abs(sum(s["duration"] for s in content) - cut) < 0.05, "the content scenes end where the end slide starts"

    # 1) the YouTube end slide: narrate (cached by its hash) and render only this clip
    yt = director.end_slide(rs, content[-1]["spec"] if "spec" in content[-1] else
                            next(s for s in store.read_json(pid, "storyboard/board.json")["scenes"] if s["id"] == content[-1]["id"]), pid, "youtube_short")
    wav, hfile = d / "audio" / f"{yt['id']}.wav", d / "audio" / f"{yt['id']}.hash"
    if not (wav.exists() and hfile.exists() and hfile.read_text() == yt["audio_hash"]):
        tts.narrate_scene(yt["sentences"], wav, rs["voice"], rs["speed"], gap=yt["gap"])
        hfile.write_text(yt["audio_hash"])
    tts.unload()
    timing = json.loads(wav.with_suffix(".timing.json").read_text(encoding="utf-8"))
    clip = d / "clips" / f"{yt['clip_hash']}.mp4"
    prev = None
    if engine.needs_prev(yt["spec"]):                      # a transition from the last content scene needs its picture
        board = {s["id"]: s for s in store.read_json(pid, "storyboard/board.json")["scenes"]}
        prev = {"spec": board[content[-1]["id"]], "timing": json.loads((d / "audio" / f"{content[-1]['id']}.timing.json").read_text(encoding="utf-8"))}
    if not clip.exists():
        tmp = clip.with_suffix(".part.mp4")
        engine.render_clip(yt["spec"], timing, str(tmp), rs["w"], rs["h"], rs["fps"], rs["theme"], rs["captions"],
                           caption_style=rs.get("caption_style", "phrase"), prev=prev, fade_out=False)
        tmp.replace(clip)
    sc = engine.Scene(yt["spec"], timing, rs["theme"])
    entry = {"id": yt["id"], "title": yt["title"], "audio_hash": yt["audio_hash"], "clip_hash": yt["clip_hash"], "start": round(cut, 3),
             "duration": round(round(sc.dur * rs["fps"]) / rs["fps"], 3), "pad_start": sc.pad0, "audio_lead": 0.0,
             "treatment": "kinetic", "transition": yt["spec"].get("transition", "fade"), "end_slide": True, "locked": True,
             "events": [{"t": round(sc.cue_time(l["at"]) or 0.0, 3), "action": "line"} for l in yt["spec"]["lines"]]}
    vman = dict(man, scenes=content + [entry], duration=round(cut + entry["duration"], 3))

    with tempfile.TemporaryDirectory() as tdir:
        t = Path(tdir)
        # 2) the end slide's sound: the studio's own mix of the Short (narration, line sounds, the score's end drone),
        #    of which only the part after the cut is used; matched in level to the existing video's content audio
        narr = [(s["start"] + s["pad_start"] - float(s.get("audio_lead", 0.0)), str(d / "audio" / f"{s['id']}.wav")) for s in vman["scenes"]]
        events = []
        for s in vman["scenes"]:
            if s.get("treatment") != "footage" and s.get("transition") != "cut":
                events.append((s["start"], "transition"))
            events += [(s["start"] + e["t"], director.SFX_FOR[e["action"]]) for e in s["events"] if e["action"] in director.SFX_FOR]
        score = director.score_for(vman) if rs.get("score") and rs["music"] else None
        sound.mix(narr, events, vman["duration"], str(t / "mix.wav"), rs["music"], rs["sfx"], [], score=score)
        mix, _ = sf.read(str(t / "mix.wav"), dtype="float32", always_2d=True)
        old = audio_of(src, t / "old.wav")
        n_cut = int(round(cut * SR))
        ref = slice(max(0, n_cut - 20 * SR), n_cut)        # the last 20 s of content in both
        gain = rms(old[ref]) / max(rms(mix[ref]), 1e-6)
        tail = mix[n_cut:n_cut + int(round(entry["duration"] * SR))] * gain
        fade = int(0.012 * SR)                             # a 12 ms join, no click
        head = old[:n_cut].copy()
        head[-fade:] *= np.linspace(1, 0, fade)[:, None]
        tail[:fade] *= np.linspace(0, 1, fade)[:, None]
        audio = np.clip(np.concatenate([head, tail]), -0.95, 0.95)
        sf.write(str(t / "audio.wav"), audio, SR)
        # 3) the picture: the existing content cut at the boundary, then the end-slide clip; one encode
        out = ex / "video-youtube-short.mp4"
        fps = rs["fps"]
        fc = (f"[0:v]trim=end_frame={int(round(cut * fps))},setpts=PTS-STARTPTS,fps={fps},format=yuv420p[a];"
              f"[1:v]setpts=PTS-STARTPTS,fps={fps},format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]")
        subprocess.run([config.ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(src), "-i", str(clip), "-i", str(t / "audio.wav"),
                        "-filter_complex", fc, "-map", "[v]", "-map", "2:a", *compose.EXPORT_VIDEO,
                        "-af", "alimiter=limit=0.84:level=disabled",      # -1.5 dBFS peak, as the studio's master (AAC can overshoot)
                        "-ar", str(SR),
                        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out)], check=True)

    # 4) thumbnail and post text (the Instagram cover and caption stay as they are)
    b = store.read_json(pid, "brief.json", {})
    for k, v in (("youtube_title", title), ("youtube_description", description), ("hashtags", hashtags), ("disclaimers", disclaimers)):
        if v:
            b[k] = v
    store.write_json(pid, "brief.json", b)
    p = store.get_production(pid)
    p["brief"] = b
    store.save_production(p)
    director.write_cover(pid, rs, vman, "youtube_short")
    director.write_post_texts(pid, youtube=True, instagram=False)

    # 5) the final checks on the Short
    full = compose.probe(str(out))["duration"]
    checks = compose.checks(str(out), {"width": rs["w"], "height": rs["h"], "fps": rs["fps"], "duration": director._target_seconds(b),
                                       "tolerance": max(3.0, 0.08 * director._target_seconds(b)), "exclude_tail": entry["duration"],
                                       "empty_skip": director.empty_skip(vman), "end_slide": [cut, cut + entry["duration"]]})
    checks += director.cover_criterion(pid, "youtube_short")
    checks.append({"name": "Under 3 minutes", "passed": full < director.SHORTS_MAX_SECONDS, "detail": f"{full:.1f} s"})
    checks.append({"name": "Content unchanged (cut at the end slide)", "passed": abs(full - (cut + entry["duration"])) < 0.1,
                   "detail": f"content 0-{cut:.3f} s from video.mp4, end slide {entry['duration']:.3f} s"})
    res = {"production": pid, "file": str(out), "cut_at": cut, "duration": full, "size_mb": round(out.stat().st_size / 1e6, 1),
           "passed": all(c["passed"] for c in checks), "checks": checks}
    (ex / "youtube-short-checks.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pid")
    ap.add_argument("--title", default="")
    ap.add_argument("--description-file", default="")
    ap.add_argument("--hashtags", default="")
    ap.add_argument("--disclaimer", action="append", default=[])
    a = ap.parse_args()
    desc = Path(a.description_file).read_text(encoding="utf-8").strip() if a.description_file else ""
    r = make(a.pid, a.title, [x for x in a.hashtags.split(",") if x], a.disclaimer, desc)
    for c in r["checks"]:
        print("PASS" if c["passed"] else "FAIL", c["name"], "|", c["detail"])
    print(json.dumps({k: v for k, v in r.items() if k != "checks"}))
