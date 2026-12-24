"""G2 narration of "How companies build AI agents". ONE Chatterbox take per line on ref_voice.wav. Every take gets the
tail trim (CTC end of the last scripted word + 0.12 s) and is transcribed again. A line is retaken ONCE only for a real
failure: a scripted word wrong or missing, or extra words left after the cut. If the retake fails too, the best take is
kept and flagged. Pitch never triggers a retake; flat yes/no questions are only listed for listening.
The outro end line is never recorded: end-yt.wav (approved) is copied whole.
Resumable: run the same command again. Changed lines are re-recorded, finished ones are skipped.
Run in the container from /app:
  /opt/venv/bin/python docs/plans/ai-agents-long/narrate.py            (--status, --redo ch8_04,ch1_02, --takes 3)
Out: audio/lines/<id>.wav, audio/takes/, audio/state/<id>.json, audio/report.md."""
from __future__ import annotations
import gc, hashlib, json, shutil, subprocess, sys
from pathlib import Path
import soundfile as sf

P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(P))
import lines as LL
from exposit import config as C, voice_takes as VT

A = P / "audio"
REF = R / "docs" / "plans" / "voice-samples" / "ref_voice.wav"
END = P / LL.END_AUDIO
PRESET = {"mature": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7),
          "confident": dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8),
          "warm": dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75),
          "curious": dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8)}
RETAKE_TEMP = 0.6
CUT_MARGIN = 0.12
EMPHASIS = 0.25                 # the "|" pause inside a line (s)


def units():
    out = []
    for cid, _t, _g, ls in LL.CHAPTERS:
        for k, ln in enumerate(ls, 1):
            emo, text = ln[0], ln[1]
            u = dict(uid=f"{cid}_{k:02d}", chapter=cid, emotion=emo, pause_at=None, end=text == LL.END_LINE)
            if u["end"]:
                u.update(text=LL.spoken(text), spoken="")
            elif "|" in text:
                left, right = (LL.tts_spoken(x.strip(), u["uid"]) for x in text.split("|"))
                u.update(text=LL.spoken(text), spoken=f"{left} {right}", pause_at=len(left))
            else:
                u.update(text=text, spoken=LL.tts_spoken(text, u["uid"]))
            out.append(u)
    return out


def fingerprint(u):
    return hashlib.sha1(f"{u['text']}|{u['spoken']}|{u['emotion']}|{u['pause_at']}".encode()).hexdigest()[:12]


