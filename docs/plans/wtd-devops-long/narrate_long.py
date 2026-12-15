"""D: narration of "6 DevOps & System Design Differences" (long-form). ONE Chatterbox take per line; every take gets the
tail trim (voice_takes.trim_takes: cut 0.15 s after the last expected word, 30 ms fade); only a line that FAILS is
re-taken (max 2 retakes, then the best take is kept and flagged). A line fails when, after trimming:
  - a scripted word is wrong or missing, or
  - it is a curious YES/NO question (ends with "?", not what/why/how/which/who...) whose pitch does not rise (< 2 semitones).
The cut point is the end of the FIRST complete in-order match of the script in the transcript (voice_takes.first_full_match);
anything after it is junk even if it repeats a script word. The take is hard-cut at the aligner's end of that word +
CUT_MARGIN (0.12 s) with a 30 ms fade, then the cut file is transcribed again: a line is done only if that transcript
matches the script with zero extra and zero missing words; otherwise it stays open (one retake). Max 1 retake per line, at temperature RETAKE_TEMP (0.6).
Resumable: a line whose state file says done (and whose text/emotion/speaker are unchanged) is skipped, so after a script
fix only the changed lines are re-recorded. Split by chapter; chapters run in order. "What's the difference?" is ONE take
(id Q), reused in every chapter. The outro's "Like. | Share. | And subscribe..." is recorded in parts and joined with 0.55 s.

Run all chapters (one PowerShell window, from the studio folder):
  .\\.venv\\Scripts\\python.exe docs\\plans\\wtd-devops-long\\narrate_long.py
Options: --reapply (re-cut and re-check every recorded line with the current rules, no recording)   --chapters cold,ch1   --redo ch2_07,Q   (force re-record)   --status (what is done, no model load)

Out (docs/plans/wtd-devops-long/audio/, not committed: *.wav is ignored): lines/<id>.wav (the kept take, trimmed),
takes/ (raw) and takes/trim/, state/<id>.json, report.md (committed: every line, its attempts, what the aligner heard
after trimming, flags). Memory: one heavy step at a time: Chatterbox runs in its own process and exits before whisper
and the aligner load."""
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf

P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(P))
import lines as LL

A = P / "audio"
STICK_REF = R / "docs" / "plans" / "voice-samples" / "ref_voice.wav"
BYTE_REF = P / "voice-tests" / "ref_byte_am_puck.wav"          # approved at G1 (Kokoro am_puck reference)
# Chatterbox settings per emotion (the G1-approved presets). Retakes of a flat question use RETAKE_Q (more variety).
PRESET = {"mature": dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7),
          "confident": dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8),
          "warm": dict(exaggeration=0.55, cfg_weight=0.45, temperature=0.75),
          "sheepish": dict(exaggeration=0.45, cfg_weight=0.5, temperature=0.75),
          "curious": dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8)}
RETAKE_TEMP = 0.6           # every retake runs cooler
RETAKE_Q = dict(exaggeration=0.7, cfg_weight=0.3, temperature=RETAKE_TEMP)
CUT_MARGIN = 0.12          # hard cut after the aligner's end of the last scripted word (s); 30 ms fade
EMPHASIS = 0.25            # the "|" pause inside a line (s)
MIN_RISE = 2.0             # a curious question must rise at least this much (semitones)
MAX_RETAKES = 1


def units():
    """Every recordable unit, in script order: {uid, chapter, speaker, emotion, text, spoken, pause_at, line, part}.
    A line with two or more "|" (the outro's end-slide rule) is recorded in parts and joined with 0.55 s pauses; a line
    with one "|" is ONE take with an emphasis pause at that spot."""
    out, seen_q = [], False
    for cid, _t, _g, ls in LL.CHAPTERS:
        for k, ln in enumerate(ls, 1):
            spk, emo, text = ln[0], ln[1], ln[2]
            lid = "Q" if text == LL.Q else f"{cid}_{k:02d}"
            base = dict(chapter=cid, speaker=spk, emotion=emo, line=lid)
            if lid == "Q":
                if seen_q:
                    continue
                seen_q = True
            if text.count("|") >= 2:
                for pi, part in enumerate(x.strip() for x in text.split("|")):
                    out.append(dict(base, uid=f"{lid}_p{pi + 1}", text=part, spoken=LL.tts_spoken(part), pause_at=None, part=pi + 1))
            elif "|" in text:
                left, right = (x.strip() for x in text.split("|"))
                ls_, rs_ = LL.tts_spoken(left), LL.tts_spoken(right)
                out.append(dict(base, uid=lid, text=f"{left} {right}", spoken=f"{ls_} {rs_}", pause_at=len(ls_), part=None))
            else:
                out.append(dict(base, uid=lid, text=text, spoken=LL.tts_spoken(text), pause_at=None, part=None))
    return out


def fingerprint(u):
    return hashlib.sha1(f"{u['text']}|{u['emotion']}|{u['speaker']}|{u['pause_at']}".encode()).hexdigest()[:12]


def state_path(u):
    return A / "state" / f"{u['uid']}.json"


