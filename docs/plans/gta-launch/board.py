"""TechHub Reel: "How do you ship a 212 GB game to millions at midnight?" (the DevOps behind the GTA 6 launch).
Publicly reported facts only (checked 2026-11-27); general techniques framed as how a launch like this works.
No game art, no logos. Template midnight-launch; two Blender shots (S3 network3d, S5 globe3d).
Writes script.json, board.json, research.json and strategy.json next to this file."""
import json, math, sys
from pathlib import Path

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))

S = lambda text, *claims: {"text": text, "claims": list(claims)}
LINES = [
 ("s1", "212 GB at midnight", [S("GTA 6 needs up to two hundred and twelve gigabytes, and Take-Two reported over thirty-two million copies sold before release.", "c1", "c10"),
                               S("So how do you ship that without breaking the internet?", "c3")]),
 ("s2", "Preload window", [S("Step one: preloads opened over a week early, so the bytes could move before launch day.", "c2")]),
 ("s3", "CDN", [S("Downloads like this come from C D Ns: copies cached on edge servers near players.", "c9")]),
 ("s4", "Comcast record", [S("Comcast said the first forty-eight hours of preloads were the largest single event in its network history.", "c4")]),
 ("s5", "Rolling midnight", [S("Step two: stagger the spike.", "c3"),
                             S("The game unlocked at midnight local time, rolling around the planet from New Zealand.", "c3")]),
 ("s6", "Deltas", [S("Step three: ship deltas.", "c5"), S("The first patch was about one gigabyte on PS5, not another two hundred.", "c5")]),
 ("s7", "Licence check", [S("One thing can't be preloaded: the licence check.", "c7"),
                          S("Hours before launch, PlayStation Network struggled, and a downloaded game can still need that check to start.", "c6", "c7")]),
 ("s8", "The lesson", [S("The lesson: move the bytes early, stagger the spike, and find the one dependency everyone hits at once.", "c2", "c3", "c7")]),
 ("s9", "Pipeline", [S("Here's the whole launch pipeline.", "c8"), S("Save it for your next release plan.", "c8")]),
]
script = {"scenes": [{"id": i, "title": t, "sentences": s, "terms": []} for i, t, s in LINES]}

w = lambda x, off=0.0, occ=1: {"word": x, "offset": off, "occurrence": occ}
ML = {"bg": "#0D0B1A", "base": "#26204A", "accent": "#FF8A3D", "glow": "#3DD6D0", "rim": "#FF4F9A", "text": "#F4F1EA"}
# Rolling midnight: region centroids (population-weighted where a country is spread out) and the major city clusters
# that pulse as the line reaches them, in (name, longitude, latitude).
REGIONS = [["New Zealand", 174.0, -40.5], ["Australia & Japan", 144.0, 2.0], ["Middle East", 48.0, 27.0],
           ["Europe", 12.0, 49.0], ["Americas", -88.0, 33.0]]
CITIES = [["Auckland", 174.76, -36.85], ["Sydney", 151.21, -33.87], ["Tokyo", 139.69, 35.69], ["Dubai", 55.27, 25.2],
          ["London", -0.13, 51.51], ["New York", -74.0, 40.71], ["Los Angeles", -118.24, 34.05]]
