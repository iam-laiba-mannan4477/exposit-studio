"""TechHub Reel: "Is HTTPS dying? Is RSA dead? The post-quantum switch, explained" (lock-noir, 9:16).
Facts checked 2026-12-06 (sources.md). S2 (x-ray padlock), S5 (vault) and S6 (hybrid lock) are Blender shots with 2D fallbacks
(ln_padlock, ln_vault, ln_hybrid); S2 and S6 share one padlock model; everything else is 2D. No logos. Writes board.json and strategy.json. Run narrate.py first."""
import json, sys
from pathlib import Path

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit.render.engine import norm_word

script = json.loads((H / "script.json").read_text(encoding="utf-8"))
TM = {s["id"]: json.loads((H / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8")) for s in script["scenes"]}
PAD0, LEAD, GAP = 0.06, 0.12, 0.12     # tightened 2026-12-08: no words cut
w = lambda x, off=0.0, occ=1: {"word": x, "offset": off, "occurrence": occ}
src = lambda text, at: {"text": text, "at": at}


def wt(sid, word, occ=1):
    n = 0
    for x in TM[sid]["words"]:
        if norm_word(x["w"]) == norm_word(word):
            n += 1
            if n == occ:
                return (PAD0 if sid == "s1" else 0.0) + x["s"]
    raise KeyError((sid, word))
LN = {"bg": "#0D1117", "base": "#1E2530", "accent": "#2DD4BF", "glow": "#F5B942", "rim": "#6E7681", "text": "#F4F1EA", "red": "#E5604D"}

SC = {
 "s1": dict(kind="ln_hook", glitch_out=4,
            freeze=[{"at": w("wrong.", 0.1), "frames": 7}], shake_at=[w("Half"), w("wrong.", -0.1)],
            push=[{"at": w("Half", -0.2), "x": 540, "y": 800, "z": 1.06, "hold": 1.6}],
            cues=[{"at": 0.05, "action": "thud"}, {"at": w("RSA.", -0.1), "action": "thud"}, {"at": w("Half"), "action": "stamp"},
                  {"at": w("wrong.", 0.15), "action": "stamp"}, {"at": w("wrong.", 0.55), "action": "glitch"}],
            objective="Two headline cards slam in (HTTPS is dying / RSA is dead); on 'Half of that is wrong' a red MYTH stamp and an amber NOT YET stamp land; freeze with a chromatic edge; 4-frame glitch out"),
 "s2": dict(treatment="blender3d", shot="device3d", transition="match", palette=LN, bloom=True,
            params={"lock": "xray", "device": "padlock", "padlock": {"keys": False, "xray_f": None}},
            camera={"orbit": 120, "orbit_from": -60, "dolly": 1.2, "distance": 10.5, "elevation": 10, "target": [0, 0, 1.6], "lens": 42, "dof": True},
            sources=[src("Source: IETF RFC 10024, Aug 2026", w("key", 0.1))],
            cues=[{"at": w("isn't"), "action": "highlight"}, {"at": w("changing", 0.2), "action": "whoosh_soft"}, {"at": w("agrees"), "action": "soft"}],
            objective="A solid padlock; highlighter on 'isn't going anywhere'; the camera zooms into the keyhole and an amber 'key exchange' gear turns inside, with a leader-line callout"),
 "s3": dict(kind="ln_handshake", transition="match", tout="whip",
            push=[{"at": w("quantum", -0.2), "x": 540, "y": 1100, "z": 1.06, "hold": 2.0}],
            sources=[src("Source: NIST IR 8547, Oct 2026", w("both.", 0.1))],
            cues=[*[{"at": w("elliptic", 0.45 * j), "action": "type"} for j in range(4)], {"at": w("RSA."), "action": "enter"},
                  {"at": w("quantum"), "action": "whoosh_soft"}, {"at": w("both."), "action": "buzz"}],
            objective="Browser and server exchange amber elliptic-curve key halves; an RSA certificate card; a ghosted red quantum chip labelled 'Shor's algorithm' appears and cracks run through both; whip pan out"),
 "s4": dict(kind="ln_estimates", transition="cut", tin="whip", tout="zoom", focus_out=[540, 1000],
            sources=[src("Source: arXiv 1905.09749 · 2505.15917 · 2602.11457 (Webster et al., 2026)", w("twenty", 0.2))],
            cues=[{"at": 0.05, "action": "stamp"}, {"at": w("estimates"), "action": "whoosh_soft"},
                  {"at": w("twenty"), "action": "ticks"}, {"at": w("million"), "action": "ticks"}, {"at": w("hundred"), "action": "ticks"}],
            objective="A red card 'No quantum computer is known to have factored RSA-2048'; a log-scale bar chart: 20M (2019) -> <1M (2025) -> <100k (2026), numbers rolling as each bar shrinks from the last, a source tag under each"),
 "s5": dict(treatment="blender3d", shot="stack3d", transition="cut", palette=LN, bloom=True,
            params={"lock": "vault", "vault": {"packets": 18}},
            camera={"orbit": 10, "orbit_from": -18, "dolly": 2.2, "distance": 13.0, "elevation": 10, "target": [0, 0, 1.6], "lens": 38, "dof": True},
            leaks=[{"word": "decrypted"}],
            sources=[src("Source: NIST, What is post-quantum cryptography?", w("recorded", 0.2))],
            cues=[{"at": w("traffic"), "action": "packet"}, {"at": w("recorded"), "action": "packet"}, {"at": w("today", 0.3), "action": "vault"},
                  {"at": w("decrypted"), "action": "whoosh_soft"}, {"at": w("fix", -0.2), "action": "buzz"}, {"at": 0.0, "action": "score:swell"}],
            objective="Blender: amber packet cubes stream into a dark vault and stack; slow dolly in; the door shuts on 'today'; a time-warp of years to 'Q-day: future, date unknown'; the door cracks open with red light"),
 "s6": dict(treatment="blender3d", shot="device3d", transition="match", palette=LN, bloom=True,
            params={"lock": "hybrid", "device": "padlock", "padlock": {}},
            camera={"orbit": 14, "orbit_from": -7, "dolly": 1.6, "distance": 10.5, "elevation": 8, "target": [0, 0, 1.6], "lens": 42, "dof": True},
            leaks=[{"word": "safe."}],
            sources=[src("Source: NIST FIPS 203 · IETF RFC 10024", w("ML-KEM,", 0.3))],
            cues=[{"at": w("ML-KEM,"), "action": "keyclick"}, {"at": w("old"), "action": "keyclick"}, {"at": w("old", 0.5), "action": "clunk"},
                  {"at": w("either"), "action": "buzz"}, {"at": w("safe."), "action": "highlight"}],
            objective="Blender: a padlock rotates in; amber X25519 and teal ML-KEM keys fly in and slot; the shackle clicks shut with a teal pulse; a red ghost chip pries, the amber key flickers, the teal key holds; 'safe if either holds'. 'post-quantum ≠ quantum encryption'"),
 "s7": dict(kind="ln_gauges", transition="cut", wipe_in=True,
            push=[{"at": w("seventy-three"), "x": 540, "y": 860, "z": 1.06, "hold": 2.0}],
            sources=[src("Source: Cloudflare blog, 3 Dec + 29 Sept 2026", w("human", 0.1))],
            cues=[{"at": w("seventy-three", -0.2), "action": "ticks"}, {"at": w("exchange.", -0.2), "action": "ticks"}, {"at": w("exchange.", 0.4), "action": "soft"}],
            objective="A 73% gauge rolls up (human connections to Cloudflare that use a post-quantum key exchange); a small ~15% gauge for origin servers (Cloudflare, 29 Sept 2026) with the callout 'the gap is behind the edge'"),
 "s8": dict(kind="ln_timeline", transition="cut", tin="push", tout="push", focus_out=[540, 900],
            push=[{"at": w("deprecates", -0.2), "x": 540, "y": 900, "z": 1.05, "hold": 3.0}],
            sources=[src("Source: NIST IR 8547 (final), Oct 2026", w("deprecates", 0.2))],
            cues=[{"at": w("Not"), "action": "highlight"}, {"at": w("deprecates"), "action": "enter"}, {"at": w("disallows"), "action": "thud"}],
            objective="Timeline 2024 FIPS 203/204 -> 2030 deprecated -> 2035 disallowed; RSA and ECC chips ride along it and dim at 2035; highlighter on 'Not yet'"),
 "s9": dict(kind="ln_statements", transition="cut", tin="mask", focus_in=[540, 700], pad_end=0.35,
            sources=[src("Source: classified & military networks · The Record", w("NSA", 0.2))],
            cues=[{"at": w("NSA"), "action": "whoosh_soft"}, {"at": w("switch."), "action": "soft"}],
            objective="One statement card flips in: NSA, 2 Dec 2026 (reported): national security systems told to speed up the switch to post-quantum cryptography; source tag 'classified & military networks · The Record'; then a short held pause"),
 "s10": dict(kind="ln_takeaway", transition="cut", tin="push", pad_start=0.2, pad_end=0.2,
            freeze=[{"at": w("locks", 0.25), "frames": 7}], leaks=[w("locks")],
            cues=[{"at": w("stays."), "action": "clunk"}, {"at": w("locks"), "action": "keyclick"}, {"at": w("locks"), "action": "score:major"}],
            objective="Its own beat after a pause: the padlock alone on the grid, 'HTTPS stays.'; on 'locks' its key swaps from amber to teal with a teal burst; freeze on 'locks'"),
 "s11": dict(kind="ln_summary", transition="crossfade", pad_end=1.0, leaks=[0.3],
             cues=[{"at": 0.2, "action": "score:fade"}, {"at": 0.2, "action": "whoosh_soft"}, *[{"at": round(0.15 + i * 0.12, 2), "action": "packet"} for i in range(5)],
                   {"at": w("Save"), "action": "soft"}],
             objective="Pull-back reveal: a page worth saving: the 3 steps (now: hybrid ML-KEM key exchange; later: certificates; RSA/ECC deprecated 2030, disallowed 2035), adoption gauges 73% and ~15% with Cloudflare dates, what doesn't change, sources; holds about 1 s"),
}

scenes = []
for s in script["scenes"]:
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut",
          "pad_start": PAD0 if s["id"] == "s1" else 0.0, "pad_end": 0.08, "sentence_gap": GAP, "tier": "hypothesis", "recipes": [],
          "reason": "Correct the premise: HTTPS stays, its key exchange changes."}
    sp.update(SC[s["id"]])
    if sp["treatment"] == "blender3d":
        sp.pop("effect", None)
    if s["id"] == "s1":
        sp["transition"] = "fade"
    scenes.append(sp)

for prev, sp in zip(scenes, scenes[1:]):                   # J-cuts: the voice leads the picture by 0.2 s
    sp["audio_lead"] = LEAD
    prev["pad_end"] = max(float(prev["pad_end"]), LEAD + 0.02)

BEAT = 60 / 56                                             # suspense-soft tempo: cuts snap to the beat within 0.15 s
t_abs = 0.0
for sp in scenes:
    d = float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])
    end = t_abs + d
    nb = round(end / BEAT) * BEAT
    if sp["id"] != "s11" and 0 < end - nb <= 0.15 and float(sp["pad_end"]) + (nb - end) >= LEAD + 0.02:
        sp["pad_end"] = round(float(sp["pad_end"]) + (nb - end), 3)
        sp["beat_cut"] = True
        end = nb
    t_abs = end

