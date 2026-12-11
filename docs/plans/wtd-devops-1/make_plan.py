"""Builds the bridge answers that are not written elsewhere: research.json (from sources.md: claims c1..c13 with
their URLs and quotes) and strategy.json (from board.json and the brief). Run after board.py."""
import json, re
from pathlib import Path
H = Path(__file__).parent

# ---------------------------------------------------------------- research.json
src = (H / "sources.md").read_text(encoding="utf-8")
claims = []
for m in re.finditer(r"\*\*(c\d+)\. (.+?)\*\*(.*?)(?=\n\*\*c\d+\.|\n## |\Z)", src, re.S):
    cid, text, body = m.group(1), m.group(2).strip(), m.group(3)
    sources = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("- "):
            continue
        urls = re.findall(r"https?://\S+", line)
        title = line[2:].split(":")[0].strip()
        for u in urls:
            sources.append({"title": f"{title} (read 2026-12-08)", "url": u.rstrip(".,)"), "kind": "primary"})
        if not urls and sources == [] and "same page" in line:
            pass
    if not sources:                                   # "(same page)" lines: reuse the previous claim's first source
        sources = [claims[-1]["sources"][0]] if claims else []
    claims.append({"id": cid, "text": text, "sources": sources, "confidence": "high"})
assert len(claims) == 13, len(claims)

PAIRS = [("container", "vm", "c1"), ("docker", "kubernetes", "c3"), ("vertical", "horizontal", "c6"),
         ("lb", "gateway", "c8"), ("authn", "authz", "c11"), ("latency", "throughput", "c13")]
