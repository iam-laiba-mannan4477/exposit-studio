"""TechHub Reel: "What's the difference? DevOps & system design, part 1" (paper-explainer, 9:16).
Six pairs, each as an intro scene (label slam left -> label slam right -> Stick thinks) and an explanation scene (a
whoosh push-in; Stick points at the exact element; "aha" on the key line), then the cheat-sheet close.
S2 (container vs VM stacks) and S4 (one machine -> a 5-node cluster) are Blender hero shots with 2D fallbacks
(pe_explain). Facts: sources.md. No logos. Writes board.json. Run narrate.py first."""
import json, sys
from pathlib import Path

H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit.render.engine import norm_word

script = json.loads((H / "script.json").read_text(encoding="utf-8"))
TM = {s["id"]: json.loads((H / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8")) for s in script["scenes"]}
w = lambda x, off=0.0, occ=1: {"word": x, "offset": off, "occurrence": occ}
def T(t, struct):
    """A fixed time that is not tied to a spoken word (scene structure); the sync check lists it as exempt."""
    return {"t": round(t, 3), "struct": struct}


def term(sid, k):
    """The first word of the k-th term in "This is (a|an) X": the word the label slam lands on."""
    ws, n = TM[sid]["words"], 0
    for i, x in enumerate(ws):
        if norm_word(x["w"]) == "this":
            n += 1
            if n == k:
                j = i + 2 + (norm_word(ws[i + 2]["w"]) in ("a", "an"))
                occ = sum(1 for y in ws[:j + 1] if norm_word(y["w"]) == norm_word(ws[j]["w"]))
                return ws[j]["w"], occ
    raise KeyError((sid, k))

PAD = {"intro": (0.2, 0.6), "explain": (0.1, 0.3), "s1": (0.2, 0.3), "close": (0.2, 0.9)}


def pad_of(sid):
    return PAD["s1"] if sid == "s1" else PAD["close"] if sid == "s13" else PAD["intro"] if int(sid[1:]) % 2 == 1 else PAD["explain"]


def wt(sid, word, occ=1, off=0.0):
    n = 0
    for x in TM[sid]["words"]:
        if norm_word(x["w"]) == norm_word(word):
            n += 1
            if n == occ:
                return pad_of(sid)[0] + x["s"] + off
    raise KeyError((sid, word))


def dur(sid):
    p0, p1 = pad_of(sid)
    return p0 + TM[sid]["duration"] + p1


def kin(at, text, hot):
    return {"at": at, "text": text, "hot": hot}


def intro(sid, pair, termL, termR, x0, hotL, hotR, spoken_q=False, start="idle", ptin=None, tin=None, match_in=False):
    """label slam left -> label slam right -> think ("WHAT'S THE DIFFERENCE?") -> whoosh out."""
    (wl, ol), (wr, orr) = term(sid, 1), term(sid, 2)           # every action lands on the term's first spoken word
    q = w("What's") if spoken_q else T(dur(sid) - PAD["intro"][1] + 0.02, "question after the voice")
    qa_ = (lambda off: w("What's", off)) if spoken_q else (lambda off: q)
    sp = dict(kind="pe_intro", pair=pair, pad_start=pad_of(sid)[0], pad_end=pad_of(sid)[1],
              ev={"lslam": w(wl, 0, ol), "rslam": w(wr, 0, orr)},
              kin=[kin(w(wl, 0, ol), termL, hotL), kin(w(wr, 0, orr), termR, hotR),
                   kin(q, "WHAT'S THE DIFFERENCE?", "DIFFERENCE?")],
              stick={"x": x0, "start": start, "acts": [
                  {"at": w(wl, -0.1, ol), "pose": "explain-pointer", "aim": "L:panel"},      # "This is <X>": the pointer lands on panel X
                  {"at": w("This", -0.1, 2), "hop": x0 + 70, "dur": 0.36},
                  {"at": w(wr, -0.1, orr), "pose": "explain-pointer", "aim": "R:panel"},     # "This is <Y>": it moves to panel Y
                  {"at": qa_(-0.1), "pose": "explain-pointer", "aim": "M:panel"}]},          # "What's the difference?": back to the middle
              pe_hud={"done_at": None},
              cues=[{"at": w(wl, 0, ol), "action": "pen"}, {"at": w(wr, 0, orr), "action": "pen"},
                    {"at": w(wl, 0, ol), "action": "pop"}, {"at": w(wr, 0, orr), "action": "pop"}, {"at": q, "action": "hmm"},
                    {"at": T(dur(sid) - 0.3, "transition out"), "action": "transition"}])
    if ptin:
        sp["ptin"] = ptin
    if tin:
        sp["tin"] = tin
    if match_in:
        sp["match_in"] = True
    return sp


def explain(sid, pair, x0, ev, kins, acts, aha_at, ptout=None, tout=None):
    for a in acts:                                   # a hop cued before the cut starts just after it (no mid-air first frame)
        if "hop" in a and "word" in a["at"]:
            at = a["at"]
            if wt(sid, at["word"], at.get("occurrence", 1), at.get("offset", 0.0)) < 0.15:
                a["at"] = dict(T(0.15, "first-frame clamp: Stick starts on the ground"), w=at["word"], occ=at.get("occurrence", 1))
    cues = [{"at": k["at"], "action": "pop"} for k in kins] + [{"at": aha_at, "action": "ding"}]
    done = dur(sid) - 0.75
    cues.append({"at": T(done, "end-of-scene highlight"), "action": "highlight"})
    if ptout:
        cues.append({"at": T(dur(sid) - 0.42, "transition out"), "action": {"tear": "tear", "flip": "flip", "splat": "splat"}[ptout]})
    if tout:
        cues.append({"at": T(dur(sid) - 0.36, "transition out"), "action": "transition"})
    sp = dict(kind="pe_explain", pair=pair, pad_start=pad_of(sid)[0], pad_end=pad_of(sid)[1],
              ev=ev, kin=kins, stick={"x": x0, "start": "think", "acts": acts}, pe_hud={"done_at": T(done, "end-of-scene HUD tick")}, cues=cues)
    if ptout:
        sp["ptout"] = ptout
    if tout:
        sp["tout"] = tout
    return sp


X0 = 790                                    # Stick stands right of centre; the kinetic text is on his left
SC = {}
SC["s1"] = intro("s1", 1, "A CONTAINER", "A VIRTUAL MACHINE", X0, "CONTAINER", "VIRTUAL MACHINE", spoken_q=True)
SC["s1"]["cues"] = [{"at": T(0.0, "music starts"), "action": "score:sec:pulse"}] + SC["s1"]["cues"]
SC["s1"]["ev"]["lslam"] = T(-1.2, "hook: the card is built on frame 1")            # the hook: the CONTAINER card and its stack are complete on frame 1
SC["s1"]["cues"] = [q for q in SC["s1"]["cues"] if not (q["action"] == "pen" and q["at"] == SC["s1"]["kin"][0]["at"])]
SC["s2"] = explain("s2", 1, X0 + 70,
                   ev={"full": w("full"), "virtual": w("own"), "shares": w("shares"), "seconds": w("starts"), "note": w("kernel."), "note_end": w("starts", -0.1)},
                   kins=[kin(w("full"), "FULL OPERATING SYSTEM", "FULL"), kin(w("own"), "ITS OWN KERNEL", "KERNEL"),
                         kin(w("shares"), "SHARES THE HOST'S KERNEL", "KERNEL"), kin(w("lighter"), "LIGHTER", "LIGHTER"),
                         kin(w("starts"), "STARTS IN SECONDS", "SECONDS")],
                   acts=[{"at": w("full", -0.1), "pose": "explain-pointer", "aim": "R:guestos"},
                         {"at": w("own", -0.1), "pose": "explain-pointer", "aim": "R:guestos"},
                         {"at": w("container", -0.1), "hop": X0 - 60, "dur": 0.36},
                         {"at": w("shares", -0.1), "pose": "aha"},
                         {"at": w("kernel,", -0.1, 2), "pose": "explain-pointer", "aim": "L:kernel"},   # the HOST kernel (2nd "kernel"; the 1st is the VM's own)
                         {"at": w("starts", -0.1), "pose": "explain-pointer", "aim": "L:watch"}],
                   aha_at=w("shares"), ptout="tear")
SC["s2"]["note"] = "kernel = the core of the operating system"     # on screen only, the first time "kernel" is spoken
SC["s3"] = intro("s3", 2, "DOCKER", "KUBERNETES", X0 - 60, "DOCKER", "KUBERNETES", start="explain-pointer", ptin="tear", spoken_q=True)
SC["s4"] = explain("s4", 2, X0 + 10,
                   ev={"builds": w("builds"), "runs": w("runs"), "scheduling": w("scheduling,"), "scaling": w("scaling"),
                       "restarting": w("restarting")},
                   kins=[kin(w("builds"), "BUILDS AND RUNS", "BUILDS RUNS"), kin(w("many"), "MANY MACHINES", "MANY"),
                         kin(w("scheduling,"), "SCHEDULING", "SCHEDULING"), kin(w("scaling"), "SCALING", "SCALING"),
                         kin(w("restarting"), "RESTARTING", "RESTARTING")],
                   acts=[{"at": w("Docker", -0.1), "hop": X0 - 60, "dur": 0.34},
                         {"at": w("builds", -0.1), "pose": "explain-pointer", "aim": "L:image"},
                         {"at": w("runs", -0.1), "pose": "explain-pointer", "aim": "L:machine"},
                         {"at": w("Kubernetes", -0.1), "hop": X0 + 70, "dur": 0.36},
                         {"at": w("many", -0.1), "pose": "aha"},
                         {"at": w("scheduling,", -0.1), "pose": "explain-pointer", "aim": "R:nodes"},
                         {"at": w("scaling", -0.1), "pose": "explain-pointer", "aim": "R:counter"},
                         {"at": w("restarting", -0.1), "pose": "explain-pointer", "aim": "R:fail"}],
                   aha_at=w("many"), ptout="flip")
SC["s5"] = intro("s5", 3, "VERTICAL SCALING", "HORIZONTAL SCALING", X0, "VERTICAL", "HORIZONTAL", start="explain-pointer", ptin="flip", spoken_q=True)
SC["s6"] = explain("s6", 3, X0 + 70,
                   ev={"CPU": w("CPU"), "adds": w("adds"), "ceiling": w("ceiling."), "load": w("load")},
                   kins=[kin(w("more"), "MORE CPU AND MEMORY", "CPU MEMORY"), kin(w("adds"), "ADDS MORE SERVERS", "SERVERS"),
                         kin(w("hits"), "HITS A CEILING", "CEILING"), kin(w("needs"), "USUALLY A LOAD BALANCER", "LOAD BALANCER")],
                   acts=[{"at": w("Vertical", -0.1), "hop": X0 - 40, "dur": 0.34},
                         {"at": w("CPU", -0.1), "pose": "explain-pointer", "aim": "L:bars"},
                         {"at": w("Horizontal", -0.1), "hop": X0 + 60, "dur": 0.36},
                         {"at": w("adds", -0.1), "pose": "explain-pointer", "aim": "R:servers"},
                         {"at": w("hits", -0.1), "pose": "aha"},
                         {"at": w("load", -0.1), "pose": "explain-pointer", "aim": "R:lb"}],
                   aha_at=w("hits"))
SC["s7"] = intro("s7", 4, "A LOAD BALANCER", "AN API GATEWAY", X0 - 40, "LOAD BALANCER", "API GATEWAY", start="explain-pointer", match_in=True, spoken_q=True)
SC["s8"] = explain("s8", 4, X0 + 30,
                   ev={"front": w("front"), "authentication": w("authentication,"), "rate": w("rate"), "routing": w("routing")},
                   kins=[kin(w("spreads"), "SPREADS TRAFFIC", "SPREADS"), kin(w("front"), "THE FRONT DOOR", "FRONT DOOR"),
                         kin(w("authentication,"), "AUTHENTICATION", "AUTHENTICATION"), kin(w("rate"), "RATE LIMITS", "RATE LIMITS"),
                         kin(w("routing"), "ROUTING", "ROUTING")],
                   acts=[{"at": w("A", -0.1), "hop": X0 - 40, "dur": 0.34},
                         {"at": w("spreads", -0.1), "pose": "explain-pointer", "aim": "L:servers"},
                         {"at": w("gateway", -0.1), "hop": X0 + 60, "dur": 0.36},
                         {"at": w("front", -0.1), "pose": "aha"},
                         {"at": w("authentication,", -0.1), "pose": "explain-pointer", "aim": "R:key"},
                         {"at": w("rate", -0.1), "pose": "explain-pointer", "aim": "R:gauge"},
                         {"at": w("routing", -0.1), "pose": "explain-pointer", "aim": "R:routes"}],
                   aha_at=w("front"), ptout="splat")
SC["s9"] = intro("s9", 5, "AUTHENTICATION", "AUTHORIZATION", X0, "AUTHENTICATION", "AUTHORIZATION", start="explain-pointer", ptin="splat", spoken_q=True)
SC["s10"] = explain("s10", 5, X0 + 70,
                    ev={"who": w("who"), "allowed": w("allowed"), "identity": w("identity."), "permissions": w("permissions.")},
                    kins=[kin(w("who"), "WHO YOU ARE", "WHO"), kin(w("what"), "WHAT YOU'RE ALLOWED", "ALLOWED"),
                          kin(w("checks"), "CHECKS IDENTITY", "IDENTITY"), kin(w("checks", 0, 2), "CHECKS PERMISSIONS", "PERMISSIONS")],
                    acts=[{"at": w("Authentication", -0.1), "hop": X0 - 50, "dur": 0.34},
                          {"at": w("asks", -0.1), "pose": "explain-pointer", "aim": "L:scanner"},
                          {"at": w("Authorization", -0.1), "hop": X0 + 60, "dur": 0.36},
                          {"at": w("asks", -0.1, 2), "pose": "explain-pointer", "aim": "R:locked"},
                          {"at": w("One", -0.1), "pose": "aha"}],
                    aha_at=w("One"), tout="whip")
SC["s11"] = intro("s11", 6, "LATENCY", "THROUGHPUT", X0, "LATENCY", "THROUGHPUT", start="aha", tin="whip", spoken_q=True)
SC["s12"] = explain("s12", 6, X0 + 70,
                    ev={"other": w("other")},
                    kins=[kin(w("how"), "HOW LONG IT TAKES", "LONG"), kin(w("how", 0, 2), "REQUESTS PER SECOND", "REQUESTS"),
                          kin(w("trip"), "TRIP TIME", "TRIP"), kin(w("cars"), "CARS GET THROUGH", "CARS")],
                    acts=[{"at": w("Latency", -0.1), "hop": X0 - 50, "dur": 0.34},
                          {"at": w("how", -0.1), "pose": "explain-pointer", "aim": "L:watch"},
                          {"at": w("Throughput", -0.1), "hop": X0 + 60, "dur": 0.36},
                          {"at": w("many", -0.1), "pose": "explain-pointer", "aim": "R:meter"},
                          {"at": w("trip", -0.1), "pose": "aha"},
                          {"at": w("other", -0.1), "pose": "explain-pointer", "aim": "R:lanes"}],
                    aha_at=w("trip"), tout="zoom")
SC["s13"] = dict(kind="pe_close", pair=7, pad_start=pad_of("s13")[0], pad_end=pad_of("s13")[1], tin="zoom", focus_in=[540, 640],
                 ev={"grid": T(-0.25, "close: the grid opens with the scene"), "save": w("Save")},
                 kin=[kin(w("Save"), "SAVE THIS", "SAVE"), kin(w("which"), "WHICH PAIR NEXT?", "NEXT?")],
                 stick={"x": X0, "start": "idle", "acts": [{"at": w("Six", -0.1), "pose": "explain", "aim": [600, 700]},
                                                             {"at": w("Save", -0.1), "pose": "thumbs-up"}]},
                 cues=[*[{"at": T(max(0.02, -0.05 + 0.09 * i), "close: grid pops as the scene opens"), "action": "pop"} for i in range(6)], {"at": w("Save"), "action": "ding"},
                       {"at": w("which"), "action": "pop"}, {"at": T(dur("s13") - 1.2, "music ending"), "action": "score:sec:end"}])

# Blender hero shots (S2, S4): the 2D pe_explain above is their fallback; labels are drawn by paperexp.shot_overlay
B = {"bg": "#F7F1E3", "base": "#FFFDF7", "accent": "#E5484D", "glow": "#FFD43B", "rim": "#2F6FEB", "text": "#1B1A17"}
import land
# a Blender frame cue starts early by its keyframe lead, so the change is half visible TARGET s from its word
fr = lambda sid, word, occ=1, off=0.0, p="": int(round((wt(sid, word, occ, land.TARGET) - land.FRAME3D[p] / 30) * 30))
BL = {
 "s2": dict(shot="vmstack3d", palette=B,
            params={"place": {"dy": -380.0, "s": 1.3}, "paper": {"labels": [         # every layer named, as on the 2D card
                {"anchor": "ct_hw", "text": "Hardware", "size": 22, "color": "#E5484D"},
                {"anchor": "ct_os", "text": "Host OS + kernel", "size": 22, "color": "#E5484D"},
                {"anchor": "ct_rt", "text": "Container runtime", "size": 22, "color": "#E5484D"},
                {"anchor": "ct_apps", "text": "App ×3", "size": 22, "color": "#E5484D"},
                {"anchor": "vm_hw", "text": "Hardware", "size": 22, "color": "#2F6FEB"},
                {"anchor": "vm_hv", "text": "Hypervisor", "size": 22, "color": "#2F6FEB"},
                {"anchor": "vm_os", "text": "Guest OS ×3", "size": 22, "until": w("shares", 0.6), "color": "#2F6FEB"}]},
                    "dissolve_f": fr("s2", "shares", p="dissolve_f"), "glow_f": fr("s2", "kernel,", 2, p="glow_f")},
            camera={"orbit": 40, "orbit_from": -20, "dolly": 0.6, "distance": 12.5, "elevation": 22, "target": [0, 0, 1.55], "lens": 40},
            objective="Blender: two layered stacks side by side, camera orbits ~40 deg: left (container) Hardware -> Host OS + kernel -> runtime -> 3 apps; right (VM) Hardware -> Hypervisor -> 3 x (Guest OS + App). On 'shares' the guest-OS slabs dissolve and the one kernel slab glows; on 'starts in seconds' a stopwatch race (skia) - the container finishes first."),
 "s4": dict(shot="cluster3d", palette=B,
            params={"place": {"dy": -330.0}, "paper": {"labels": [
                {"anchor": "machine", "text": "One machine", "at": w("builds"), "until": w("Kubernetes"), "color": "#E5484D"},
                {"anchor": "cluster", "text": "Five nodes", "at": w("many"), "until": w("scaling"), "color": "#2F6FEB"},
                {"anchor": "counter", "text": "Replicas: 3 to 5", "at": w("scaling"), "until": w("restarting"), "color": "#2F6FEB"},
                {"anchor": "fail", "text": "Node down: pod moved", "at": w("restarting"), "color": "#E5484D"}]},
                    "pop_f": [fr("s4", "builds", p="pop_f"), fr("s4", "runs", p="pop_f"), fr("s4", "containers.", p="pop_f")],
                    "pull_f": fr("s4", "Kubernetes", p="pull_f"), "sched_f": fr("s4", "scheduling,", p="sched_f"), "scale_f": fr("s4", "scaling", p="scale_f"),
                    "fail_f": fr("s4", "restarting", p="fail_f")},
            camera={"orbit": 70, "orbit_from": -15, "dolly": -7.0, "distance": 7.0, "elevation": 26, "target": [0, 0, 0.7], "lens": 40},
            objective="Blender: one box (a machine) with containers popping in on 'builds and runs'; the camera pulls back and orbits to reveal a 5-node cluster; pods are scheduled onto nodes; a replica counter 3 -> 5 on 'scaling'; a node turns red and fails, its pod arcs to another node (rescheduled)."),
}

SYNC3D = {  # the frame cues inside the Blender shots, with the word each one is cued on
 "s2": [{"what": "3D: guest OS dissolves", "param": "dissolve_f", "frame": BL["s2"]["params"]["dissolve_f"], "word": "shares", "occ": 1},
        {"what": "3D: kernel glows", "param": "glow_f", "frame": BL["s2"]["params"]["glow_f"], "word": "kernel,", "occ": 2}],
 "s4": [{"what": "3D: container pops", "param": "pop_f", "frame": BL["s4"]["params"]["pop_f"][0], "word": "builds", "occ": 1},
        {"what": "3D: container pops", "param": "pop_f", "frame": BL["s4"]["params"]["pop_f"][1], "word": "runs", "occ": 1},
        {"what": "3D: container pops", "param": "pop_f", "frame": BL["s4"]["params"]["pop_f"][2], "word": "containers.", "occ": 1},
        {"what": "3D: camera pulls back", "param": "pull_f", "frame": BL["s4"]["params"]["pull_f"], "word": "Kubernetes", "occ": 1, "pose": True},
        {"what": "3D: pods scheduled", "param": "sched_f", "frame": BL["s4"]["params"]["sched_f"], "word": "scheduling,", "occ": 1},
        {"what": "3D: replicas 3 to 5", "param": "scale_f", "frame": BL["s4"]["params"]["scale_f"], "word": "scaling", "occ": 1},
        {"what": "3D: node fails", "param": "fail_f", "frame": BL["s4"]["params"]["fail_f"], "word": "restarting", "occ": 1}]}

for _sp in SC.values():                    # whip / zoom are drawn by paperexp as opaque camera moves
    for a, b in (("tin", "ptin"), ("tout", "ptout")):
        if _sp.get(a) in ("whip", "zoom"):
            _sp[b] = _sp.pop(a)
        _sp.pop("focus_in", None) if b == "ptin" and _sp.get(b) == "zoom" else None

scenes = []
for s in script["scenes"]:
    sp = {"id": s["id"], "title": s["title"], "treatment": "motion", "effect": "dev_scene", "transition": "cut",
          "tier": "hypothesis", "recipes": [], "reason": "One pair per intro + explanation; same beat every pair."}
    sp.update(SC[s["id"]])
    if s["id"] in BL:
        fb = dict(sp)
        sp = dict(fb, treatment="blender3d", **BL[s["id"]])
        sp.pop("effect", None)
        sp["params"]["paper"].update({k: fb[k] for k in ("pair", "kin", "stick", "ev")})
        for k in ("pair", "kin", "stick", "ev", "pe_hud", "ptout", "ptin", "note"):
            if k in fb:
                sp[k] = fb[k]
        sp["fallback"] = {k: v for k, v in fb.items() if k not in ("id", "title")}
        sp["sync3d"] = SYNC3D[s["id"]]
    sp["no_fade"] = True                       # the hook opens on frame 1; every transition is drawn by the scenes
    if "fallback" in sp:
        sp["fallback"]["no_fade"] = sp["no_fade"]
    if s["id"] == "s1":
        sp["transition"] = "fade"
    scenes.append(sp)

land.apply(scenes, {i: TM[i] for i in TM})            # every cue LANDS on its word (land.py)
# land.apply does not converge for the s6 "CPU" pointer: the measured lead depends on the start (the next act bounds the
# measurement), so lead(start) jumps. SOLVED directly instead of tuned by hand: scan the act's offset, measure where the
# pointer really lands (land.stick_lands on the spec with that offset), keep the offset whose land is closest to
# land.TARGET from the word's start, then refine at 0.005 s. The result is printed so it can be checked once.
def solve_pointer(sp, aim):
    import numpy as np
    from exposit.render.engine import Scene
    tm = TM[sp["id"]]
    acts = sp["stick"]["acts"]
    i = next(k for k, x in enumerate(acts) if x.get("aim") == aim)
    word = acts[i]["at"]

    def err(off):
        acts[i]["at"] = dict(word, offset=round(float(off), 4))
        sc = Scene(land.flat(sp), tm, land.TH)
        start = sc.cue_time(acts[i]["at"])
        word_t = sc.cue_time(dict(word, offset=0.0))
        return start + land.stick_lands(sp, tm)[i] - word_t - land.TARGET
    coarse = [(abs(err(o)), o) for o in np.arange(-0.80, -0.10, 0.03)]
    c = min(coarse)[1]
    fine = [(abs(err(o)), o) for o in np.arange(c - 0.03, c + 0.0301, 0.005)]
    e, o = min(fine)
    acts[i]["at"] = dict(word, offset=round(float(o), 4))
    print(f"  {sp['id']} {aim}: offset {o:+.3f} s lands {err(o) + land.TARGET:+.3f} s from the word (target {land.TARGET:+.3f})")


for _sp in scenes:
    if _sp["id"] == "s6":
        solve_pointer(_sp, "L:bars")
total = sum(dur(s["id"]) for s in script["scenes"])
(H / "board.json").write_text(json.dumps({"scenes": scenes}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(scenes), "scenes;", round(total, 2), "s of content before the end slide")
for s in script["scenes"]:
    print(f"  {s['id']:4} {dur(s['id']):5.2f} s  {s['title']}")
