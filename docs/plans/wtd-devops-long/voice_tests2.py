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
RETAKE = "--retake" in sys.argv              # 3 NEW takes (take3..take5) for the lines where every take failed
if WHO not in ("stick", "byte", "all"):
    sys.exit("usage: voice_tests2.py [--who stick|byte] [--retake]")
BATCH = [ln for ln in LINES if WHO == "all" or (ln[1] == ST) == (WHO == "stick")]   # outro parts are Stick's
TK = D / "takes"; TK.mkdir(parents=True, exist_ok=True)


def ok(path: Path) -> bool:
    """A finished take: readable and not empty (a run stopped mid-write leaves a broken or empty file)."""
    try:
        return path.stat().st_size > 1000 and sf.info(str(path)).frames > 0
    except Exception:
        return False


def generate(wanted):
    """wanted: [(name, take index)]. Skips takes on disk; one worker process (one model load) makes the rest."""
    by = {n: (ref, emo, text) for n, ref, emo, text in LINES}
    todo = [dict(text=tts.spoken(by[n][2], LL.PRON), out=str(TK / f"g2_{n}_take{k}.wav"), ref=str(R / by[n][0]), **PRESET[by[n][1]])
            for n, k in wanted if not ok(TK / f"g2_{n}_take{k}.wav")]
    print(f"{len(wanted)} takes wanted, {len(wanted) - len(todo)} on disk, {len(todo)} to make", flush=True)
    if todo:
        jf = TK / f"takes_jobs_{WHO}{'_retake' if RETAKE else ''}.json"
        jf.write_text(json.dumps(todo, indent=1), encoding="utf-8")
        py = R / ".venv-tts" / "Scripts" / "python.exe"
        r = subprocess.run([str(py), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
        if r.returncode:
            print(f"worker stopped (exit {r.returncode}); the picker uses the takes that exist; re-run to finish", flush=True)


def pick_lines(names):
    """Trim the tail of every take (one aligner load for all), score, and pick. Returns {name: best}."""
    by = {n: (ref, emo, text) for n, ref, emo, text in LINES}
    lines, keep = [], []
    for n in names:
        have = sorted(str(t) for t in TK.glob(f"g2_{n}_take?.wav") if ok(t))
        if not have:
            print(f"g2_{n}: no takes yet"); continue
        lines.append({"takes": have, "text": by[n][2], "emotion": by[n][1], "out": D / f"g2_{n}.wav",
                      "spoken": tts.spoken(by[n][2], LL.PRON)})
        keep.append(n)
    return dict(zip(keep, VT.pick_many(lines))) if lines else {}


def report(picks):
    print("\nline | path | score | what the aligner heard AFTER trimming")
    for n, b in picks.items():
        path = f"docs/plans/wtd-devops-long/voice-tests/g2_{n}.wav" if b["ok"] else "(none: all takes failed)"
        print(f"{n} | {path} | {b['score']:.2f} | {b['heard']!r}  [cut {b.get('cut')}s of {b.get('duration_raw')}s; was {b.get('raw_heard')!r}]")


names = [ln[0] for ln in BATCH]
generate([(n, k) for n in names for k in range(N)])
picks = pick_lines(names)
failed = [n for n, b in picks.items() if not b["ok"]]
if failed and RETAKE:
    print("every take failed for:", failed, "-> 3 new takes each (take3..take5), then picking from all six", flush=True)
    generate([(n, k) for n in failed for k in range(N, 2 * N)])
    picks.update(pick_lines(failed))
    failed = [n for n in failed if not picks[n]["ok"]]
report(picks)
if failed:
    print(f"\nSTILL FAILING (no pick): {failed}")
    if not RETAKE:
        print(f"3 new takes each: .\\.venv\\Scripts\\python.exe docs\\plans\\wtd-devops-long\\voice_tests2.py --who {WHO} --retake")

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
