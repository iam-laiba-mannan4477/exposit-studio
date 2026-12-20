r"""G2 narration for the Rattle short: Chatterbox (ref_voice.wav, the approved voice), N takes per line, best take picked by
exposit.voice_takes.pick_many (trimmed, scored, saved as audio/cb/<line>.takes.json), then each scene is assembled exactly as
tts.narrate_scene does (broadcast chain, room tone, CTC word times) into audio/<sid>.wav + .timing.json, and script.json is written.
Run in Laiba's PowerShell, Chrome closed, studio not needed:
    .venv\Scripts\python.exe docs\plans\rattle\narrate.py [takes_per_line=3]
Re-running reuses finished takes (delete audio\cb to start over)."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[1].parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from lines import LINES

REF = str(R / "docs" / "plans" / "voice-samples" / "ref_voice.wav")
EMO = {"question": dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8),   # approved sample settings (wtd-devops-1)
       "explain": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7)}
CB = H / "audio" / "cb"
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3


def emo(text):
    return "question" if text.endswith("?") else "explain"


if __name__ == "__main__":
    import soundfile as sf
    from exposit import tts, voice_takes as VT
    script = {"scenes": [{"id": i, "title": t, "sentences": [{"text": x, "claims": cl} for x, cl in s], "terms": []} for i, t, s in LINES]}
    (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
    (H / "audio").mkdir(exist_ok=True); CB.mkdir(parents=True, exist_ok=True)
    flat = [(f"{sid}_{i}", x) for sid, _, ss in LINES for i, (x, _) in enumerate(ss)]
    jobs = [dict(text=x, out=str(CB / f"{n}.wav"), ref=REF, emotion=emo(x), **EMO[emo(x)]) for n, x in flat]
    todo = [j for j in jobs if not Path(j["out"]).exists()]
    print(f"{len(flat)} lines, {len(todo)} to make x {N} takes (Chatterbox on CPU: this takes a while)", flush=True)
    takes = VT.make_takes(todo, N, CB / "takes") if todo else {}
    picked = VT.pick_many([dict(takes=takes[j["out"]], text=j["text"], emotion="curious" if j["emotion"] == "question" else "",
                                out=j["out"]) for j in todo])
    bad = []
    for j, r in zip(todo, picked):
        print(Path(j["out"]).stem, "ok" if r["ok"] else "REJECTED", {k: r[k] for k in r if k in ("score", "n")}, flush=True)
        if not r["ok"]:
            bad.append(Path(j["out"]).stem)
            d = json.loads(Path(j["out"]).with_suffix(".takes.json").read_text(encoding="utf-8"))
            print("   script:", j["text"])
            for t in d["takes"]:
                print("   heard :", t["heard"], f"(missing {t['missing']}, extra {t['extra']}, score {t['score']})", flush=True)
    if bad:
        sys.exit("every take rejected for: " + ", ".join(bad) + " -> re-run (new takes are made for these lines only)")
    cur = {}
    def synth(text, voice, speed, lang="en-us", pron=None):
        a, sr = sf.read(str(CB / f"{cur['sid']}_{cur['texts'].index(text)}.wav"), dtype="float32")
        assert sr == tts.SR, sr
        return tts._trim(a)
    tts.synth_sentence = synth
    total = 0.0
    for sid, _, ss in LINES:
        cur.update(sid=sid, texts=[x for x, _ in ss])
        t = tts.narrate_scene(cur["texts"], H / "audio" / f"{sid}.wav", "chatterbox", 1.0, gap="auto")
        t["voice"] = "chatterbox (ref_voice.wav), best of %d takes" % N
        (H / "audio" / f"{sid}.timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
        m = t.get("alignment", {})
        total += t["duration"]
        print(sid, round(t["duration"], 2), "s", m if isinstance(m, str) else f"{m.get('engine')} {m.get('measured')}/{m.get('words')} measured", flush=True)
    print("narration total", round(total, 2), "s (target 45-60 s with the end slide)")