SC = {
 "s1": dict(kind="ml_hook", rev=3, tout="zoom", focus_out=[540, 1330], sold_at=w("Take-Two"),
            pops=[{"text": "Break the internet?", "at": w("breaking"), "y": 980, "size": 72, "hold": 9}],
            push=[{"at": w("ship", -0.3), "x": 540, "y": 1100, "z": 1.06, "hold": 0.8}],
            cues=[{"at": 0.1, "action": "type"}, {"at": w("two", -0.1), "action": "ticks"}, {"at": w("Take-Two"), "action": "highlight"},
                  {"at": w("thirty-two", -0.1), "action": "ticks"}, {"at": w("So"), "action": "packet"}, {"at": w("ship", -0.3), "action": "whoosh_soft"},
                  {"at": w("ship"), "action": "thud"}, {"at": w("breaking"), "action": "highlight"}],
            objective="Console dots light in a wave across a dark map; 212 GB and 32.5 M roll up; at 00:00 every dot fires at one server, it overloads, freeze-frame on the question"),
 "s2": dict(kind="ml_preload", rev=3, tin="zoom", focus_in=[540, 900], tout="push",
            pops=[{"text": "A week early", "at": w("early,"), "y": 1450, "size": 56}],
            push=[{"at": w("before", -0.2), "x": 540, "y": 800, "z": 1.06, "hold": 1.0}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": 0.4, "action": "ticks"}, {"at": w("preloads"), "action": "packet"},
                  {"at": w("early,"), "action": "highlight"}, {"at": w("before", -0.2), "action": "whoosh_soft"}, {"at": w("launch"), "action": "packet"}],
            objective="Calendar days light one by one as the download bar fills; one traffic curve morphs from a midnight spike to flat on 'before launch day'"),
 "s3": dict(kind="ml_cdn", rev=4, transition="push",
            push=[{"at": w("near", -0.1), "x": 552, "y": 906, "z": 1.45, "hold": 9}],
            cues=[{"at": w("come"), "action": "highlight"}, {"at": w("C"), "action": "packet"}, {"at": w("edge"), "action": "highlight"},
                  {"at": w("near", -0.1), "action": "whoosh_soft"}, {"at": w("near"), "action": "packet"}],
            objective="2D flat map: one origin copies 212 GB to five edges; players light up and pull from their nearest edge (short teal lines); a dashed line to the origin is the slow way"),
 "s4": dict(kind="ml_comcast", rev=3, tin="whip", wipe_out=True,
            push=[{"at": w("largest", -0.2), "x": 560, "y": 760, "z": 1.06, "hold": 1.2}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": w("forty-eight", -0.1), "action": "ticks"}, {"at": w("largest", -0.2), "action": "whoosh_soft"},
                  {"at": w("largest"), "action": "highlight"}],
            objective="'48 h' rolls; the traffic line draws in and breaks through the top of the chart on 'largest'; the source stays small"),
 "s5": dict(treatment="blender3d", shot="globe3d", rev=3, transition="cut", palette=dict(ML, rim="#3DD6D0"),
            params={"texture": str(R / "exposit" / "assets" / "earth" / "day-4096.jpg"),
                    "midnight": {"night_texture": str(R / "exposit" / "assets" / "earth" / "night-4096.jpg"),
                                 "line_angle": -125.0, "sun_offset": 22.0, "start_lon": 178.0, "turn": 305.0, "tilt": 9.0,
                                 "regions": REGIONS, "cities": CITIES}},
            camera={"orbit": 0, "orbit_from": 0, "dolly": 0.45, "distance": 5.95, "elevation": 4, "target": [0, 0, 1.45], "lens": 40},
            labels=[{"text": "Stagger the spike", "x": 0.26, "y": 0.232, "size": 56, "at": w("stagger")}],
            cues=[{"at": 0.05, "action": "rise"}, {"at": w("stagger"), "action": "highlight"}],
            cover=True, cover_t=3.3,
            objective="Blender globe: the Earth turns east under a fixed, thin midnight line; cities pulse and regions unlock in order from New Zealand"),
 "s6": dict(kind="ml_delta", rev=3, tin="mask", focus_in=[540, 900], tout="push",
            pops=[{"text": "Ship deltas", "at": w("deltas."), "y": 1310, "size": 60}],
            push=[{"at": w("patch", -0.2), "x": 620, "y": 800, "z": 1.06, "hold": 1.2}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": 0.1, "action": "ticks"}, {"at": w("deltas."), "action": "highlight"},
                  {"at": w("patch", -0.2), "action": "whoosh_soft"}, {"at": w("patch", 0.2), "action": "ticks"}, {"at": w("another"), "action": "highlight"}],
            objective="The 212 GB block is many tiles; only the changed tiles glow and fly out as the 1.07 GB patch"),
 "s7": dict(kind="ml_licence", rev=3, tin="push", tout="whip", shake_at=w("struggled,"),
            push=[{"at": w("struggled,", -0.3), "x": 640, "y": 900, "z": 1.06, "hold": 1.6}],
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": 0.05, "action": "ticks"}, {"at": w("licence"), "action": "highlight"},
                  {"at": w("struggled,", -0.3), "action": "whoosh_soft"}, {"at": w("struggled,"), "action": "thud"}, {"at": w("need"), "action": "highlight"}],
            objective="The console arrives at 100%, the gate scans, the server flickers red and a spinner waits; the offline-play toggle flips and one console passes"),
 "s8": dict(kind="ml_lesson", rev=3, tin="whip", wipe_out=True,
            cues=[{"at": w("move", -0.05), "action": "thud"}, {"at": w("stagger", -0.05), "action": "thud"}, {"at": w("find", -0.05), "action": "thud"},
                  {"at": w("once."), "action": "highlight"}],
            objective="Three cards slam in on the beat, each linked back to a thumbnail of its earlier scene"),
 "s9": dict(kind="ml_pipeline", rev=3, wipe_in=True, pad_end=1.6,
            cues=[{"at": 0.0, "action": "whoosh_soft"}, {"at": w("pipeline."), "action": "highlight"}, {"at": w("plan."), "action": "soft"},
                  {"at": w("plan.", 0.9), "action": "whoosh_soft"}],
            objective="The pipeline draws itself in time with line 9, then holds for saving"),
}
scenes = []
for s in script["scenes"]:
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut",
          "pad_start": 0.1, "pad_end": 0.15, "tier": "hypothesis", "recipes": [], "reason": "A different layout per line; the picture follows the words."}
    sp.update(SC[s["id"]])
    if sp["treatment"] == "blender3d":
        sp.pop("effect", None)
        sp.setdefault("fallback", None)
        sp.pop("fallback")
    if s["id"] == "s1":
        sp["transition"] = "fade"
    scenes.append(sp)