research = {
    "arrangement": "Six independent pairs, each shown the same way: X on the left card (red), Y on the right card "
                   "(blue), one picture each, then the one-line difference. Container vs VM on one host; Docker on one "
                   "machine vs Kubernetes on a 5-node cluster; one server scaled up vs servers added behind a load "
                   "balancer; a load balancer vs an API gateway in front of two services; an ID check vs a permission "
                   "check; trip time vs cars per hour on a road.",
    "claims": claims,
    "model": {
        "components": [
            {"id": "container", "kind": "node", "label": "Container (shares the host kernel)"},
            {"id": "vm", "kind": "node", "label": "Virtual machine (full guest OS)"},
            {"id": "docker", "kind": "service", "label": "Docker (builds and runs containers)"},
            {"id": "kubernetes", "kind": "zone", "label": "Kubernetes (runs them across many machines)"},
            {"id": "vertical", "kind": "node", "label": "Vertical scaling (a bigger server)"},
            {"id": "horizontal", "kind": "zone", "label": "Horizontal scaling (more servers)"},
            {"id": "lb", "kind": "lb", "label": "Load balancer"},
            {"id": "gateway", "kind": "service", "label": "API gateway"},
            {"id": "authn", "kind": "service", "label": "Authentication (who you are)"},
            {"id": "authz", "kind": "service", "label": "Authorization (what you're allowed to do)"},
            {"id": "latency", "kind": "node", "label": "Latency (time per request)"},
            {"id": "throughput", "kind": "node", "label": "Throughput (requests per second)"}],
        "links": [[a, b] for a, b, _ in PAIRS],
        "steps": [{"n": i + 1, "text": f"Pair {i + 1}: {next(c['text'] for c in claims if c['id'] == cid)} ({cid})",
                   "components": [a, b]} for i, (a, b, cid) in enumerate(PAIRS)]},
    "open_questions": [],
}
(H / "research.json").write_text(json.dumps(research, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------------------------------------------------------------- strategy.json
board = json.loads((H / "board.json").read_text(encoding="utf-8"))["scenes"]
script = {s["id"]: s for s in json.loads((H / "script.json").read_text(encoding="utf-8"))["scenes"]}
timing = {s["id"]: json.loads((H / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8")) for s in board}


def seconds(sp):
    return round(sp.get("pad_start", 0) + timing[sp["id"]]["duration"] + sp.get("pad_end", 0), 2)


def purpose(sp):
    kin = " / ".join(k["text"] for k in sp.get("kin", []))
    if sp.get("treatment") == "blender3d":
        return sp.get("objective", "") + f" Kinetic text: {kin}."
    if sp["kind"] == "pe_intro":
        return f"Label slam left, label slam right, Stick points at each, then thinks: {kin}."
    if sp["kind"] == "pe_close":
        return "Cheat-sheet grid of the six pairs with one-line taglines; Stick gives a thumbs-up: " + kin + "."
    return f"Stick points at each element as it is named; the diagram animates on the words: {kin}."


strategy = {
    "audience_profile": "Developers and people preparing for interviews who mix up these six pairs.",
    "learning_objective": "State the one-line difference for each of the six pairs; save the cheat sheet.",
    "creative_concept": "Paper explainer: two taped cards per pair (red left, blue right), Stick the teacher points, "
                        "a yellow marker on the key word; the same beat every pair so the format itself teaches.",
    "treatments": [
        {"name": "A. This is X. This is Y. What's the difference?", "shape": "six pairs, intro + explanation each, cheat sheet",
         "engagement": "high", "teaching_fit": "strong", "accuracy_risk": "low: official docs for every claim",
         "feasibility": "pe_* dev scenes + two blender3d hero shots", "verdict": "Chosen (the owner's format)."},
        {"name": "B. One long comparison table", "shape": "a single table filling row by row",
         "engagement": "low", "teaching_fit": "medium", "accuracy_risk": "low", "feasibility": "easy",
         "verdict": "Rejected: no motion, nothing to watch."},
        {"name": "C. Quiz first", "shape": "ask the viewer to guess before each answer", "engagement": "high",
         "teaching_fit": "medium", "accuracy_risk": "low", "feasibility": "medium",
         "verdict": "Rejected: doubles the length; the question line already invites a guess."}],
    "chosen": "A. This is X. This is Y. What's the difference?",
    "hook": "Frame 1: the CONTAINER card is already built; Stick says 'This is a container', then the VM card slams in.",
    "narrative_structure": "Six pairs, each: label slams + 'What's the difference?' (Stick thinks), then the explanation with "
                           "an aha beat; HUD 1/6..6/6; close on a cheat sheet with 'Save this' and 'which pair next?'.",
    "visual_direction": "paper-explainer: warm paper, ink outlines, red = left term, blue = right term, yellow marker on "
                        "the key word; Nunito Black; Lucide-style icons drawn in code; no logos.",
    "narration_approach": "Friendly teacher, senior-engineer accuracy; Chatterbox with per-line emotion (question curious, explanation mature, aha confident; owner-approved samples).",
    "scene_breakdown": [{"title": script[sp["id"]]["title"] if sp["id"] in script else sp["title"],
                         "treatment": sp.get("treatment", "motion"),
                         "effect": sp.get("shot") if sp.get("treatment") == "blender3d" else f"dev_scene:{sp['kind']}",
                         "seconds": seconds(sp), "purpose": purpose(sp)} for sp in board],
    "tools": ["Exposit renderer", "Chatterbox voice", "Blender (2 hero shots)"],
    "decisions": [
        {"key": "template", "choice": "paper-explainer", "reason": "Owner's brief.", "tier": "preference"},
        {"key": "presenter", "choice": "Stick, a stick-figure teacher (cap, lab coat, glasses, telescopic pointer)",
         "reason": "Owner approved (2026-12-08).", "tier": "preference"},
        {"key": "3d", "choice": "S2 container vs VM stacks and S4 one machine -> 5-node cluster in Blender; 2D fallbacks",
         "reason": "Owner's brief.", "tier": "preference"},
        {"key": "sides", "choice": "Left term red, right term blue in every pair (container left, VM right)",
         "reason": "Consistency across pairs.", "tier": "preference"},
        {"key": "sourcing", "choice": "Two wordings softened to match the sources: 'usually needs a load balancer', "
                                      "'Usually, login first, permissions second'", "reason": "sources.md.", "tier": "preference"},
        {"key": "length", "choice": "94.42 s of content (Chatterbox narration), brief target 92 s", "reason": "Owner raised the target (2026-12-11) "
                                    "after the spoken 'What's the difference?' was added to every pair.", "tier": "preference"},
        {"key": "music", "choice": "lofi-uplifting, about 29 dB under the voice", "reason": "Owner's brief (at least 28 dB).",
         "tier": "preference"}],
    "dropoff": [{"where": "pair 3 onwards", "why": "Repetition", "countermeasure": "A different transition into every pair "
                 "(tear, flip, match cut, splat, whip, zoom) and the 1/6..6/6 HUD showing progress"}],
    "experiment": "Does a fixed, repeated format keep viewers through six pairs?",
    "recipes_used": [],
    "template": "paper-explainer",
    "template_reason": "Owner's brief.",
    "effects": ["dev_scene"],
    "effects_reason": "pe_* scenes for intros, explanations and the close; two blender3d hero shots.",
}
(H / "strategy.json").write_text(json.dumps(strategy, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(claims), "claims;", len(strategy["scene_breakdown"]), "scenes;",
      round(sum(s["seconds"] for s in strategy["scene_breakdown"]), 2), "s")