STEPS = ["Myth", "Threat", "Fix", "Status", "Deadline"]
GROUP = {"s1": 1, "s2": 1, "s3": 2, "s4": 2, "s5": 2, "s6": 3, "s7": 4, "s8": 5}
for sp in scenes:
    g = GROUP.get(sp["id"])
    sp["hud"] = {"steps": STEPS, "from": g - (1 if sp["id"] in ("s1", "s3", "s6", "s7", "s8") else 0), "to": g, "glow": [g]} if g else \
        {"steps": STEPS, "from": 5.0, "to": 5.0, "glow": []}

S2 = next(sp for sp in scenes if sp["id"] == "s2")         # x-ray on "agrees": the frame number in the shot
S2["params"]["padlock"]["xray_f"] = int(round(wt("s2", "agrees") * 30))
for sp in scenes:                                          # the 2D version of each Blender shot (same cues, HUD, timing)
    if sp["treatment"] == "blender3d":
        keep = {k: v for k, v in sp.items() if k not in ("treatment", "shot", "palette", "params", "camera", "bloom", "leaks")}
        sp["fallback"] = dict(keep, treatment="motion", effect="dev_scene", kind={"s2": "ln_padlock", "s5": "ln_vault", "s6": "ln_hybrid"}[sp["id"]],
                              leaks={"s2": [], "s5": [w("decrypted")], "s6": [w("safe.")]}[sp["id"]],
                              **({"push": [{"at": w("changing", 0.1), "x": 540, "y": 990, "z": 1.1, "hold": 3.0}]} if sp["id"] == "s2" else {}))


