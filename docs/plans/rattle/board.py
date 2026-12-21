"""Board for the Rattle short (claude-orange-dark, 9:16): 7 dev_scene kinds rt_* (exposit/render/rattle.py).
Every visual action is a BEAT anchored to a measured word: {"word", "offset", "occurrence"}; the land time is the word's
start + offset and must fall 0.10 s before .. 0.05 s after the word (sync_check.py). Sound effects use the same beats.
Writes board.json. Run narrate.py first."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))

script = json.loads((H / "script.json").read_text(encoding="utf-8"))
TIT = "claude-orange-dark"
LEAD, GAP = 0.12, 0.12
engine_norm = lambda x: "".join(ch for ch in x.lower() if ch.isalnum())
b = lambda word, off=-0.05, occ=1: {"word": word, "offset": off, "occurrence": occ}

# name -> beat, and the sound it triggers (None: silent)
S = {
 "s1": dict(kind="rt_hook", pad_start=0.06, pad_end=0.6, tout="zoom", focus_out=[540, 900],
            beats=dict(anth=b("Anthropic", 0.0), shrink=b("own"), win=b("programming"), slam=b("Rattle."), sub=b("Rattle.", 0.04)),
            sfx=dict(anth="bass_hit", shrink="whoosh_soft", win="type", slam="thud", sub="shimmer"),
            extra_sfx=[("slam", 0.0, "glitch"), ("slam", 0.0, "bass_hit"), ("slam", 0.0, "music_hit"), ("anth", 0.0, "stamp"), ("anth", 0.0, "glitch")],
            lead_sfx=[("slam", 0.9, "riser_short")], slams=[("anth", 12), ("slam", 18)],
            push=[("win", 0.0, 560, 880, 1.05, 1.1), ("slam", -0.25, 540, 900, 1.07, 1.2)],
            objective="Anthropic tag, a code window types a first program; 'RATTLE' slams in with a thud, chromatic glitch and shockwave; subtitle 'a new language from Anthropic'"),
 "s2": dict(kind="rt_problem", pad_end=0.34, tout="whip",
            beats=dict(who=b("who"), checks=b("checks"), it=b("it"), meter=b("Reading"), race=b("all", 0.0), scale=b("scale.")),
            sfx=dict(who="stamp", checks="pop", it="pop", meter="soft", race="ticks", scale="buzz"),
            extra_sfx=[("scale", 0.0, "thud"), ("who", 0.0, "bass_hit")], slams=[("who", 9), ("scale", 14)],
            push=[("who", -0.2, 540, 1000, 1.06, 1.4)],
            objective="A flood of code lines pours down and buries a tiny reviewer; a 'who checks it?' card slams in; a hand-review meter is overrun: DOESN'T SCALE"),
 "s3": dict(kind="rt_contract", pad_end=0.34, tout="push", focus_out=[540, 900],
            beats=dict(code=b("Here's", 0.0), rust=b("Rust."), contract=b("contract:"), what0=b("what"), it0=b("it", -0.05, 2), needs=b("needs,"),
                       what1=b("what", -0.05, 2), it1=b("it", -0.05, 3), promises=b("promises."),
                       proof=b("proof", 0.0), checker=b("checker"), verify=b("verifies"), mir=b("promise."), down=b("down"),
                       to=b("to"), the=b("the", -0.05, 2), x86=b("x"), machine=b("machine"), code2=b("code", -0.05, 2),
                       cpu=b("processor"), runs=b("runs.")),
            sfx=dict(code="type", rust="soft", contract="highlight", what0="pop", needs="highlight", what1="pop", promises="highlight",
                     proof="whoosh_soft", checker="soft", verify="ding", mir="ding", x86="ding", cpu="chime", runs="shimmer"),
            extra_sfx=[("needs", 0.0, "music_hit"), ("cpu", 0.0, "music_hit"), ("down", 0.0, "whoosh_soft"), ("runs", 0.0, "bass_hit")],
            slams=[("proof", 6), ("cpu", 8)],
            push=[("code", 0.0, 540, 760, 1.07, 2.6), ("needs", -0.3, 540, 800, 1.05, 1.3), ("down", -0.2, 540, 1050, 1.06, 2.4)],
            objective="Vec::at card typed in (Rust-like); requires highlighted on 'needs', ensures on 'promises'; the card shrinks and the proof chain draws on: Rattle source (trusted, not proved, amber) -> MIR -> x86 machine code -> CPU, a green check travels down; AnTT proof checker chip; footnote on the x86/Linux model"),
 "s4": dict(kind="rt_ai", pad_end=0.34, tout="whip",
            beats=dict(built=b("built"), ai=b("AI"), writes=b("writes"), most=b("most"), ships=b("ships"), skill0=b("skills,"), skill1=b("skills,", 0.05),
                       help=b("help"), code=b("code", -0.05, 2), proof=b("proofs.")),
            sfx=dict(built="soft", ai="pop", writes="whoosh_soft", most="soft", ships="soft", skill0="pop", skill1="pop", help="soft", code="type", proof="ding"),
            push=[("built", 0.0, 540, 620, 1.05, 1.2), ("skill0", -0.3, 540, 1000, 1.05, 1.5)],
            objective="An AI chip pours code cards; two Agent Skills cards (rattle, antt) connect to it; it helps write code and proof (proof gets a check)"),
 "s5": dict(kind="rt_speed", pad_end=0.34, tout="zoom", focus_out=[540, 1050],
            beats=dict(edit=b("rebuild"), watch=b("your"), run=b("code", 0.0), goal=b("under"), tenth=b("tenth")),
            sfx=dict(edit="pop", watch="whoosh_soft", run="ticks", goal="soft", tenth="clunk"),
            extra_sfx=[("tenth", 0.05, "ding"), ("tenth", 0.0, "shimmer"), ("watch", 0.0, "ticks")], slams=[("tenth", 7)],
            push=[("watch", -0.1, 540, 1050, 1.07, 1.5)],
            objective="edit -> binary, a stopwatch hand races then snaps to 0.1 s; 'goal: <100 ms (incremental)' tag"),
 "s6": dict(kind="rt_catch", pad_end=0.4, tout="push",
            beats=dict(catch=b("catch:"), st0=b("research"), st1=b("maintained,"), st2=b("audited,"), st3=b("x"), st4=b("production.")),
            sfx=dict(catch="thud", st0="stamp", st1="stamp", st2="stamp", st3="stamp", st4="stamp"),
            extra_sfx=[(n, 0.0, "thud") for n in ("st0", "st1", "st2", "st3", "st4")] + [("st0", 0.0, "music_hit"), ("st2", 0.0, "music_hit"), ("st4", 0.0, "music_hit")],
            slams=[("st0", 12), ("st1", 12), ("st2", 14), ("st3", 12), ("st4", 18)],
            push=[("st2", -0.3, 540, 1000, 1.04, 1.5)],
            objective="THE CATCH, five stamps land one by one: RESEARCH PREVIEW, NOT MAINTAINED, NOT AUDITED, x86 LINUX ONLY, NOT FOR PRODUCTION"),
 "s7": dict(kind="rt_question", pad_end=0.5,
            beats=dict(card=b("AI-written"), seal=b("proof?"), yes=b("Yes"), no=b("no?")),
            sfx=dict(card="pop", seal="ding", yes="pop", no="pop"),
            extra_sfx=[("seal", 0.0, "chime"), ("seal", 0.0, "shimmer"), ("seal", 0.0, "music_hit")], slams=[("seal", 10)],
            push=[("card", 0.0, 540, 760, 1.05, 1.2), ("seal", -0.3, 600, 880, 1.05, 1.2)],
            objective="An 'AI-written code' card gets a PROVED seal on 'proof?'; YES / NO buttons"),
}

SCORE = {"s1": [("anth", "thin"), ("slam", "swell")], "s2": [("who", "dark")], "s3": [("code", "build")], "s4": [("ai", "pulse")],
         "s6": [("catch", "dark")], "s7": [("card", "resolve")]}
scenes = []
for s in script["scenes"]:
    d = dict(S[s["id"]])
    beats = d.pop("beats"); sfx = d.pop("sfx"); extra = d.pop("extra_sfx", []); push = d.pop("push", []); lead = d.pop("lead_sfx", []); slams = d.pop("slams", [])
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut", "theme": TIT,
          "no_fade": True, "pad_start": 0.0, "pad_end": 0.12, "sentence_gap": GAP, "tier": "hypothesis", "recipes": [],
          "reason": "Rattle: contracts + proofs, a research preview."}
    sp.update(d)
    sp["beats"] = beats
    cues = [{"at": beats[n], "action": a} for n, a in sfx.items() if a]
    for n, off, a in extra:
        cues.append({"at": dict(beats[n], offset=beats[n]["offset"] + off), "action": a})
    for n, name in SCORE.get(s["id"], []):                          # music section changes (mood "suspense"), on the same beats
        cues.append({"at": dict(beats[n], offset=beats[n]["offset"] + (0.0)), "action": "score:sec:" + name})
    for n, ld, a in lead:                                           # a riser that ENDS on the beat: starts `ld` s before it
        cues.append({"at": dict(beats[n], offset=beats[n]["offset"] - ld), "action": a, "lead": ld})
    sp["cues"] = cues
    sp["slams"] = [{"beat": n, "amp": amp} for n, amp in slams]
    sp["push"] = [{"at": dict(beats[n], offset=beats[n]["offset"] + off), "x": x, "y": y, "z": z, "hold": h} for n, off, x, y, z, h in push]
    scenes.append(sp)

for prev, sp in zip(scenes, scenes[1:]):                       # J-cuts: the voice leads the picture by 0.12 s
    sp["audio_lead"] = LEAD
    prev["pad_end"] = max(float(prev["pad_end"]), LEAD + 0.22)
    # the voice starts LEAD s before the picture's clock, so every visual/sound land moves LEAD s earlier on the scene clock:
    # the word is then heard exactly where the picture lands (found by the decoded-export sync check, 2026-12-21)
    own = {id(v) for v in sp["beats"].values()}
    for v in sp["beats"].values():
        v["offset"] = round(v["offset"] - LEAD, 3)
    for q in sp["cues"]:
        if "word" in q["at"] and id(q["at"]) not in own:
            q["at"]["offset"] = round(q["at"]["offset"] - LEAD, 3)
    for q in sp["push"]:
        q["at"]["offset"] = round(q["at"]["offset"] - LEAD, 3)
TM = {s["id"]: json.loads((H / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8")) for s in script["scenes"]}
for sp in scenes[1:]:                                           # nothing may land before the picture has started: lead-in padding
    first = min(float(sp["pad_start"]) + next(w["s"] for w in TM[sp["id"]]["words"] if engine_norm(w["w"]) == engine_norm(v["word"])) + v["offset"]
                for v in sp["beats"].values())
    if first < 0.25:
        sp["pad_start"] = round(float(sp["pad_start"]) + (0.25 - first) + 0.004, 2)
        print(sp["id"], "pad_start ->", sp["pad_start"])
for sp in scenes:                                               # a whoosh on every outgoing transition (structure: fixed time, exempt in the sync check)
    if sp.get("tout"):
        dur = float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])
        sp["cues"].append({"at": {"t": round(dur - 0.36, 3), "struct": "outgoing transition (0.36 s)"}, "action": "transition"})
(H / "board.json").write_text(json.dumps({"scenes": scenes}, indent=1), encoding="utf-8")
print(len(scenes), "scenes:", {s["id"]: s["kind"] for s in scenes})