# The mission HUD: one bar per step that fills as the video advances (from/to: the fill at the scene's first and last
# frame, one unit per step, spread over each step's scenes by duration). The steps match the script; a red
# "The catch" marker lights at S7 (the licence gate).
STEPS = ["1 Preload early", "2 Stagger the spike", "3 Ship deltas", "The catch"]
GROUPS = {"s2": 1, "s3": 1, "s4": 1, "s5": 2, "s6": 3, "s7": 4}


def _dur(sp):
    tm = json.loads((H / "audio" / f"{sp['id']}.timing.json").read_text(encoding="utf-8"))
    return float(sp["pad_start"]) + float(tm["duration"]) + float(sp["pad_end"])


for g in (1, 2, 3, 4):
    members = [sp for sp in scenes if GROUPS.get(sp["id"]) == g]
    total = sum(_dur(sp) for sp in members)
    acc = 0.0
    for sp in members:
        d = _dur(sp)
        sp["hud"] = {"steps": STEPS, "from": round(g - 1 + acc / total, 4), "to": round(g - 1 + (acc + d) / total, 4), "glow": [g], "red": [4]}
        acc += d
for sp in scenes:
    if sp["id"] == "s1":
        sp["hud"] = {"steps": STEPS, "from": 0.0, "to": 0.0, "glow": [], "red": [4]}
    elif sp["id"] in ("s8", "s9"):
        sp["hud"] = {"steps": STEPS, "from": 4.0, "to": 4.0, "glow": [1, 2, 4] if sp["id"] == "s8" else [], "red": [4]}
by = {sp["id"]: sp for sp in scenes}
_s3 = json.loads((H / "audio" / "s3.timing.json").read_text(encoding="utf-8"))      # the HUD tag on "near players"
by["s3"]["hud"]["tag"] = {"text": "Long trip vs short trip", "t": round(by["s3"]["pad_start"] + next(x["s"] for x in _s3["words"] if x["w"] == "near"), 3)}
by["s5"]["hud"]["handoff_out"] = {"from": [540, 1010], "to": [230, 1050]}      # data handoff into S6's first tile
by["s6"]["hud"]["handoff_in"] = {"from": [230, 1050], "to": [175, 615]}
by["s6"]["hud"]["handoff_out"] = {"from": [850, 1150], "to": [110, 900]}       # the player's dot becomes S7's console
by["s7"]["hud"]["handoff_in"] = {"from": [110, 900], "to": [110, 900]}

# S5: the rising tone under the sweep and one unlock chime per city, at the frame its longitude reaches the line
# (the rotation is linear from frame 1 to the last frame, so this is the same moment the overlay pulses).
s5 = by["s5"]
M = s5["params"]["midnight"]
F = max(30, round(round(_dur(s5), 2) * 30))
for nm, lon, _ in M["cities"]:
    j = math.ceil((M["start_lon"] - lon) / M["turn"] * (F - 1) - 1e-9)
    s5["cues"].append({"at": round(max(0, j) / 30, 3), "action": "chime"})

