"""The two end slides (Instagram: "...And follow Tech Hub." / YouTube Short: "...And subscribe to Tech with Laiba.") in the
Chatterbox voice, like the rest of the Reel (the studio would narrate them with Kokoro, a different voice). Each line is one
take set (3 takes), trimmed and picked with voice_takes (first full match cut, zero extra words), then joined with the
0.55 s end-slide pauses by tts.narrate_scene (same polish chain, CTC word times). Writes the production's
audio/end.wav + .timing.json and end-yt.*; their .hash files (the studio's own input hashes) stay.
Usage: end_chatterbox.py   (loads Chatterbox once; do not run next to another heavy job)"""
import json, sys
from pathlib import Path
import soundfile as sf
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import tts, voice_takes as VT, store, director
from exposit.heavy import heavy

PID = (H / "pid.txt").read_text().strip()
OUT = R / "data" / "productions" / PID / "audio"
WORK = H / "audio" / "end_cb"
REF = R / "docs" / "plans" / "voice-samples" / "ref_voice.wav"
PRESET = dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75)          # the "warm" preset of narrate_long
S = store.get_settings()
D = getattr(store, "DEFAULT_SETTINGS", {})
VARS = {"end": [x.strip() for x in (S.get("end_slide_spoken") or D["end_slide_spoken"])],
        "end-yt": [x.strip() for x in (S.get("youtube_end_slide_spoken") or D["youtube_end_slide_spoken"])]}
lines = sorted({t for v in VARS.values() for t in v})
spoken = {t: tts.spoken(t) for t in lines}                                  # "Laiba" -> "Lye-bah"
jobs = [dict(text=spoken[t], out=str(WORK / f"line{i}.wav"), ref=str(REF), **PRESET) for i, t in enumerate(lines)]
have = {j["out"]: [str(WORK / f"{Path(j['out']).stem}_take{k}.wav") for k in range(3)] for j in jobs}
if all(Path(p).exists() for v in have.values() for p in v):                  # a stopped run already made the takes
    takes = have
else:
    takes = VT.make_takes(jobs, 3, WORK)                                    # one Chatterbox load for every take
picked = {}
SHARE = WORK / "share_cut.wav"                                              # "Share." is cut from a "Like. Share." take (cut_share.py)
if not SHARE.exists():                                                      # no Chatterbox "Share." (cut_share.py found no clean take): the
    import numpy as np                                                       # old Kokoro end slide's "Share." (kept in end_cb/kokoro), level-matched
    kd = json.loads((WORK / "kokoro" / "end.timing.json").read_text(encoding="utf-8"))
    sen = next(x for x in kd["sentences"] if x["text"].strip() == "Share.")
    k, sr = sf.read(str(WORK / "kokoro" / "end.wav"), dtype="float32")
    k = tts._trim(k[int(sen["s"] * sr):int((sen["e"] + 0.05) * sr)])
    ref, _ = sf.read(str(WORK / "pick3.wav"), dtype="float32")              # "Like." in the Chatterbox voice: the level to match
    rms = lambda x: float(np.sqrt(np.mean(np.square(x[np.abs(x) > 0.01 * np.abs(x).max()]))))
    k = k * (rms(ref) / rms(k))
    n = int(0.03 * sr); k[:n] *= np.linspace(0, 1, n); k[-n:] *= np.linspace(1, 0, n)
    print("Share. from the Kokoro end slide:", round(len(k) / sr, 2), "s, gain", round(rms(ref) / rms(k) if rms(k) else 0, 2), flush=True)
    sf.write(str(SHARE), np.clip(k, -1, 1), sr)
rest = [(i, t) for i, t in enumerate(lines) if t != "Share."]
res = VT.pick_many([{"takes": takes[j["out"]], "text": t, "spoken": spoken[t], "emotion": "",
                     "out": WORK / f"pick{i}.wav"} for i, t in rest for j in [jobs[i]]], margin=0.12)
picked["Share."] = str(SHARE)
for (i, t), b in zip(rest, res):
    print(f"{t!r}: ok={b['ok']} extra={b['extra']} heard={b['heard']!r}", flush=True)
    if not b["ok"] or b["extra"]:
        sys.exit(f"line {t!r} is not clean; run again (new takes) or pick by hand in {WORK}")
    picked[t] = b["wav"]
def synth(text, voice, speed, lang="en-us", pron=None):
    a, sr = sf.read(picked[text], dtype="float32")             # narrate_scene gets the RAW lines ("Laiba"): the word cues match
    assert sr == tts.SR
    return tts._trim(a)
tts.synth_sentence = synth
for sid, ls in VARS.items():
    t = tts.narrate_scene(list(ls), OUT / f"{sid}.wav", "chatterbox", 1.0, gap=director.END_GAP)
    t["voice"] = "chatterbox (ref_voice.wav)"
    (OUT / f"{sid}.timing.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
    print(sid, t["duration"], "s", t.get("alignment"), flush=True)