def load_state(u):
    f = state_path(u)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def is_done(u):
    st = load_state(u)
    return st.get("status") in ("done", "kept") and st.get("fp") == fingerprint(u) and (A / "lines" / f"{u['uid']}.wav").exists()


def needs_retake(b: dict, u: dict) -> str:
    """Why this (trimmed, scored) take fails, or '' when it is good."""
    if b["rejected"]:
        return f"scripted word wrong or missing (heard {b['heard']!r})"
    from exposit import voice_takes as VT
    if b["extra"]:                                       # after the cut, the transcript must match the script exactly
        return f"{b['extra']} extra word(s) after the cut (heard {b['heard']!r})"
    if u["emotion"] == "curious" and u["text"].rstrip().endswith("?") and not VT.is_wh_question(u["text"]) and (b["rise_st"] is None or b["rise_st"] < MIN_RISE):
        return f"question does not rise (rise {b['rise_st']} st)"
    return ""


def generate(todo):
    """todo: [(unit, take path)]. One Chatterbox process, one model load, for all of them."""
    jobs = []
    for u, path, retake in todo:
        ref = STICK_REF if u["speaker"] == "T" else BYTE_REF
        pr = dict(RETAKE_Q if (retake and u["emotion"] == "curious") else PRESET[u["emotion"]])
        if retake:
            pr["temperature"] = RETAKE_TEMP
        j = dict(text=u["spoken"], out=str(path), ref=str(ref), **pr)
        if u["pause_at"]:
            j.update(pause_before=["", EMPHASIS], pause_at=u["pause_at"])
        jobs.append(j)
    (A / "takes").mkdir(parents=True, exist_ok=True)
    jf = A / "takes" / "jobs_current.json"
    jf.write_text(json.dumps(jobs, indent=1), encoding="utf-8")
    from exposit import config as C
    from exposit.heavy import heavy
    with heavy("chatterbox narration"):
        r = subprocess.run([str(C.tts_python()), str(R / "exposit" / "tts_chatterbox_worker.py"), str(jf)])
    if r.returncode:
        print(f"!! Chatterbox stopped (exit {r.returncode}); run the same command again to continue", flush=True)
        sys.exit(r.returncode)


def take_files(u):
    return sorted((A / "takes").glob(f"{u['uid']}_t?.wav"))


def record_chapter(cid, us, force):
    from exposit import voice_takes as VT
    for u in us:                                           # the script changed since this line was recorded: start over
        if load_state(u) and load_state(u).get("fp") != fingerprint(u):
            force[u["uid"]] = True
    pend = [u for u in us if force.get(u["uid"]) or not is_done(u)]
    print(f"\n=== {cid}: {len(us)} units, {len(us) - len(pend)} done, {len(pend)} to record ===", flush=True)
    for u in pend:
        if force.get(u["uid"]):
            for f in take_files(u):
                f.unlink()
            state_path(u).unlink(missing_ok=True)
    open_ = list(pend)
    for rnd in range(MAX_RETAKES + 1):
        if not open_:
            break
        todo = []
        for u in open_:
            n = len(take_files(u))
            if n <= rnd:                                   # a stopped run may already hold this round's take
                todo.append((u, A / "takes" / f"{u['uid']}_t{n}.wav", rnd > 0))
        if todo:
            print(f"-- {'take' if rnd == 0 else 'retake ' + str(rnd)}: {len(todo)} line(s)", flush=True)
            generate(todo)
        (A / "lines").mkdir(parents=True, exist_ok=True)
        res = VT.pick_many([{"takes": [str(t) for t in take_files(u)], "text": u["text"], "spoken": u["spoken"],
                             "emotion": u["emotion"], "out": A / "lines" / f"{u['uid']}.wav"} for u in open_], margin=CUT_MARGIN)
        from exposit import align                          # free whisper before the next Chatterbox round (memory)
        import gc; align._model = None; gc.collect()
        nxt = []
        for u, b in zip(open_, res):
            why = needs_retake(b, u)
            st = dict(fp=fingerprint(u), takes=b["n"], score=b["score"], heard=b["heard"], raw_heard=b.get("raw_heard"),
                      rise_st=b["rise_st"], cut=b.get("cut"), duration_raw=b.get("duration_raw"), why=why, text=u["text"])
            if not why:
                st["status"] = "done"
            elif rnd == MAX_RETAKES:                       # out of retakes: keep the best, flag it
                st["status"] = "kept"
                out = A / "lines" / f"{u['uid']}.wav"
                a, sr = sf.read(b["wav"], dtype="float32"); sf.write(str(out), a, sr)
            else:
                st["status"] = "open"; nxt.append(u)
            state_path(u).parent.mkdir(parents=True, exist_ok=True)
            state_path(u).write_text(json.dumps(st, indent=1), encoding="utf-8")
            print(f"   {u['uid']:12} {st['status']:5} take {b['n']}  score {b['score']:6.2f}  heard {b['heard']!r}" + (f"  <- {why}" if why else ""), flush=True)
        open_ = nxt