src = lambda title, url, kind="primary": {"title": f"{title} (read 2026-11-27)", "url": url, "kind": kind}
claims = [
 ("c10", "Take-Two's SEC filing (Form 8-K, Exhibit 99.1, 20 November 2026) reported 32.5 million GTA VI units sold pre-release. Sensor Tower had estimated about 17.1 million by midday on 18 November (Reuters).",
  [src("Take-Two Form 8-K, Exhibit 99.1 (SEC)", "https://www.sec.gov/Archives/edgar/data/946581/000162828026075217/exhibit9918k.htm"),
   src("Reuters via Fox 5 NY: Sensor Tower estimate", "https://www.fox5ny.com/news/gta-vi-pulls-estimated-1-84-billion-release-day-more-than-double-gta-vs-launch-record", "secondary"),
   src("Forbes Australia: GTA VI pre-launch revenue", "https://www.forbes.com.au/news/innovation/gta-vi-has-already-banked-1-5-billion-and-it-isnt-out-yet/", "secondary")]),
 ("c1", "Rockstar says the GTA VI pre-load requires up to 212 GB of free space depending on the device; measured PS5 downloads were about 209.8 GB.",
  [src("Rockstar Newswire: Pre-Load Grand Theft Auto VI Now", "https://www.rockstargames.com/newswire/article/89834o94713o21/pre-load-grand-theft-auto-vi-now"),
   src("VICE: How big is GTA 6 on PS5", "https://www.vice.com/en/article/gta-6-download-size-ps5/", "secondary")]),
 ("c2", "Pre-loading opened on 10 November 2026 (moved forward from 12 November), nine days before the 19 November launch.",
  [src("Rockstar Newswire: GTA VI pre-load begins on November 10", "https://www.rockstargames.com/newswire/article/k4ak9okk485712/grand-theft-auto-vi-pre-load-begins-on-november-10")]),
 ("c3", "GTA VI unlocked at midnight local time on 19 November in each region, starting in New Zealand (11:00 UTC on 18 November).",
  [src("Rockstar Support: regional pre-load and release times", "https://support.rockstargames.com/articles/29jV3Cv2cCgvwM1XgtMO5o/grand-theft-auto-vi-regional-pre-load-and-release-times-on-playstation-5-and-xbox-series-x-or-s"),
   src("PC Gamer: GTA 6 release times", "https://www.pcgamer.com/games/grand-theft-auto/gta-6-release-time-date/", "secondary")]),
 ("c4", "Comcast's Chief Network Officer said the first 48 hours of GTA VI pre-loads were the largest single event in Comcast's network history.",
  [src("Newsweek: GTA 6 could break traffic records", "https://www.newsweek.com/entertainment/gta-6-internet-traffic-records-12726270", "secondary")]),
 ("c5", "Patch 01.002.000 (13 November) was about 1.07 GB on PS5.",
  [src("Red Bull: GTA 6 launch updates and patch sizes", "https://www.redbull.com/int-en/gta-6-updates-patch-notes", "secondary")]),
 ("c6", "On 18 November, hours before the unlock, PlayStation Network's status page showed sign-in, Store and gaming service problems; Sony gave no cause.",
  [src("IBTimes UK: PlayStation Network outage hours before GTA 6 launch", "https://www.ibtimes.co.uk/psn-sign-problems-before-gta-6-release-1833247", "secondary")]),
 ("c7", "PS5 digital games are licensed to the PSN account; Console Sharing and Offline Play lets the primary console play them offline, though some content may need online revalidation.",
  [src("PlayStation Support: PS5 Console Sharing and Offline Play", "https://www.playstation.com/en-us/support/account/ps5-console-sharing-offline-play/")]),
 ("c8", "Rockstar hires Build & Release Engineers to automate builds and deployment; postings mention TeamCity or Jenkins and Perforce.",
  [src("Rockstar Games careers (Greenhouse): Build & Release Engineer", "https://job-boards.greenhouse.io/rockstargames/jobs/6269117003")]),
 ("c9", "Large game downloads are served through content delivery networks that cache copies on edge servers near players (general technique, not a statement about Rockstar's systems).",
  [src("Cloudflare: What is a CDN?", "https://www.cloudflare.com/learning/cdn/what-is-a-cdn/")]),
]
research = {"arrangement": "A large console game launch: build and release, origin storage, CDN edges, a pre-load window, a rolling midnight unlock, and a licence check at start (how a launch like this works; not Rockstar's internal architecture).",
            "claims": [{"id": i, "text": t, "sources": s, "confidence": "high" if any(x["kind"] == "primary" for x in s) else "medium"} for i, t, s in claims],
            "model": {"components": [{"id": "build", "kind": "service", "label": "Build & release"}, {"id": "origin", "kind": "service", "label": "Origin"},
                                     {"id": "cdn", "kind": "zone", "label": "CDN edges"}, {"id": "lic", "kind": "service", "label": "Licence check"},
                                     {"id": "player", "kind": "browser", "label": "Player"}],
                      "links": [["build", "origin"], ["origin", "cdn"], ["cdn", "player"], ["player", "lic"]],
                      "steps": [{"n": 1, "text": "Builds are published to an origin.", "components": ["build", "origin"]},
                                {"n": 2, "text": "CDN edges cache copies near players during the pre-load window.", "components": ["origin", "cdn", "player"]},
                                {"n": 3, "text": "At local midnight the game unlocks; starting it needs a licence check.", "components": ["player", "lic"]}]},
            "open_questions": []}
