"""TechHub Reel: "AWS re:Invent 2026: everything that matters, in 60 seconds" (cloud-keynote, 9:16).
Facts checked 2026-12-03 (sources.md). Visual story "the governed agent": one agent core; each announcement adds a layer.
Two Blender shots: S3 (layers3d rings) and S6 (device3d chip rack). No logos, no faces, no keynote imagery.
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
LEAD = 0.3                                                 # J-cut: the next line's voice starts 0.3 s before its picture
w = lambda x, off=0.0, occ=1: {"word": x, "offset": off, "occurrence": occ}


def wt(sid, word, occ=1):
    n = 0
    for x in TM[sid]["words"]:
        if norm_word(x["w"]) == norm_word(word):
            n += 1
            if n == occ:
                return (PAD0 if sid == "s1" else 0.0) + x["s"]
    raise KeyError((sid, word))


src = lambda text, at: {"text": text, "at": at}
CK = {"bg": "#0B1626", "base": "#24364F", "accent": "#FF9F1C", "glow": "#3DD6D0", "rim": "#FF9F1C", "text": "#F4F1EA"}
SC = {
 "s1": dict(kind="ck_hook", tout="whip",
            counters=[[5, " keynotes", w("AWS", -0.1)], [2200, "+ sessions", w("re:Invent?", -0.1)]],
            freeze=[{"at": w("days", 0.3), "frames": 7}],
            pops=[{"text": "What actually happened?", "at": w("re:Invent?", 0.5), "y": 1400, "size": 64, "hold": 0.9}],
            push=[{"at": 0.3, "x": 540, "y": 800, "z": 1.05, "hold": 2.6}],
            sources=[src("Source: About Amazon, What is AWS re:Invent", w("days", 0.4))],
            cues=[{"at": 0.25, "action": "whoosh_soft"}, *[{"at": round(0.3 + i * 0.16, 2), "action": "type"} for i in range(5)],
                  {"at": w("five"), "action": "highlight"}, {"at": w("days", 0.3), "action": "thud"},
                  {"at": w("re:Invent?", 0.5), "action": "enter"}, {"at": w("Here's"), "action": "score:swell"},
                  {"at": w("whole"), "action": "whoosh_soft"}],
            objective="A 5-day calendar strip (Mon 30 Nov to Fri 4 Dec) flips in; '5 days' rolls up with a freeze on 'five days'; pop 'What actually happened?'; a bar sweeps 'the whole week, 1 minute'; whip into S2"),
 "s2": dict(kind="ck_model", transition="cut", tin="whip", tout="push", focus_out=[540, 900], status="Announced",
            leaks=[w("Ergo:", 0.1)],
            sources=[src("Source: Amazon Ergo model card, Hugging Face", w("trillion", 0.3))],
            cues=[{"at": w("Ergo:"), "action": "chime"}, {"at": w("open"), "action": "enter"},
                  {"at": w("trillion", -0.1), "action": "type"}, {"at": w("trillion", 0.45), "action": "type"},
                  {"at": w("parameters,", 0.5), "action": "type"}, {"at": w("dollar", -0.1), "action": "type"},
                  {"at": w("tokens.", 0.3), "action": "whoosh_soft"}],
            objective="The core lights up as 'Ergo'; 'open weights' tag and a download arrow; four tiles roll up: 1.1T parameters, 55B active, 1M token context, $1 per 1M input tokens; light leak on the reveal"),
 "s3": dict(treatment="blender3d", shot="layers3d", transition="push", palette=CK,
            params={"keynote": "control", "rings": [{"color": "#F4F1EA", "emit": 1.2, "lock_f": int(30 * wt("s3", "IAM"))},
                                                    {"color": "#FF9F1C", "emit": 1.8, "lock_f": int(30 * wt("s3", "Greenlight"))},
                                                    {"color": "#3DD6D0", "emit": 1.6, "lock_f": int(30 * wt("s3", "Bedrock"))}]},
            fx={"ring_at": [w("IAM"), w("Greenlight"), w("Bedrock")], "rogue_at": w("can't", -0.2), "bypass_at": w("can't")},
            camera={"orbit": 26, "orbit_from": -13, "dolly": 1.4, "distance": 11.5, "elevation": 22, "target": [0, 0, -0.4], "lens": 40},
            sources=[src("Source: AWS What's New + About Amazon, 1 Dec", w("Bedrock", 0.3))],
            cues=[{"at": w("IAM"), "action": "ticks"}, {"at": w("Greenlight"), "action": "ticks"}, {"at": w("Bedrock"), "action": "ticks"},
                  {"at": w("can't", 0.3), "action": "buzz"}, {"at": w("can't"), "action": "highlight"}],
            objective="Blender: three translucent rings lock around the core on their words (identity, rules, spend cap); a red rogue arrow hits the rule fence and bounces off"),
 "s4": dict(kind="ck_security", transition="cut", tin="zoom", focus_in=[540, 950], tout="whip", status="Preview",
            push=[{"at": w("recommends", -0.2), "x": 540, "y": 1150, "z": 1.05, "hold": 1.6}],
            sources=[src("Source: About Amazon, AWS Continuum, 1 Dec", w("validates"))],
            cues=[{"at": w("Continuum,"), "action": "thud"}, {"at": w("finds"), "action": "whoosh_soft"},
                  {"at": w("validates"), "action": "buzz"}, {"at": w("recommends"), "action": "whoosh_soft"}, {"at": w("recommends", 0.5), "action": "chime"}],
            objective="A plain 3-step flow: Find (a scan line) -> Validate (a red flag, risk confirmed) -> Recommend fix (green check): AWS Continuum, Preview"),
 "s5": dict(kind="ck_data", transition="cut", tin="whip", wipe_out=True,
            push=[{"at": w("Athena", -0.2), "x": 300, "y": 950, "z": 1.05, "hold": 2.2}, {"at": w("Aurora", -0.2), "x": 780, "y": 1000, "z": 1.05, "hold": 2.6}],
            sources=[src("Source: About Amazon, Athena, 1 Dec", w("twice", 0.4)), src("Source: About Amazon + SiliconANGLE, 2 Dec", w("safe", 0.1))],
            cues=[{"at": w("DuckDB's"), "action": "whoosh_soft"}, {"at": w("twice"), "action": "highlight"}, {"at": w("twice"), "action": "type"},
                  {"at": w("branch"), "action": "transition"}, {"at": w("safe"), "action": "highlight"}],
            objective="Left: an abstract query bolt speeds an Athena bar to 2x (Preview). Right: an Aurora cylinder splits into a writable branch; an agent tests on the branch while production stays green: safe testing"),
 "s6": dict(treatment="blender3d", shot="device3d", transition="crossfade", palette=CK,
            params={"keynote": "compute", "device": "rack", "chips": [{"in_f": int(30 * wt("s6", "Trainium,"))}, {"in_f": int(30 * wt("s6", "Graviton"))},
                                                                      {"in_f": int(30 * wt("s6", "Nitro,"))}]},
            fx={"chip_at": [w("Trainium,"), w("Graviton"), w("Nitro,")], "gpu_at": w("two", -0.1)},
            camera={"orbit": 24, "orbit_from": -16, "dolly": 1.4, "distance": 8.6, "elevation": 16, "target": [0, 0, 1.8], "lens": 40},
            sources=[src("Source: About Amazon, 1 Dec; GPUs: About Amazon, 26 Aug", w("two", 0.2))],
            cues=[{"at": w("Trainium,", 0.3), "action": "thud"}, {"at": w("Graviton", 0.3), "action": "thud"}, {"at": w("Nitro,", 0.3), "action": "thud"},
                  {"at": w("two", -0.1), "action": "ticks"}],
            objective="Blender: chip slabs labelled Trainium3SR / Graviton5 / Nitro v7 slide into a rack; '+2,000,000 Nvidia GPUs' rolls up, '2027-28'"),
 "s7": dict(kind="ck_partners", transition="cut", tin="mask", focus_in=[540, 820], wipe_out=True, s_openai="Announced", s_claude="Announced",
            sources=[src("Source: About Amazon re:Invent briefing, 2 Dec", w("OpenAI's", 0.4))],
            cues=[{"at": w("OpenAI's", -0.2), "action": "whoosh_soft"}, {"at": w("OpenAI's", 0.3), "action": "thud"},
                  {"at": w("Claude", -0.2), "action": "whoosh_soft"}, {"at": w("Claude", 0.3), "action": "thud"}, {"at": w("on-premises.", 0.3), "action": "soft"}],
            objective="Two partner cards dock to the core: OpenAI cyber security models on AWS; Anthropic Claude on-premises via AWS AI Factories, a building whose doors close: inside your data center"),
 "s8": dict(kind="ck_pattern", transition="cut", wipe_in=True,
            freeze=[{"at": w("guardrails", 0.35), "frames": 7}], leaks=[w("building")],
            cues=[{"at": 0.2, "action": "whoosh_soft"}, {"at": w("betting"), "action": "soft"}, {"at": w("guardrails"), "action": "highlight"},
                  {"at": w("guardrails", 0.35), "action": "thud"}, {"at": w("guardrails"), "action": "score:major"}],
            objective="The camera pulls back: the core wrapped in six layers (model, control, security, data, compute, partners); 'Don't trust the model. Build the guardrails.' with a freeze on 'guardrails'"),
 "s9": dict(kind="ck_summary", transition="slide", pad_end=0.6,
            cues=[{"at": 0.3, "action": "score:fade"}, {"at": w("Here's"), "action": "whoosh_soft"},
                  *[{"at": round(wt("s9", "Here's") + i * 0.3, 2), "action": "packet"} for i in range(6)], {"at": w("Save"), "action": "soft"}],
            objective="One-page infographic: re:Invent 2026, six rows with product names and status chips, drawn with line 9; holds about 2 s"),
}

scenes = []
for s in script["scenes"]:
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut",
          "pad_start": PAD0 if s["id"] == "s1" else 0.0, "pad_end": 0.15, "tier": "hypothesis", "recipes": [], "reason": "The governed agent: each line adds one layer."}
    sp.update(SC[s["id"]])
    if sp["treatment"] == "blender3d":
        sp.pop("effect", None)
    if s["id"] == "s1":
        sp["transition"] = "fade"
    scenes.append(sp)

# J/L-cuts: from S2 on, each scene's voice starts LEAD s before its picture (inside the previous scene's end padding,
# which is raised to at least LEAD + 0.1 s so lines never overlap)
for prev, sp in zip(scenes, scenes[1:]):
    sp["audio_lead"] = LEAD
    prev["pad_end"] = max(float(prev["pad_end"]), LEAD + 0.02)

# Beat-synced cuts (96 BPM, the score's tempo): a cut moves onto the beat grid when within 0.15 s of it
BEAT = 60 / 96
t_abs = 0.0
for sp in scenes:
    d = float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])
    end = t_abs + d
    nb = round(end / BEAT) * BEAT
    if sp["id"] != "s9" and abs(nb - end) <= 0.15 and float(sp["pad_end"]) + (nb - end) >= LEAD + 0.02:
        sp["pad_end"] = round(float(sp["pad_end"]) + (nb - end), 3)
        sp["beat_cut"] = True
        end = nb
    t_abs = end

# HUD: Model / Control / Security / Data / Compute / Partners; S1 sits before step 1, S8-S9 show it full
STEPS = ["Model", "Control", "Security", "Data", "Compute", "Partners"]
GROUP = {"s2": 1, "s3": 2, "s4": 3, "s5": 4, "s6": 5, "s7": 6}
for sp in scenes:
    g = GROUP.get(sp["id"])
    if g:
        sp["hud"] = {"steps": STEPS, "from": g - 1, "to": g, "glow": [g]}
    elif sp["id"] == "s1":
        sp["hud"] = {"steps": STEPS, "from": 0.0, "to": 0.0, "glow": []}
    else:
        sp["hud"] = {"steps": STEPS, "from": 6.0, "to": 6.0, "glow": []}


def _dur(sp):
    return float(sp["pad_start"]) + float(TM[sp["id"]]["duration"]) + float(sp["pad_end"])


S = lambda title, url, kind="secondary": {"title": f"{title} (read 2026-12-03)", "url": url, "kind": kind}
BRIEF = S("About Amazon: 2026 AWS re:Invent News Briefing", "https://www.aboutamazon.com/news/aws/aws-re-invent-2026-ai-news-updates", "primary")
claims = [
 ("c1", "AWS re:Invent 2026 ran November 30 to December 4 in Las Vegas, with five keynotes and more than 2,200 sessions.", [S("About Amazon: re:Invent 2026 news", "https://www.aboutamazon.com/aws-reinvent-news-updates", "primary"),
   S("About Amazon: What is AWS re:Invent (five keynotes, more than 2,200 sessions)", "https://www.aboutamazon.com/news/aws/what-is-aws-reinvent", "primary")]),
 ("c2", "Amazon Ergo: open-weights model for software engineering and agentic workflows; 1.1T total parameters (MoE), 55B active, 1M-token context; on Hugging Face and Amazon Bedrock at $1 / $3 per million input / output tokens.",
  [S("Hugging Face: Amazon-FMR/Ergo model card", "https://huggingface.co/Amazon-FMR/Ergo", "primary"), S("AWS: Amazon Ergo product page", "https://aws.amazon.com/products/ergo", "primary")]),
 ("c3", "IAM agent and workload identity (preview): each agent or workload gets its own identity building on existing IAM roles.",
  [S("AWS What's New: IAM agent and workload identity (preview)", "https://aws.amazon.com/about-aws/whats-new/2026/12/aws-iam-agent-workload-identity/", "primary")]),
 ("c4", "AWS Greenlight (preview): an automated reasoning service that turns natural-language rules into deterministic rules enforced outside the agent.",
  [S("About Amazon: AWS Greenlight", "https://www.aboutamazon.com/news/aws/aws-greenlight-automated-reasoning-ai-agents", "primary")]),
 ("c5", "Amazon Bedrock Gateway and smart routing, both in gated preview: dollar limits per user, group or IAM role.",
  [S("About Amazon: Bedrock Gateway and smart routing", "https://www.aboutamazon.com/news/aws/amazon-bedrock-gateway-smart-routing-reduced-ai-costs", "primary")]),
 ("c6", "AWS Continuum (new capabilities in preview): it finds and validates security risks, and recommends fixes or gives actionable next steps where human approval is needed; customers can give it more autonomy.",
  [S("About Amazon: AWS Continuum, 1 Dec 2026", "https://www.aboutamazon.com/news/aws/aws-continuum-end-to-end-security-ai-agents", "primary"), BRIEF]),
 ("c7", "DuckLabs, the team that created DuckDB, is now part of AWS. Athena on DuckDB (preview) runs queries up to twice as fast as the previous Athena engine (engine version 3); the 100 GB condition applies only to the up-to-50% cost saving.",
  [S("About Amazon: Athena on DuckDB", "https://www.aboutamazon.com/news/aws/amazon-athena-duckdb-faster-analytics-queries", "primary")]),
 ("c8", "Amazon Aurora PostgreSQL database branching (preview) creates isolated, writable copies of a production database for testing. (Press, not narrated: creation in about a minute, copy-on-write.)",
  [BRIEF, S("SiliconANGLE: Aurora features for AI agents", "https://siliconangle.com/2026/12/02/aws-adds-four-features-that-adapt-the-aurora-database-to-the-demands-of-ai-agents/")]),
 ("c9", "About Amazon (1 Dec 2026): 'Trainium3SR is available today in limited preview'; six new Graviton5 instances and Nitro v7 were announced with no availability status (shown as \"Announced\").",
  [S("About Amazon: Trainium3SR, 1 Dec 2026", "https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip", "primary")]),
 ("c10", "Partners: AWS's OpenAI page lists OpenAI's cyber security models on Amazon Bedrock, 'Daybreak Red: GPT-6 Cyber' and 'Daybreak Blue: GPT-6 Sol' / 'GPT-6 Luna', each noting 'Requires enrollment in Daybreak access' (no GA or preview label; shown as 'Announced'). About Amazon (2 Dec 2026): 'For the first time, Claude models are available on-premises in AWS AI Factories, through Amazon Bedrock' (no GA or preview label; shown as 'Announced').",
  [S("AWS: OpenAI on Amazon Bedrock", "https://aws.amazon.com/bedrock/openai/", "primary"),
   S("About Amazon: AWS and Anthropic bring Claude on-premises via AI Factories, 2 Dec 2026", "https://www.aboutamazon.com/news/aws/aws-anthropic-claude-on-premises-managed-agents", "primary")]),
 ("c12", "About Amazon (26 Aug 2026): 'AWS will deploy 2 million additional NVIDIA GPUs across its global infrastructure in 2027-2028.' Announced before re:Invent; included as compute context.",
  [S("About Amazon: AWS and NVIDIA expand partnership, 26 Aug 2026", "https://www.aboutamazon.com/news/aws/aws-nvidia-2-million-gpus-ai", "primary")]),
 ("c13", "The video's own interpretation, not a reported fact: taken together, the announcements in c3-c6 put controls (identity, rules, spend limits, security checks) around agents rather than relying on model behaviour.", [BRIEF]),
]
research = {"arrangement": "One agent core; each announcement group adds a layer: model, control, security, data, compute, partners.",
            "claims": [{"id": i, "text": t, "sources": s, "confidence": "high" if any(x["kind"] == "primary" for x in s) else "medium"} for i, t, s in claims],
            "model": {"components": [{"id": "core", "kind": "service", "label": "Agent"}, {"id": "control", "kind": "service", "label": "Control"},
                                     {"id": "data", "kind": "service", "label": "Data"}],
                      "links": [["core", "control"], ["core", "data"]],
                      "steps": [{"n": 1, "text": "Controls wrap the agent.", "components": ["core", "control"]},
                                {"n": 2, "text": "Data services serve the agent.", "components": ["core", "data"]}]},
            "open_questions": []}
strategy = {
 "audience_profile": "Engineers who want the re:Invent 2026 announcements that matter, with their status, in one minute.",
 "learning_objective": "Name the main announcements by group, know which are GA / preview / coming, and see the common pattern (controls around agents).",
 "creative_concept": "The governed agent: one glowing agent core; every announcement adds a layer around it until the full picture is built.",
 "treatments": [{"name": "A. The governed agent", "shape": "one core, layers added scene by scene, a one-page summary", "engagement": "high", "teaching_fit": "strong",
                 "accuracy_risk": "low: status chips on every product", "feasibility": "dev_scene + two blender3d", "verdict": "Chosen."},
                {"name": "B. Keynote stage recap", "shape": "photos of speakers", "engagement": "medium", "teaching_fit": "weak",
                 "accuracy_risk": "rights: no keynote imagery", "feasibility": "not allowed", "verdict": "Rejected."},
                {"name": "C. List of headlines", "shape": "text cards", "engagement": "low", "teaching_fit": "medium", "accuracy_risk": "low", "feasibility": "easy", "verdict": "Rejected."}],
 "chosen": "A. The governed agent",
 "hook": "A 5-day calendar strip flips in: what actually happened in five days at re:Invent?",
 "narrative_structure": "Hook; model; control; security; data; compute; partners; pattern; one-page summary to save.",
 "visual_direction": "cloud-keynote: navy dotted grid, amber highlights, cyan data, status chips (green GA, amber-outline preview, grey coming); no logos.",
 "narration_approach": "Calm and precise; every preview called a preview.",
 "scene_breakdown": [{"title": sp["title"], "treatment": sp["treatment"], "effect": sp.get("shot") or ("dev_scene:" + sp.get("kind", "")),
                      "seconds": round(_dur(sp), 1), "purpose": sp["objective"]} for sp in scenes],
 "tools": ["Exposit renderer", "Kokoro voice", "Blender (optional 3D)"],
 "decisions": [{"key": "template", "choice": "cloud-keynote", "reason": "User's choice.", "tier": "preference"},
               {"key": "3d", "choice": "two Blender shots (S3 rings, S6 chip rack)", "reason": "User's limit: two.", "tier": "preference"},
               {"key": "neutral", "choice": "status chip on every product; statuses spoken for previews; every sentence cites its claim", "reason": "User rule.", "tier": "preference"},
               {"key": "music", "choice": "generated score, uplifting (D major, 96 BPM), restrained", "reason": "User's choice.", "tier": "preference"},
               {"key": "status", "choice": "chips: GA only where an official page says GA; 'Announced' where no status is stated", "reason": "User rule: never call a preview launched.", "tier": "preference"}],
 "dropoff": [{"where": "s6 compute", "why": "Hardware names", "countermeasure": "Chips slide in on their words; the GPU counter rolls up"}],
 "experiment": "Does a layered single-picture recap hold viewers through a 60-second announcement list?", "recipes_used": [],
 "template": "cloud-keynote", "template_reason": "User's choice for this video.",
 "effects": ["dev_scene"], "effects_reason": "2D scenes (dev_scene) for most lines; two blender3d shots (a treatment, not a motion effect) for depth."}
for name, obj in (("board", {"scenes": scenes}), ("research", research), ("strategy", strategy)):
    (H / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes), "scenes;", round(sum(_dur(sp) for sp in scenes), 2), "s before the end slide")
