"""TechHub Reel: "Musk says superintelligence has arrived. Here's what actually happened." (proof-noir, 9:16).
Facts checked 2026-12-01 (sources.md). People are commentary illustrations (render/people.py); their words appear only
as quote cards read by the narrator. One Blender shot (S3 stack3d tower); S6 is a 2D split (memory budget).
Writes board.json, research.json and strategy.json next to this file. Run narrate.py first (word timings)."""
import json, sys
from pathlib import Path

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit.render.engine import norm_word

script = json.loads((H / "script.json").read_text(encoding="utf-8"))
TM = {s["id"]: json.loads((H / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8")) for s in script["scenes"]}
PAD0 = 0.1
w = lambda x, off=0.0, occ=1: {"word": x, "offset": off, "occurrence": occ}


def wt(sid, word, occ=1):
    n = 0
    for x in TM[sid]["words"]:
        if norm_word(x["w"]) == norm_word(word):
            n += 1
            if n == occ:
                return PAD0 + x["s"]
    raise KeyError((sid, word))


def typing(sid, first, last):
    """One soft type tick per word while a quote card types in."""
    ws = TM[sid]["words"]
    i0 = next(i for i, x in enumerate(ws) if norm_word(x["w"]) == norm_word(first))
    i1 = next(i for i, x in enumerate(ws) if i >= i0 and norm_word(x["w"]) == norm_word(last))
    return [{"at": round(PAD0 + x["s"], 3), "action": "type"} for x in ws[i0:i1 + 1]]


NP = {"bg": "#0E0F13", "base": "#2A2E39", "accent": "#F2B544", "glow": "#3DD6D0", "rim": "#F2B544", "text": "#F4F1EA"}
SC = {
 "s1": dict(kind="pn_hook", rev=2, glitch_out=4,
            freeze=[{"at": w("Singularity.", 0.35), "frames": 7}],
            push=[{"at": 0.3, "x": 540, "y": 1100, "z": 1.05, "hold": 6.5}, {"at": w("what", -0.2), "x": 540, "y": 1400, "z": 1.08, "hold": 3}],
            sources=[{"text": "Source: Elon Musk on X, 22 Nov (as reported)", "at": 1.0}],
            cues=[{"at": 0.15, "action": "whoosh_soft"}, {"at": 0.4, "action": "enter"},
                  *typing("s1", "Unequivocal", "Singularity."), {"at": w("So", -0.05), "action": "score:swell"}, {"at": w("what"), "action": "highlight"},
                  {"at": w("it?", 0.45), "action": "type"}],                      # the glitch cut: only a very soft click
            objective="A plain post card slides up beside the Musk bust; the quote types in with a highlighter on 'super intelligence'; freeze + boom on 'Singularity'; a tension gap; 'What made him say it?'; a 4-frame glitch cut"),
 "s2": dict(kind="pn_timeline", rev=2, tout="zoom", focus_out=[200, 860],
            push=[{"at": w("Anthropic", -0.2), "x": 400, "y": 960, "z": 1.05, "hold": 3.0}, {"at": w("problem.", 0.2), "x": 600, "y": 1290, "z": 1.05, "hold": 2}],
            sources=[{"text": "Source: Scientific American, 20 Nov", "at": w("announced")},
                     {"text": "Source: Clay Mathematics Institute", "at": w("problem.", 0.3)}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": 0.5, "action": "packet"},
                  {"at": 0.95, "action": "packet"}, {"at": 1.4, "action": "packet"}, {"at": w("announced"), "action": "highlight"},
                  {"at": w("167-year-old", 0.3), "action": "whoosh_soft"}, {"at": w("problem.", 0.5), "action": "ticks"}],
            objective="Timeline Nov 20 -> 21 -> 22 with a camera dolly; '1859' flips to '167 years'; 'USD 1,000,000' rolls up (on screen only); zooms into the Nov 20 dot (match cut)"),
 "s3": dict(treatment="blender3d", shot="stack3d", rev=2, transition="cut", palette=NP,
            params={"tower": {"slabs": 150, "built": 0.55}},
            tower_fx={"count_at": w("seventeen"), "scan_at": w("computer"), "scan_s": 1.3},
            camera={"orbit": 22, "orbit_from": -11, "dolly": 2.0, "distance": 19.5, "elevation": 14, "target": [0, 0, 4.9], "lens": 40},
            sources=[{"text": "Source: Lean FRO + Mathlib statement", "at": w("seventeen", 0.3)}],
            cues=[{"at": w("seventeen", -0.1), "action": "ticks"}, {"at": w("computer"), "action": "whoosh_soft"},
                  {"at": w("computer", 1.3), "action": "chime"}],
            objective="Blender: thin code slabs stack into a tall glowing tower; 17,000,000 lines rolls up; a cyan scanner sweeps it bottom to top; a riser lands as it reaches the top; a light leak"),
 "s4": dict(kind="pn_check", rev=2, wipe_in=True, tout="whip",
            push=[{"at": w("review", -0.2), "x": 540, "y": 1050, "z": 1.05, "hold": 3}],
            sources=[{"text": "Source: Lean FRO + Mathlib, 21 Nov", "at": w("certified", 0.2)},
                     {"text": "Source: Clay Institute, read 1 Dec", "at": w("prize", 0.1)}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": w("certified"), "action": "chime"},
                  {"at": w("certified", 0.7), "action": "chime"}, {"at": w("review"), "action": "highlight"}, {"at": w("prize"), "action": "highlight"}],
            objective="Checklist: certified (cyan check), shorter proof 25 Nov (check), human review ongoing (amber clock), Clay Prize not awarded (amber); each pops on its word"),
 "s5": dict(kind="pn_pushback", rev=2, tin="whip",
            push=[{"at": w("LeCun", -0.3), "x": 700, "y": 900, "z": 1.05, "hold": 4}],
            sources=[{"text": "Source: Yann LeCun on X", "at": w("replied:", 0.2)}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": w("LeCun", -0.3), "action": "whoosh_soft"},
                  {"at": w("LeCun", 0.2), "action": "enter"}, *typing("s5", "we", "self-driving."), {"at": w("level-five"), "action": "buzz"}],
            objective="Debate layout: Musk left with his claim pinned, then out of focus; LeCun enters from the right, his quote types in with a red highlighter on 'level-5 autonomous driving'; a greyed-out Level 5 car"),
 "s6": dict(kind="pn_both", rev=2, tin="mask", focus_in=[540, 650], tout="zoom", focus_out=[290, 900],
            freeze=[{"at": w("Both", 0.25), "frames": 7}],
            push=[{"at": w("superhuman", -0.3), "x": 290, "y": 1000, "z": 1.07, "hold": 2.2}, {"at": w("weak", -0.3), "x": 800, "y": 1150, "z": 1.07, "hold": 3}],
            cues=[{"at": w("Both"), "action": "score:major"}, {"at": w("Both"), "action": "highlight"},
                  {"at": w("superhuman"), "action": "chime"}, {"at": w("weak"), "action": "soft"},
                  {"at": w("superhuman", -0.3), "action": "whoosh_soft"}, {"at": w("weak", -0.3), "action": "whoosh_soft"}],
            objective="VS morphs into AND with a freeze accent and one bar of D major; a cyan peak 'superhuman' and a low amber hill 'still hard'; rack focus swaps between the busts; the camera glides across"),
 "s7": dict(kind="pn_verify", rev=2, tin="zoom", focus_in=[540, 1000], wipe_out=True,
            push=[{"at": w("writing", -0.2), "x": 540, "y": 1000, "z": 1.04, "hold": 1.6}, {"at": w("proving", -0.2), "x": 560, "y": 1150, "z": 1.04, "hold": 4}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": w("verification:"), "action": "highlight"},
                  {"at": w("writing", 0.9), "action": "buzz"}, {"at": w("proving", 1.3), "action": "chime"}],
            objective="AI writes -> tests / types / formal specs (cyan gates) -> verified; a wrong output bounces off in red; a correct one passes; 'proving it's right' highlighted"),
 "s8": dict(kind="pn_shift", rev=2, tout="push",
            push=[{"at": w("checking", -0.3), "x": 600, "y": 1000, "z": 1.06, "hold": 3}],
            cues=[{"at": w("producing"), "action": "highlight"}, {"at": w("checking", -0.2), "action": "whoosh_soft"}, {"at": w("checking", 0.4), "action": "chime"}],
            objective="An engineer icon swaps a 'write' pencil for a 'verify' magnifier with a check, in a smooth morph"),
 "s9": dict(kind="pn_summary", rev=2, tin="push", pad_end=1.6,
            push=[{"at": 0.2, "x": 540, "y": 920, "z": 1.03, "hold": 9}],
            cues=[{"at": 0.3, "action": "score:fade"}, {"at": w("Here's"), "action": "whoosh_soft"},
                  {"at": w("story"), "action": "packet"}, {"at": w("picture."), "action": "packet"}, {"at": w("Save"), "action": "soft"}],
            objective="Claim (Musk) -> Source (Riemann proof with Claude) -> Verified (Lean, 17M lines) -> Pushback (LeCun) -> Lesson; draws in sync with line 9, light leak, holds"),
}

scenes = []
for s in script["scenes"]:
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut",
          "pad_start": PAD0, "pad_end": 0.15, "tier": "hypothesis", "recipes": [], "reason": "A different layout per line; the picture follows the words."}
    sp.update(SC[s["id"]])
    if sp["treatment"] == "blender3d":
        sp.pop("effect", None)
    if s["id"] == "s1":
        sp["transition"] = "fade"
    scenes.append(sp)

# Beat-synced editing (72 BPM): each cut moves onto the beat grid when it is within 0.15 s of its natural time (by
# changing the outgoing scene's pad_end, never below 0.08 s); the S1 question pop does the same.
BEAT = 60 / 72
t_abs = 0.0
for sp in scenes:
    d = float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])
    end = t_abs + d
    nb = round(end / BEAT) * BEAT
    if abs(nb - end) <= 0.15 and float(sp["pad_end"]) + (nb - end) >= 0.08:
        sp["pad_end"] = round(float(sp["pad_end"]) + (nb - end), 3)
        sp["beat_cut"] = True
        end = nb
    if sp["id"] == "s1":
        q = t_abs + wt("s1", "what")
        nq = round(q / BEAT) * BEAT
        if abs(nq - q) <= 0.15:
            sp["q_at"] = round(nq - t_abs, 3)
    t_abs = end