def reapply(us, only_open=False):
    """Apply the current rules to lines already recorded, WITHOUT recording: re-trim and re-pick their existing takes
    (hard cut at CUT_MARGIN) and mark them done when no scripted word is wrong or missing. Chatterbox is not loaded."""
    from exposit import voice_takes as VT
    statuses = ("open",) if only_open else ("done", "kept", "open")
    todo = [u for u in us if load_state(u).get("status") in statuses and load_state(u).get("fp") == fingerprint(u) and take_files(u)]
    print(f"reapply: {len(todo)} line(s): {', '.join(u['uid'] for u in todo)}", flush=True)
    if not todo:
        return
    res = VT.pick_many([{"takes": [str(t) for t in take_files(u)], "text": u["text"], "spoken": u["spoken"], "emotion": u["emotion"],
                         "out": A / "lines" / f"{u['uid']}.wav"} for u in todo], margin=CUT_MARGIN)
    for u, b in zip(todo, res):
        why = needs_retake(b, u) if b["ok"] else f"scripted word wrong or missing (heard {b['heard']!r})"
        st = dict(load_state(u), takes=b["n"], score=b["score"], heard=b["heard"], raw_heard=b.get("raw_heard"), rise_st=b["rise_st"],
                  cut=b.get("cut"), duration_raw=b.get("duration_raw"), why=why, status="done" if not why else ("kept" if why.startswith("question does not rise") else "open"))
        if not b["ok"] and b.get("raw"):                     # a scripted word is missing in every cut: keep the UNCUT take, retake it
            a_, sr_ = sf.read(b["raw"], dtype="float32"); sf.write(str(A / "lines" / f"{u['uid']}.wav"), a_, sr_)
        state_path(u).write_text(json.dumps(st, indent=1), encoding="utf-8")
        print(f"   {u['uid']:8} {st['status']:5} heard {b['heard']!r}" + (f"  <- {why}" if why else ""), flush=True)


def join_parts():
    """Lines recorded in parts (the outro's end-slide rule): join with 0.55 s pauses into lines/<line>.wav."""
    by = {}
    for u in units():
        if u["part"]:
            by.setdefault(u["line"], []).append(u)
    for lid, us in by.items():
        fs = [A / "lines" / f"{u['uid']}.wav" for u in us]
        if not all(f.exists() for f in fs):
            continue
        parts, sr = [], 24000
        for f in fs:
            a, sr = sf.read(str(f), dtype="float32")
            parts += [a, np.zeros(int(LL.END_PAUSE * sr), dtype="float32")]
        sf.write(str(A / "lines" / f"{lid}.wav"), np.concatenate(parts[:-1]), sr)


def report():
    rows = ["# wtd-devops-long: narration report (D)", "",
            "One take per line, tail-trimmed; retakes only for failures (max 1). `kept` = out of retakes, best take kept (check it).", "",
            "| unit | status | takes | score | rise st | heard after trimming | why it was retaken / flagged |", "|---|---|---|---|---|---|---|"]
    flagged, total, retaken = [], 0, 0
    for u in units():
        st = load_state(u)
        if not st:
            rows.append(f"| {u['uid']} | not recorded | | | | | |"); continue
        total += 1; retaken += st.get("takes", 1) > 1
        if st.get("status") != "done":
            flagged.append(u["uid"])
        rows.append(f"| {u['uid']} | {st.get('status')} | {st.get('takes')} | {st.get('score')} | {st.get('rise_st')} | {st.get('heard')} | {st.get('why') or ''} |")
    rows += ["", f"{total} units recorded, {retaken} needed a retake, {len(flagged)} flagged: {', '.join(flagged) or 'none'}."]
    (A).mkdir(parents=True, exist_ok=True)
    (A / "report.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return flagged


if __name__ == "__main__":
    arg = lambda k: sys.argv[sys.argv.index(k) + 1].split(",") if k in sys.argv else None
    only, redo = arg("--chapters"), set(arg("--redo") or [])
    us = units()
    if "--status" in sys.argv:
        for u in us:
            print(f"{u['uid']:12} {'done' if is_done(u) else 'TO RECORD'}")
        sys.exit()
    if "--reapply" in sys.argv:
        reapply(us, only_open="open" in sys.argv[sys.argv.index("--reapply") + 1:][:1]); join_parts(); report(); sys.exit()
    if "--status" not in sys.argv and "--reapply" not in sys.argv:       # recording needs both reference voices (git-ignored *.wav)
        miss = [str(r.relative_to(R)) for r in (STICK_REF, BYTE_REF) if not r.exists()]
        if miss:
            sys.exit("Missing reference voice(s): " + ", ".join(miss) + ". Copy from the laptop with scp (see docs/DOCKER.md).")
    force = {u["uid"]: True for u in us if u["uid"] in redo or u["line"] in redo}
    for cid, _t, _g, _l in LL.CHAPTERS:
        if only and cid not in only:
            continue
        cu = [u for u in us if u["chapter"] == cid and not (u["line"] == "Q" and cid != "cold")]
        record_chapter(cid, cu, force)
        join_parts()
        report()
    flagged = report()
    print(f"\nNarration {'complete' if not flagged else 'complete, flagged: ' + ', '.join(flagged)}. Report: docs/plans/wtd-devops-long/audio/report.md")