def _dur(sp):
    return float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])


strategy = {
 "audience_profile": "Developers and tech-curious viewers who saw 'HTTPS is dying' / 'RSA is dead' headlines.",
 "learning_objective": "HTTPS stays; its key exchange is moving to hybrid post-quantum (ML-KEM) now because of harvest-now-decrypt-later; RSA is not broken today; NIST deadlines 2030/2035.",
 "creative_concept": "Lock-noir: the padlock is the constant; only its key changes from amber (classical) to teal (post-quantum).",
 "treatments": [{"name": "A. The padlock stays, the key changes", "shape": "myth stamp, threat, fix, status, deadline, one-page summary", "engagement": "high", "teaching_fit": "strong",
                 "accuracy_risk": "low: primary sources for every number", "feasibility": "dev_scene + two blender3d", "verdict": "Chosen."},
                {"name": "B. Quantum doom countdown", "shape": "clock to Q-day", "engagement": "high", "teaching_fit": "weak", "accuracy_risk": "high: fear, invented date", "feasibility": "easy", "verdict": "Rejected."},
                {"name": "C. Handshake deep-dive", "shape": "packet-by-packet TLS 1.3 handshake, ClientHello key shares to Finished", "engagement": "medium",
                 "teaching_fit": "strong for engineers, too dense for 68 s", "accuracy_risk": "low", "feasibility": "dev_scene diagrams only",
                 "verdict": "Rejected: too long for a Reel; the myth-first shape answers the viewer's question faster."}],
 "chosen": "A. The padlock stays, the key changes",
 "hook": "Two headline cards slam in; half of them get stamped MYTH.",
 "narrative_structure": "Myth; what changes; threat; not known today but estimates fell on paper; harvest now; the hybrid fix; adoption; deadlines; this week's NSA push; the takeaway on its own beat; summary.",
 "visual_direction": "lock-noir: charcoal dotted grid, teal = post-quantum, amber = classical, red only for broken/attack; JetBrains Mono for algorithms; no logos.",
 "narration_approach": "Calm and precise; corrects the premise; no hype.",
 "scene_breakdown": [{"title": sp["title"], "treatment": sp["treatment"], "effect": sp.get("shot") or ("dev_scene:" + sp.get("kind", "")),
                      "seconds": round(_dur(sp), 1), "purpose": sp["objective"]} for sp in scenes],
 "tools": ["Exposit renderer", "Kokoro voice", "Blender (3 hero shots)"],
 "decisions": [{"key": "template", "choice": "lock-noir", "reason": "User's choice.", "tier": "preference"},
               {"key": "3d", "choice": "S2 x-ray padlock, S5 vault and S6 hybrid lock in Blender (one padlock model for S2 and S6); 2D fallbacks", "reason": "User's choice.", "tier": "preference"},
               {"key": "premise", "choice": "HTTPS not replaced; PQC not QKD; RSA not broken today", "reason": "User rule + sources.", "tier": "preference"},
               {"key": "music", "choice": "suspense-soft, swell into S5, resolve on 'locks'", "reason": "User's choice.", "tier": "preference"},
               {"key": "sourcing", "choice": "Say only what a dated source states: '73% of human connections to its network now use a post-quantum key exchange', origins '~15%, Cloudflare, 29 Sept 2026', NSA 'reportedly' (secondary only), RSA-2048 'not known to' be factored; no joint-statement line (it concerned AI advances)",
                "reason": "Owner's script fixes (2026-12-07) and the independent review (2026-12-08).", "tier": "preference"}],
 "dropoff": [{"where": "s4 chart", "why": "Numbers", "countermeasure": "Rolling bars, three values only"}],
 "experiment": "Does a myth-stamp hook hold viewers through a correction?", "recipes_used": [],
 "template": "lock-noir", "template_reason": "User's choice.",
 "effects": ["dev_scene"], "effects_reason": "2D scenes for most lines; three blender3d hero shots."}
(H / "board.json").write_text(json.dumps({"scenes": scenes}, ensure_ascii=False, indent=1), encoding="utf-8")
(H / "strategy.json").write_text(json.dumps(strategy, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes), "scenes;", round(sum(_dur(sp) for sp in scenes), 2), "s before the end slide")