def state(u):
    f = A / "state" / f"{u['uid']}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save(u, st):
    (A / "state").mkdir(parents=True, exist_ok=True)
    (A / "state" / f"{u['uid']}.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def line_wav(u):
    return A / "lines" / f"{u['uid']}.wav"


def done(u):
    st = state(u)
    return st.get("status") in ("done", "kept", "approved") and st.get("fp") == fingerprint(u) and line_wav(u).exists()


def takes(u):
    return sorted((A / "takes").glob(f"{u['uid']}_t?.wav"))


def generate(todo, retake):
    """One Chatterbox process, one model load, for all lines of this round."""
    jobs = []
    for u, path in todo:
        j = dict(text=u["spoken"], out=str(path), ref=str(REF), **PRESET[u["emotion"]])
        if retake:
            j["temperature"] = RETAKE_TEMP
        if u["pause_at"]:
            j.update(pause_before=["", EMPHASIS], pause_at=u["pause_at"])
        jobs.append(j)
    jf = A / "takes" / "jobs_current.json"
    jf.write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    from exposit.heavy import heavy
    with heavy("chatterbox narration"):
        r = subprocess.run([str(C.tts_python()), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
    if r.returncode:
        sys.exit(f"Chatterbox stopped (exit {r.returncode}); run the same command again to continue")


def check(best):
    """Why this trimmed take is a real failure, or ''."""
    if best["rejected"]:
        return f"scripted word wrong or missing (heard {best['heard']!r})"
    if best["extra"]:
        return f"{best['extra']} extra word(s) after the cut (heard {best['heard']!r})"
    return ""


def record(chapter, us, n=1):
    open_ = [u for u in us if not done(u)]
    print(f"\n=== {chapter}: {len(us)} lines, {len(us) - len(open_)} done, {len(open_)} to record ===", flush=True)
    for u in open_:
        if state(u).get("fp") not in (None, fingerprint(u)):          # the script changed: drop the old takes
            for f in takes(u):
                f.unlink()
    (A / "takes").mkdir(parents=True, exist_ok=True)
    (A / "lines").mkdir(parents=True, exist_ok=True)
    for rnd in (0, 1):
        if not open_:
            break
        for u in open_:
            save(u, {"fp": fingerprint(u), "status": "open"})
        want = n if rnd == 0 else 2                      # round 0: n takes per line; the retake only if there was just one
        todo = [(u, A / "takes" / f"{u['uid']}_t{k}.wav") for u in open_
                for k in range(len(takes(u)), want if rnd == 0 or n == 1 else 0)]
        if todo:
            print(f"-- {'take' if rnd == 0 else 'retake'}: {len(todo)} line(s)", flush=True)
            generate(todo, rnd > 0)
        res = VT.pick_many([{"takes": [str(t) for t in takes(u)], "text": u["text"], "spoken": u["spoken"],
                             "emotion": u["emotion"], "out": line_wav(u)} for u in open_], margin=CUT_MARGIN)
        from exposit import align                      # free whisper before the next Chatterbox round (memory)
        align._model = None; gc.collect()
        failed = []
        for u, b in zip(open_, res):
            why = check(b)
            status = "done" if not why else ("kept" if rnd == 1 else "open")
            if status == "kept":
                a, sr = sf.read(b["wav"], dtype="float32"); sf.write(str(line_wav(u)), a, sr)
            if status == "open":
                failed.append(u)
            save(u, dict(fp=fingerprint(u), status=status, takes=b["n"], score=b["score"], heard=b["heard"],
                         rise_st=b["rise_st"], cut=b.get("cut"), duration_raw=b.get("duration_raw"),
                         end_source=b.get("end_source"), why=why, text=u["text"]))
            print(f"   {u['uid']:9} {status:5} take {b['n']}  heard {b['heard']!r}" + (f"  <- {why}" if why else ""), flush=True)
        open_ = failed


def report(us):
    rows = ["# ai-agents-long: narration report (G2)", "",
            "`kept` = the retake failed too; best take kept, listen to it. `approved` = end-yt.wav used whole.", "",
            "| line | status | takes | heard after trimming | note |", "|---|---|---|---|---|"]
    listen, missing = [], []
    for u in us:
        st = state(u)
        if not done(u):
            missing.append(u["uid"]); rows.append(f"| {u['uid']} | not recorded | | | |"); continue
        note = st.get("why") or ""
        if st.get("end_source") not in (None, "ctc"):
            note += f" tail cut used {st['end_source']} word ends, not CTC"
        if u["emotion"] == "curious" and not VT.is_wh_question(u["text"]) and (st.get("rise_st") or 0) < 2.0:
            note += f" yes/no question may sound flat (rise {st.get('rise_st')} st)"
        if note:
            listen.append(u["uid"])
        rows.append(f"| {u['uid']} | {st['status']} | {st.get('takes', '')} | {st.get('heard', '')} | {note.strip()} |")
    rows += ["", f"Not recorded: {', '.join(missing) or 'none'}. Listen to: {', '.join(listen) or 'none'}."]
    A.mkdir(parents=True, exist_ok=True)
    (A / "report.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return listen, missing


if __name__ == "__main__":
    us = units()
    if "--status" in sys.argv:
        print(f"{sum(done(u) for u in us)} of {len(us)} lines done; end line: {[u['uid'] for u in us if u['end']]}")
        sys.exit()
    from exposit import align_ctc
    miss = [str(p.relative_to(R)) for p in (REF, END) if not p.exists()]
    if miss:
        sys.exit("Missing: " + ", ".join(miss))
    if not align_ctc.available():
        sys.exit(f"CTC aligner weights missing under {align_ctc.TORCH_HOME}: the tail trim would clip word endings")
    redo = set(sys.argv[sys.argv.index("--redo") + 1].split(",")) if "--redo" in sys.argv else set()
    n = int(sys.argv[sys.argv.index("--takes") + 1]) if "--takes" in sys.argv else 1
    for u in us:
        if u["uid"] in redo:
            for f in takes(u):
                f.unlink()
            (A / "state" / f"{u['uid']}.json").unlink(missing_ok=True)
    for u in us:
        if u["end"]:
            line_wav(u).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(END, line_wav(u))
            save(u, {"fp": fingerprint(u), "status": "approved", "text": u["text"]})
    for cid, *_ in LL.CHAPTERS:
        record(cid, [u for u in us if u["chapter"] == cid and not u["end"]], n)
        report(us)
    listen, missing = report(us)
    print(f"\nNarration {'complete' if not missing else 'INCOMPLETE'}. Listen to: {', '.join(listen) or 'none'}. "
          f"Report: docs/plans/ai-agents-long/audio/report.md")
