"""G1 voice tests, round 2 (2026-12-12, after the owner's review): every word in the pronunciation table (lines.PRON plus
tts.PRONUNCIATION: VMs, p99, 429, 401, 403, OAuth, 2.0, containerd, API, Laiba), Byte's new sheepish and confident
lines, a re-take of "Wait, what's a kernel?" (round 1 fell in pitch), and the outro on the end-slide rule (4 parts
joined with 0.55 s pauses). 3 Chatterbox takes per line; voice_takes.pick scores against the WRITTEN text.
Out: voice-tests/g2_*.wav (+ .takes.json).
Run one speaker at a time (one model load per run; takes already on disk are skipped, so a stopped run resumes):
  .venv/Scripts/python.exe docs/plans/wtd-devops-long/voice_tests2.py --who stick
  .venv/Scripts/python.exe docs/plans/wtd-devops-long/voice_tests2.py --who byte"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf
P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(P))
from exposit import voice_takes as VT, tts
import lines as LL

D = P / "voice-tests"
ST = "docs/plans/voice-samples/ref_voice.wav"
BY = "docs/plans/wtd-devops-long/voice-tests/ref_byte_am_puck.wav"
PRESET = {"mature": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7),
          "confident": dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8),
          "warm": dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75),
          "sheepish": dict(exaggeration=0.45, cfg_weight=0.5, temperature=0.75),
          "curious": dict(exaggeration=0.7, cfg_weight=0.3, temperature=0.9)}   # lower cfg, more variety: aim for a rise
LINES = [
 ("stick_vms", ST, "mature", "VMs virtualize hardware; containers share the kernel."),
 ("stick_containerd", ST, "mature", "Kubernetes uses runtimes like containerd under the hood, but images built with Docker still work."),
 ("stick_429", ST, "mature", "Too many requests too fast? The gateway answers with a 429."),
 ("stick_401", ST, "mature", "A 401, Unauthorized, means the request lacks valid credentials."),
 ("stick_403", ST, "mature", "A 403, Forbidden, means the server understood you, and refuses."),
 ("stick_oauth", ST, "mature", "You'll also hear two standards. OAuth 2.0 grants limited access. OpenID Connect adds identity on top of it."),
 ("stick_p99", ST, "mature", "Averages hide slow requests. p99 means 99 out of 100 requests are faster than this."),
 ("stick_api", ST, "mature", "An API gateway is more like a hotel front desk."),
 ("byte_sheepish", BY, "sheepish", "My interviewer asked me the difference between a container and a virtual machine... and I froze."),
 ("byte_kernel", BY, "curious", "Wait, what's a kernel?"),
 ("byte_p99", BY, "curious", "And what's p99?"),
 ("byte_quiz", BY, "confident", "Latency and throughput!"),
]
OUTRO = ["If you want tech to make sense to you,", "Like.", "Share.", "And subscribe to Tech with Laiba."]
for k, t in enumerate(OUTRO):
    LINES.append((f"outro_part{k + 1}", ST, "warm", t))

N = 3                                       # takes per line
WHO = sys.argv[sys.argv.index("--who") + 1] if "--who" in sys.argv else "all"
if WHO not in ("stick", "byte", "all"):
    sys.exit("usage: voice_tests2.py [--who stick|byte]")
BATCH = [ln for ln in LINES if WHO == "all" or (ln[1] == ST) == (WHO == "stick")]   # outro parts are Stick's


def ok(path: Path) -> bool:
    """A finished take: readable and not empty (a run stopped mid-write leaves a broken or empty file)."""
    try:
        return path.stat().st_size > 1000 and sf.info(str(path)).frames > 0
    except Exception:
        return False


TK = D / "takes"; TK.mkdir(parents=True, exist_ok=True)
todo, takes = [], {}
for name, ref, emo, text in BATCH:
    ps = [TK / f"g2_{name}_take{k}.wav" for k in range(N)]
    takes[name] = ps
    todo += [dict(text=tts.spoken(text, LL.PRON), out=str(t), ref=str(R / ref), **PRESET[emo]) for t in ps if not ok(t)]
print(f"--who {WHO}: {len(BATCH)} lines, {len(BATCH) * N - len(todo)} takes on disk, {len(todo)} to make", flush=True)
if todo:                                     # one worker process = one model load for the whole batch
    jf = TK / f"takes_jobs_{WHO}.json"
    jf.write_text(json.dumps(todo, indent=1), encoding="utf-8")
    py = R / ".venv-tts" / "Scripts" / "python.exe"
    r = subprocess.run([str(py), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
    if r.returncode:
        print(f"worker stopped (exit {r.returncode}); picking from the takes that exist; re-run to finish", flush=True)

# the picker, on whatever takes exist
for name, _ref, emo, text in BATCH:
    have = [str(t) for t in takes[name] if ok(t)]
    if not have:
        print(f"g2_{name}: no takes yet"); continue
    out = D / f"g2_{name}.wav"
    b = VT.pick(have, text, emo, out=out)
    print(f"{out.relative_to(R).as_posix()}  score {b['score']:.2f}  ({len(have)}/{N} takes)  heard: {b.get('heard')!r}")

# the outro, joined on the end-slide rule, once all 4 parts are picked
if WHO in ("stick", "all"):
    pp = [D / f"g2_outro_part{k + 1}.wav" for k in range(len(OUTRO))]
    if all(x.exists() for x in pp):
        parts, sr = [], 24000
        for x in pp:
            a, sr = sf.read(str(x), dtype="float32")
            parts += [a, np.zeros(int(LL.END_PAUSE * sr), dtype="float32")]
        sf.write(str(D / "g2_outro_end_slide.wav"), np.concatenate(parts[:-1]), sr)
        print("docs/plans/wtd-devops-long/voice-tests/g2_outro_end_slide.wav  (4 parts, 0.55 s pauses)")