# HUD: a thin top progress bar "Claim -> Source -> Proof -> Pushback -> Lesson" that fills as the video advances
STEPS = ["Claim", "Source", "Proof", "Pushback", "Lesson"]
GROUPS = {"s1": 1, "s2": 2, "s3": 3, "s4": 3, "s5": 4, "s6": 4, "s7": 5, "s8": 5, "s9": 5}


def _dur(sp):
    return float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])


for g in range(1, 6):
    members = [sp for sp in scenes if GROUPS[sp["id"]] == g]
    total = sum(_dur(sp) for sp in members)
    acc = 0.0
    for sp in members:
        d = _dur(sp)
        sp["hud"] = {"steps": STEPS, "from": round(g - 1 + acc / total, 4), "to": round(g - 1 + (acc + d) / total, 4), "glow": [g], "red": [4]}
        acc += d

src = lambda title, url, kind="secondary": {"title": f"{title} (read 2026-12-01)", "url": url, "kind": kind}
claims = [
 ("c1", "On 22 November 2026 at 11:26 UTC, Elon Musk replied on X to Liv Boeree's post about the Riemann proof: \"Unequivocal super intelligence has arrived. Welcome to the Singularity.\" (One report quotes it as \"Undeniable superintelligence has arrived.\") The X post itself could not be loaded (HTTP 402); the wording is as reported by the sources below.",
  [src("NewsBytes: 'Welcome to Singularity': Musk says superintelligence has arrived", "https://www.newsbytesapp.com/news/business/welcome-to-singularity-musk-says-superintelligence-has-arrived/story"),
   src("X trending page", "https://x.com/i/trending/2125129461058195840"),
   src("El Cronista: headline quote and 11:26 UTC", "https://www.cronista.com/en/today/elon-musk-tesla-and-spacex-chief-on-ai-unequivocal-super-intelligence-has-arrived-welcome-to-the-singularity/"),
   src("AGTP on X", "https://x.com/AGTPinsights/status/2124599160292978843")]),
 ("c2", "On 20 November 2026, Levent Alpöge (Anthropic) released a proof of the Riemann hypothesis found with Claude, as a Lean library of about 17 million lines in 175,187 files.",
  [src("Scientific American", "https://www.scientificamerican.com/article/anthropic-mathematician-claims-to-prove-riemann-hypothesis-most-famous-problem-in-all-of-math/"),
   src("Lean on X: joint statement", "https://x.com/leanprover/status/2124159121645801562", "primary"),
   src("University of Waterloo (M. Rubinstein): Alpöge/Claude proof of GRH", "https://www.math.uwaterloo.ca/~mrubinst/alpoge_claude_grh/")]),
 ("c3", "On 21 November 2026, the Lean FRO and the Mathlib Initiative issued a joint statement certifying the statement and the proof.",
  [src("Lean on X: joint statement", "https://x.com/leanprover/status/2124159121645801562", "primary"),
   src("Neoteo: Lean FRO and Mathlib Initiative certified the proof", "https://www.neoteo.com/en/the-lean-fro-and-mathlib-initiative-certified-the-riemann-hypothesis-proof")]),
 ("c4", "On 25 November 2026, Luke Sernau and colleagues released a much shorter Lean proof (about 76,000 lines of code in the compact edition).",
  [src("heise: Claude cuts AI proof by more than 99%", "https://www.heise.de/en/news/Riemann-hypothesis-Claude-cuts-AI-proof-by-more-than-99-11539304.html"),
   src("Tech Times: proof shrinks to 76,000 lines; no mathematician has read it", "https://www.techtimes.com/articles/331657/20261127/riemann-hypothesis-proof-claim-shrinks-76000-lines-code-no-mathematician-has-read-it.htm")]),
 ("c5", "The Clay Mathematics Institute still lists the Riemann hypothesis as 'Active' and has not awarded the prize; human review of the proof continues (no paper yet).",
  [src("Clay Mathematics Institute: Riemann Hypothesis", "https://www.claymath.org/millennium/riemann-hypothesis/", "primary"),
   src("Tech Times", "https://www.techtimes.com/articles/331657/20261127/riemann-hypothesis-proof-claim-shrinks-76000-lines-code-no-mathematician-has-read-it.htm")]),
 ("c6", "Yann LeCun replied that \"we have superintelligence but we still don't have level-5 autonomous driving\", and that robots cannot come close to what an 8-year-old can do.",
  [src("Yann LeCun on X", "https://x.com/ylecun/status/2124605292402946483", "primary"),
   src("Humanoids Daily", "https://www.humanoidsdaily.com/news/yann-lecun-musk-superintelligence-level-5-driving-robots")]),
 ("c7", "The Riemann hypothesis was proposed in 1859 and is a Millennium Prize Problem with a USD 1 million prize.",
  [src("Clay Mathematics Institute: Riemann Hypothesis", "https://www.claymath.org/millennium/riemann-hypothesis/", "primary"),
   src("Wikipedia: Riemann hypothesis", "https://en.wikipedia.org/wiki/Riemann_hypothesis")]),
 ("c8", "Interpretation (presented as the video's view, not a fact): AI is strongest where answers are machine-checkable; the engineering lesson is verification (tests, types, formal specs).",
  [src("Lean on X: what Lean checks", "https://x.com/leanprover/status/2124159121645801562", "primary")]),
]
research = {"arrangement": "A public claim (Musk), its source (a Lean proof found with Claude), its verification status (Lean certified; human review ongoing; no prize), the pushback (LeCun) and the lesson for engineers.",
            "claims": [{"id": i, "text": t, "sources": s, "confidence": "high" if any(x["kind"] == "primary" for x in s) else "medium"} for i, t, s in claims],
            "model": {"components": [{"id": "claim", "kind": "service", "label": "Claim"}, {"id": "source", "kind": "service", "label": "Source"},
                                     {"id": "lean", "kind": "service", "label": "Lean check"}, {"id": "push", "kind": "service", "label": "Pushback"}],
                      "links": [["claim", "source"], ["source", "lean"], ["lean", "push"]],
                      "steps": [{"n": 1, "text": "The claim rests on a Lean proof.", "components": ["claim", "source"]},
                                {"n": 2, "text": "Lean checks every step.", "components": ["source", "lean"]},
                                {"n": 3, "text": "The pushback is about the physical world.", "components": ["push"]}]},
            "open_questions": []}