strategy = {
 "audience_profile": "Senior engineers who ship releases and want to see how a very large launch avoids one traffic spike.",
 "learning_objective": "Three launch techniques (pre-load, staggered unlock, deltas) and the one dependency that cannot be pre-loaded.",
 "creative_concept": "A launch-control room in neon lines: one story from 212 GB to the single point of failure, ending on a save-worthy pipeline.",
 "treatments": [{"name": "A. Launch-control diagrams with two 3D shots", "shape": "counter + map, timeline, CDN network (3D), traffic graph, rolling globe (3D), chunk grid, gate, cards, pipeline",
                 "engagement": "high", "teaching_fit": "strong", "accuracy_risk": "low: public facts only", "feasibility": "dev_scene + blender3d", "verdict": "Chosen."},
                {"name": "B. Talking points over stock footage", "shape": "b-roll", "engagement": "medium", "teaching_fit": "weak", "accuracy_risk": "IP risk", "feasibility": "no footage", "verdict": "Rejected: no game art allowed."},
                {"name": "C. One long diagram", "shape": "single pipeline built step by step", "engagement": "medium", "teaching_fit": "good", "accuracy_risk": "low", "feasibility": "easy", "verdict": "Rejected: one layout for 60 s."}],
 "chosen": "A. Launch-control diagrams with two 3D shots",
 "hook": "212 GB counts up; at 00:00 every console fires at one server.",
 "narrative_structure": "The problem; three techniques; the dependency that can't be pre-loaded; the lesson; the pipeline to save.",
 "visual_direction": "midnight-launch: night navy-purple, orange, pink and teal neon lines; no game art, no logos.",
 "narration_approach": "Calm and precise; numbers spoken naturally; PS5 as 'P S five'.",
 "scene_breakdown": [{"title": sp["title"], "treatment": sp["treatment"], "effect": sp.get("shot") or ("dev_scene:" + sp.get("kind", "")),
                      "seconds": 6.5, "purpose": sp["objective"]} for sp in scenes],
 "tools": ["Exposit renderer", "Kokoro voice", "Blender (optional 3D)", "Lucide icons"],
 "decisions": [{"key": "template", "choice": "midnight-launch", "reason": "User's choice; an original control-room look, not the game's style.", "tier": "preference"},
               {"key": "3d", "choice": "two Blender shots: CDN network, rolling-midnight globe", "reason": "Depth explains distribution and time zones.", "tier": "preference"},
               {"key": "honesty", "choice": "public facts only; techniques framed generally", "reason": "Rockstar has not published its infrastructure.", "tier": "preference"},
               {"key": "ip", "choice": "no game art, logos or footage", "reason": "User rule.", "tier": "preference"},
               {"key": "transitions", "choice": "zoom-through, push, whip, wipes, mask", "reason": "A different transition on every cut.", "tier": "preference"}],
 "dropoff": [{"where": "s7 licence check", "why": "Abstract", "countermeasure": "A console visibly waits at a red gate"}],
 "experiment": "Does a news hook framed as an engineering question hold senior viewers?", "recipes_used": [],
 "template": "midnight-launch", "template_reason": "User's choice for this video.",
 "effects": ["dev_scene"], "effects_reason": "2D diagrams (dev_scene) for most lines; two blender3d shots (a treatment, not a motion effect) where depth explains."}
for name, obj in (("script", script), ("board", {"scenes": scenes}), ("research", research), ("strategy", strategy)):
    (H / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes), "scenes;", sum(len(x["text"].split()) for sc in script["scenes"] for x in sc["sentences"]), "words")
