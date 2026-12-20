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
b = lambda word, off=-0.05, occ=1: {"word": word, "offset": off, "occurrence": occ}

# name -> beat, and the sound it triggers (None: silent)
S = {
 "s1": dict(kind="rt_hook", pad_start=0.06, pad_end=0.6, tout="zoom", focus_out=[540, 900],
            beats=dict(kick=b("Anthropic", 0.0), win=b("programming"), slam=b("Rattle."), sub=b("Rattle.", 0.04)),
            sfx=dict(kick="whoosh_soft", win="type", slam="thud", sub="soft"),
            extra_sfx=[("slam", 0.0, "glitch")],
            push=[("win", 0.0, 560, 880, 1.05, 1.1), ("slam", -0.25, 540, 900, 1.07, 1.2)],
            objective="Anthropic tag, a code window types a first program; 'RATTLE' slams in with a thud, chromatic glitch and shockwave; subtitle 'a new language from Anthropic'"),
 "s2": dict(kind="rt_problem", pad_end=0.34, tout="whip",
            beats=dict(who=b("who"), meter=b("Reading"), race=b("all", 0.0), scale=b("scale.")),
            sfx=dict(who="stamp", meter="soft", race="ticks", scale="buzz"),
            push=[("who", -0.2, 540, 1000, 1.06, 1.4)],
            objective="A flood of code lines pours down and buries a tiny reviewer; a 'who checks it?' card slams in; a hand-review meter is overrun: DOESN'T SCALE"),
 "s3": dict(kind="rt_contract", pad_end=0.34, tout="push", focus_out=[540, 900],
            beats=dict(code=b("Here's", 0.0), rust=b("Rust."), contract=b("contract:"), needs=b("needs,"), promises=b("promises."),
                       proof=b("proof", 0.0), checker=b("checker"), verify=b("verifies"), mir=b("promise."), down=b("down"),
                       x86=b("x"), cpu=b("processor")),
            sfx=dict(code="type", rust="soft", contract="highlight", needs="highlight", promises="highlight", proof="whoosh_soft",
                     checker="soft", verify="ding", mir="ding", x86="ding", cpu="chime"),
            push=[("needs", -0.3, 540, 800, 1.05, 1.3), ("down", -0.2, 540, 1050, 1.06, 2.4)],
            objective="Vec::at card typed in (Rust-like); requires highlighted on 'needs', ensures on 'promises'; the card shrinks and the proof chain draws on: Rattle source (trusted, not proved, amber) -> MIR -> x86 machine code -> CPU, a green check travels down; AnTT proof checker chip; footnote on the x86/Linux model"),
 "s4": dict(kind="rt_ai", pad_end=0.34, tout="whip",
            beats=dict(ai=b("AI"), writes=b("writes"), most=b("most"), ships=b("ships"), skill0=b("skills,"), skill1=b("skills,", 0.05),
                       help=b("help"), code=b("code", -0.05, 2), proof=b("proofs.")),
            sfx=dict(ai="pop", writes="whoosh_soft", most="soft", ships="soft", skill0="pop", skill1="pop", help="soft", code="type", proof="ding"),
            push=[("skill0", -0.3, 540, 1000, 1.05, 1.5)],
            objective="An AI chip pours code cards; two Agent Skills cards (rattle, antt) connect to it; it helps write code and proof (proof gets a check)"),
 "s5": dict(kind="rt_speed", pad_end=0.34, tout="zoom", focus_out=[540, 1050],
            beats=dict(edit=b("rebuild"), watch=b("your"), run=b("code", 0.0), goal=b("under"), tenth=b("tenth")),
            sfx=dict(edit="pop", watch="whoosh_soft", run="ticks", goal="soft", tenth="clunk"),
            extra_sfx=[("tenth", 0.05, "ding")],
            push=[("watch", -0.1, 540, 1050, 1.07, 1.5)],
            objective="edit -> binary, a stopwatch hand races then snaps to 0.1 s; 'goal: <100 ms (incremental)' tag"),
 "s6": dict(kind="rt_catch", pad_end=0.4, tout="push",
            beats=dict(catch=b("catch:"), st0=b("research"), st1=b("maintained,"), st2=b("audited,"), st3=b("x"), st4=b("production.")),
            sfx=dict(catch="thud", st0="stamp", st1="stamp", st2="stamp", st3="stamp", st4="stamp"),
            push=[("st2", -0.3, 540, 1000, 1.04, 1.5)],
            objective="THE CATCH, five stamps land one by one: RESEARCH PREVIEW, NOT MAINTAINED, NOT AUDITED, x86 LINUX ONLY, NOT FOR PRODUCTION"),
 "s7": dict(kind="rt_question", pad_end=0.5,
            beats=dict(card=b("AI-written"), seal=b("proof?"), yes=b("Yes"), no=b("no?")),
            sfx=dict(card="pop", seal="ding", yes="pop", no="pop"),
            extra_sfx=[("seal", 0.0, "chime")],
            push=[("seal", -0.3, 600, 880, 1.05, 1.2)],
            objective="An 'AI-written code' card gets a PROVED seal on 'proof?'; YES / NO buttons"),
}

SCORE = {"s1": [("kick", "thin"), ("slam", "swell")], "s2": [("who", "dark")], "s3": [("code", "build")], "s4": [("ai", "pulse")],
         "s6": [("catch", "dark")], "s7": [("card", "resolve")]}
scenes = []
for s in script["scenes"]:
    d = dict(S[s["id"]])
    beats = d.pop("beats"); sfx = d.pop("sfx"); extra = d.pop("extra_sfx", []); push = d.pop("push", [])
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut", "theme": TIT,
          "pad_start": 0.0, "pad_end": 0.12, "sentence_gap": GAP, "tier": "hypothesis", "recipes": [],
          "reason": "Rattle: contracts + proofs, a research preview."}
    sp.update(d)
    sp["beats"] = beats
    cues = [{"at": beats[n], "action": a} for n, a in sfx.items() if a]
    for n, off, a in extra:
        cues.append({"at": dict(beats[n], offset=beats[n]["offset"] + off), "action": a})
    for n, name in SCORE.get(s["id"], []):                          # music section changes (mood "suspense"), on the same beats
        cues.append({"at": dict(beats[n], offset=beats[n]["offset"] + (0.0)), "action": "score:sec:" + name})
    sp["cues"] = cues
    sp["push"] = [{"at": dict(beats[n], offset=beats[n]["offset"] + off), "x": x, "y": y, "z": z, "hold": h} for n, off, x, y, z, h in push]
    scenes.append(sp)

for prev, sp in zip(scenes, scenes[1:]):                       # J-cuts: the voice leads the picture by 0.12 s
    sp["audio_lead"] = LEAD
    prev["pad_end"] = max(float(prev["pad_end"]), LEAD + 0.22)
(H / "board.json").write_text(json.dumps({"scenes": scenes}, indent=1), encoding="utf-8")
print(len(scenes), "scenes:", {s["id"]: s["kind"] for s in scenes})