strategy = {
 "audience_profile": "Senior engineers who saw the headline and want the facts behind it, calmly.",
 "learning_objective": "What was claimed, what it rests on, what is verified, what is disputed, and why verification is the engineering lesson.",
 "creative_concept": "Proof-noir: a charcoal evidence board where cyan means machine-checked, amber means claimed and red means limits.",
 "treatments": [{"name": "A. Evidence board with commentary busts and one 3D tower", "shape": "post card, timeline, tower, checklist, debate, terrains, gates, morph, summary",
                 "engagement": "high", "teaching_fit": "strong", "accuracy_risk": "low: sourced, quotes as reported", "feasibility": "dev_scene + one blender3d", "verdict": "Chosen."},
                {"name": "B. Talking heads", "shape": "faces with voices", "engagement": "medium", "teaching_fit": "weak", "accuracy_risk": "high: no generated voices or lip-sync of real people",
                 "feasibility": "not allowed", "verdict": "Rejected."},
                {"name": "C. One long diagram", "shape": "single chain", "engagement": "medium", "teaching_fit": "good", "accuracy_risk": "low", "feasibility": "easy", "verdict": "Rejected: one layout for 70 s."}],
 "chosen": "A. Evidence board with commentary busts and one 3D tower",
 "hook": "The post types in; the grid warps on 'Singularity'; 'What made him say it?'",
 "narrative_structure": "Claim; source; proof; status; pushback; both true; lesson; job shift; summary to save.",
 "visual_direction": "proof-noir: charcoal grid, cyan verified, amber claims, red limits, cream text; no logos.",
 "narration_approach": "Calm, neutral; quotes read by the narrator only.",
 "scene_breakdown": [{"title": sp["title"], "treatment": sp["treatment"], "effect": sp.get("shot") or ("dev_scene:" + sp.get("kind", "")),
                      "seconds": round(_dur(sp), 1), "purpose": sp["objective"]} for sp in scenes],
 "tools": ["Exposit renderer", "Kokoro voice", "Blender (optional 3D)", "rembg (busts, one-time)"],
 "decisions": [{"key": "template", "choice": "proof-noir", "reason": "User's choice.", "tier": "preference"},
               {"key": "3d", "choice": "one Blender shot (S3 tower); S6 as a 2D split", "reason": "Memory budget on 8 GB; the split reads clearly in 2D.", "tier": "preference"},
               {"key": "people", "choice": "commentary illustration busts, quote cards only", "reason": "User rule: no voice, no lip-sync.", "tier": "preference"},
               {"key": "neutral", "choice": "claim, source, status, pushback; no opinion on people or companies", "reason": "User rule.", "tier": "preference"},
               {"key": "music", "choice": "generated score, suspense-soft (warm pad and sparse felt piano, D minor, 56 BPM)", "reason": "A quiet documentary bed that never competes with the voice; generated in code, so no licence question.", "tier": "preference"}],
 "dropoff": [{"where": "s4 checklist", "why": "Static list", "countermeasure": "Each item pops on its word; the clock hand moves"}],
 "experiment": "Does a calm fact-check of a viral claim hold senior viewers?", "recipes_used": [],
 "template": "proof-noir", "template_reason": "User's choice for this video.",
 "effects": ["dev_scene"], "effects_reason": "2D scenes (dev_scene) for most lines; one blender3d shot where depth shows scale."}
for name, obj in (("board", {"scenes": scenes}), ("research", research), ("strategy", strategy)):
    (H / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes), "scenes;", round(sum(_dur(sp) for sp in scenes), 2), "s before the end slide")
