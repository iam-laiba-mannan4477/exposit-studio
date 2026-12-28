"""The Director: stage order, quality gates, dependency hashing, scene edits, history and export.

It is plain code, not a model. It hands work to roles (through the provider adapter) and to the
deterministic tools (voice, renderer, ffmpeg), validates what comes back, and decides what is stale.
"""
from __future__ import annotations
import json, logging, shutil, time, zipfile
from pathlib import Path
from . import config, store, roles, providers, gates, knowledge, tts, sound, compose, schemas, scout
from .render import engine

log = logging.getLogger(__name__)

ORDER = store.STAGES  # research, strategy, script, storyboard, produce, export
AUTO_GATED = ("research", "script", "storyboard")


class Ctx:
    """Progress reporting for one job."""

    def __init__(self, job_id: str = ""):
        self.job_id = job_id

    def say(self, msg: str, progress: float | None = None) -> None:
        if not self.job_id:
            return
        kw = {"message": msg}
        if progress is not None:
            kw["progress"] = round(float(progress), 3)
        store.update_job(self.job_id, **kw)
        store.job_log(self.job_id, msg)

    def meta(self, pid: str) -> dict:
        return {"production_id": pid, "_on_wait": lambda m: store.update_job(self.job_id, message=m) if self.job_id else None}


def _brief(pid: str) -> dict:
    return store.read_json(pid, "brief.json", {})


def _target_seconds(brief: dict) -> float:
    return float(brief.get("duration", 60))


def _documents(pid: str) -> list[dict]:
    docs = []
    for f in sorted((store.pdir(pid) / "uploads").glob("*")):
        if f.suffix.lower() in (".txt", ".md", ".json", ".yaml", ".yml", ".csv"):
            docs.append({"name": f.name, "text": f.read_text(encoding="utf-8", errors="replace")[:20000]})
    return docs


def _save_gate(pid: str, gate: dict, auto: bool) -> None:
    gate["decided"] = "automatically" if auto else "by you"
    gate["at"] = time.time()
    store.write_json(pid, f"gates/{gate['gate']}.json", gate)


# ------------------------------------------------------------------ stages
def _repairs() -> int:
    """Repair rounds a role gets when its gate fails, before the stage stops for you (Settings)."""
    try:
        return max(0, min(3, int(store.get_settings().get("repair_rounds", 1))))
    except (TypeError, ValueError):
        return 1


def run_research(pid: str, ctx: Ctx) -> bool:
    brief = _brief(pid)
    payload = {"brief": brief, "documents": _documents(pid)}
    gate = None
    for attempt in range(1 + _repairs()):
        ctx.say("Researcher: collecting facts and sources" + (" (repair)" if attempt else ""), 0.05)
        facts = roles.run("researcher", payload, ctx.meta(pid)).model_dump()
        gate = gates.research_gate(facts)
        store.write_json(pid, "research/facts.json", facts)
        if gate["passed"]:
            break
        payload["gate_failures"] = [c for c in gate["criteria"] if not c["passed"]]
    gate["attempts"] = attempt + 1
    _save_gate(pid, gate, True)
    return gate["passed"]


def recent_structures(exclude: str = "", n: int = 10) -> list[dict]:
    out = []
    for p in store.list_productions():
        if p["id"] == exclude:
            continue
        s = store.read_json(p["id"], "strategy/strategy.json")
        if s:
            out.append({"title": p["title"], "structure": s.get("narrative_structure", "")[:160], "hook": s.get("hook", "")[:120],
                        "treatments": sorted({sc.get("treatment", "") for sc in s.get("scene_breakdown", [])}),
                        "style": s.get("template") or (p.get("brief") or {}).get("theme", ""), "effects": sorted(s.get("effects", []))})
        if len(out) >= n:
            break
    return out


def apply_overrides(strategy: dict, overrides: dict) -> dict:
    for d in strategy.get("decisions", []):
        if d["key"] in overrides:
            d.update(choice=overrides[d["key"]], overridden=True, tier="preference", reason="You overrode this decision.")
    return strategy


def strategy_markdown(s: dict, title: str) -> str:
    L = [f"# Creative strategy: {title}", "", f"**Audience.** {s.get('audience_profile','')}", "", f"**Learning objective.** {s.get('learning_objective','')}", "",
         f"**Concept.** {s.get('creative_concept','')}", "", f"**Hook.** {s.get('hook','')}", "", f"**Narrative structure.** {s.get('narrative_structure','')}", "",
         f"**Visual direction.** {s.get('visual_direction','')}", "", f"**Narration.** {s.get('narration_approach','')}", "", "## Treatments compared", ""]
    for t in s.get("treatments", []):
        mark = " (chosen)" if t["name"] == s.get("chosen") else ""
        L += [f"### {t['name']}{mark}", t.get("shape", ""), "",
              f"- Engagement: {t.get('engagement','')}\n- Teaching fit: {t.get('teaching_fit','')}\n- Accuracy risk: {t.get('accuracy_risk','')}\n- Feasibility: {t.get('feasibility','')}", "", t.get("verdict", ""), ""]
    L += ["## Decisions and reasons", "", "| Decision | Choice | Reason | Evidence |", "| --- | --- | --- | --- |"]
    for d in s.get("decisions", []):
        L.append(f"| {d['key']} | {d['choice']} | {d['reason']} | {d['tier']}{' (overridden)' if d.get('overridden') else ''} |")
    L += ["", "## Scene breakdown", "", "| Scene | Treatment | Seconds | Purpose |", "| --- | --- | --- | --- |"]
    for sc in s.get("scene_breakdown", []):
        L.append(f"| {sc['title']} | {sc['treatment']} | {sc['seconds']} | {sc.get('purpose','')} |")
    L += ["", "## Likely drop-off points (hypotheses)", ""] + [f"- **{d['where']}**: {d['why']} Countermeasure: {d['countermeasure']}" for d in s.get("dropoff", [])]
    L += ["", f"**Experiment in this video.** {s.get('experiment') or 'None'}", "", "**Tools.** " + ", ".join(s.get("tools", []))]
    return "\n".join(L) + "\n"


def _three_d(brief: dict) -> dict:
    """What the roles know about 3D: availability, the brief's mode (auto, off, or scenes to force), the shot types."""
    from .render import blender3d
    mode = brief.get("three_d", "auto")
    return {"available": blender3d.wanted(brief), "mode": mode, "shot_types": list(blender3d.SHOT_TYPES),
            "max_shots_per_60s": blender3d.MAX_SHOTS_PER_MINUTE,
            "note": "Use 3D only where depth explains something (layers, flows, physical metaphors, hero shots). "
                    "At most 2-3 shots per 60 s; everything else stays 2D. Never put text in 3D: labels are drawn on top."}


def run_strategy(pid: str, ctx: Ctx) -> bool:
    p = store.get_production(pid)
    brief = _brief(pid)
    facts = store.read_json(pid, "research/facts.json", {})
    prefs = [k for k in knowledge.items() if k["tier"] == "preference" and k["status"] == "active"]
    payload = {"brief": brief, "facts": facts, "library": knowledge.for_strategy(),
               "preferences": [{"title": k["title"], "body": k["body"]} for k in prefs],
               "recent_productions": recent_structures(pid),
               "treatments_available": [t for t in schemas.TREATMENTS if t != "blender3d" or _three_d(brief)["available"]],
               "three_d": _three_d(brief),
               "templates_available": list(engine.design.NEW_TEMPLATES) + ["premium-technical"],
               "styles_available": [{"name": n, "best_for": st.best_for, "requires": st.requires}
                                    for n, st in engine.styles.STYLES.items() if st.status == "ready"],
               "styles_planned": list(engine.styles.PLANNED),
               "effects_available": list(engine.motion.EFFECTS),
               "last_three_productions": recent_structures(pid, 3),
               "tools_available": [t["name"] for t in knowledge.tools() if t["status"] in ("adopted", "optional")],
               "hardware": "8 GB RAM, CPU only, one render at a time", "budget_paid_usd": store.get_settings()["budget_paid_usd"],
               "scout_signals": scout.signals(), "scout_signals_caveat": scout.SIGNALS_CAVEAT}
    ctx.say("Creative Director: comparing three treatments", 0.15)
    s = roles.run("creative_director", payload, ctx.meta(pid)).model_dump()
    crit = [gates._crit("Three treatments compared", len(s["treatments"]) >= 3, f"{len(s['treatments'])} treatments"),
            gates._crit("One treatment chosen", any(t["name"] == s["chosen"] for t in s["treatments"]), s["chosen"]),
            gates._crit("Every decision has a reason", all(d["reason"].strip() for d in s["decisions"]) and len(s["decisions"]) >= 5, f"{len(s['decisions'])} decisions"),
            gates._crit("Scene breakdown uses supported treatments", all(sc["treatment"] in schemas.TREATMENTS for sc in s["scene_breakdown"])),
            gates._crit("One known template, with a reason", (not s.get("template")) or (s["template"] in engine.design.TEMPLATES and bool(s.get("template_reason", "").strip())),
                        s.get("template") or "Not chosen: the brief's template is used"),
            gates._crit("No more than two scenes in a row with the same treatment", gates.max_run([(sc["treatment"], sc.get("effect", "")) for sc in s["scene_breakdown"]]) <= 2),
            *gates.style_criteria(s, recent_structures(pid, 1))]
    s = apply_overrides(s, p.get("overrides", {}))
    store.write_json(pid, "strategy/strategy.json", s)
    (store.pdir(pid) / "strategy" / "strategy.md").write_text(strategy_markdown(s, p["title"]), encoding="utf-8")
    knowledge.note_usage(s.get("recipes_used", []), pid)
    _save_gate(pid, {"gate": "strategy", "passed": all(c["passed"] for c in crit), "criteria": crit}, True)
    return all(c["passed"] for c in crit)


def _review(pid: str, ctx: Ctx, script: dict, facts: dict) -> dict | None:
    if not store.get_settings().get("independent_review", True):
        return None
    try:
        ctx.say("Quality Reviewer: checking the script against the facts", 0.3)
        return roles.run("reviewer", {"facts": facts, "script": script}, ctx.meta(pid)).model_dump()
    except providers.ProviderError as e:
        return {"passed": True, "accuracy_issues": [], "engagement_notes": [], "summary": f"Independent review did not run: {e}", "skipped": True}


def run_script(pid: str, ctx: Ctx) -> bool:
    brief = _brief(pid)
    facts = store.read_json(pid, "research/facts.json", {})
    strategy = store.read_json(pid, "strategy/strategy.json", {})
    payload = {"brief": brief, "facts": facts, "strategy": strategy, "target_seconds": _target_seconds(brief),
               "words_per_second": gates.WPS, "library": [k for k in knowledge.for_strategy() if k["category"] in ("Narration guidelines", "Opening hooks", "Audience engagement")]}
    gate = None
    for attempt in range(1 + _repairs()):
        ctx.say("Storyteller: writing the narration" + (" (repair)" if attempt else ""), 0.25)
        script = roles.run("storyteller", payload, ctx.meta(pid)).model_dump()
        review = _review(pid, ctx, script, facts)
        gate = gates.script_gate(script, facts, strategy, _target_seconds(brief), review)
        store.write_json(pid, "script/script.json", script)
        if gate["passed"]:
            break
        payload["gate_failures"] = [c for c in gate["criteria"] if not c["passed"]]
    gate["attempts"] = attempt + 1
    _save_gate(pid, gate, True)
    return gate["passed"]


def run_storyboard(pid: str, ctx: Ctx) -> bool:
    script = store.read_json(pid, "script/script.json", {})
    facts = store.read_json(pid, "research/facts.json", {})
    strategy = store.read_json(pid, "strategy/strategy.json", {})
    payload = {"script": script, "system_model": facts.get("model", {}), "strategy": strategy, "three_d": _three_d(_brief(pid)),
               "library": [k for k in knowledge.for_strategy() if k["category"] in ("Animation recipes", "Camera movements", "Transition patterns", "Visual compositions", "Motion graphics patterns")]}
    gate = None
    for attempt in range(1 + _repairs()):
        ctx.say("Visual Planner: writing one specification per scene" + (" (repair)" if attempt else ""), 0.35)
        board = roles.run("visual_planner", payload, ctx.meta(pid)).model_dump(exclude_none=True)
        gate = gates.storyboard_gate(board, script, facts, render_settings(pid)["theme"])
        store.write_json(pid, "storyboard/board.json", board)
        if gate["passed"]:
            break
        payload["gate_failures"] = [c for c in gate["criteria"] if not c["passed"]]
    gate["attempts"] = attempt + 1
    _save_gate(pid, gate, True)
    if gate["passed"]:
        push_history(pid, "Storyboard created")
    return gate["passed"]


# ------------------------------------------------------------------ hashing and production
def render_settings(pid: str) -> dict:
    b = _brief(pid)
    s = store.get_settings()
    w, h = {"16:9": (config.WIDTH, config.HEIGHT), "9:16": (1080, 1920), "1:1": (1080, 1080)}.get(b.get("format", "16:9"), (config.WIDTH, config.HEIGHT))
    q = b.get("quality", "1080p")
    if q == "720p":
        w, h = int(w * 2 / 3) // 2 * 2, int(h * 2 / 3) // 2 * 2
    if q == "540p":
        w, h = w // 2, h // 2
    return {"w": w, "h": h, "fps": int(b.get("fps", config.FPS)), "theme": resolve_template(pid, b),
            "captions": bool(s.get("burn_captions", True)), "caption_style": s.get("caption_style", "phrase") if s.get("caption_style") in engine.CAPTION_STYLES else "phrase", "voice": b.get("voice") or s["voice"], "speed": float(b.get("voice_speed") or s["voice_speed"]),
            "music": bool(b.get("music", s.get("music", True))), "sfx": bool(s.get("sfx", True)),
            "engine": str(b.get("engine_version") or config.ENGINE_VERSION),   # a production may pin its clips' engine version
            "score": b.get("score") or None}                                  # {"mood": ...}: the generated score (render/music.py)


def scene_hashes(pid: str) -> list[dict]:
    """Current input hashes for every scene. Nothing is rendered here."""
    rs = render_settings(pid)
    script = store.read_json(pid, "script/script.json", {"scenes": []})
    board = store.read_json(pid, "storyboard/board.json", {"scenes": []})
    out = []
    for spec in board["scenes"]:
        sc = next((s for s in script["scenes"] if s["id"] == spec["id"]), None)
        sentences = [s["text"] for s in sc["sentences"]] if sc else []
        gap = spec.get("sentence_gap")                      # optional pause between sentences; hashed only when set
        akey = ("audio", sentences, rs["voice"], rs["speed"]) + ((("gap", round(float(gap), 3)),) if gap is not None else ())
        ah = audio_hash(pid, spec["id"], akey, sentences)
        clip_spec = {k: v for k, v in spec.items() if k != "cover_t"}       # the cover's moment does not change the clip
        ch = store.sha("clip", clip_spec, ah, rs["w"], rs["h"], rs["fps"], rs["theme"], rs["captions"], rs["engine"],
                      *([rs["caption_style"]] if rs["caption_style"] != "phrase" else []))   # Phrase hashes unchanged
        out.append({"id": spec["id"], "title": spec.get("title", ""), "audio_hash": ah, "clip_hash": ch, "sentences": sentences, "spec": spec,
                    **({"gap": float(gap)} if gap is not None else {})})
    end = end_slide(rs, out[-1]["spec"] if out else None, pid)
    if end:
        out.append(end)
    # Transitions: a scene that enters from the previous one depends on that scene's picture, and a scene the next one
    # transitions from does not fade out. Only those clips get extra hash inputs, so other hashes are unchanged.
    base = [o["clip_hash"] for o in out]
    for i, o in enumerate(out):
        extra = []
        if i > 0 and engine.needs_prev(o["spec"]):
            extra.append(("prev", base[i - 1]))
        if i + 1 < len(out) and engine.needs_prev(out[i + 1]["spec"]):
            extra.append(("no_fade_out",))
        if extra:
            o["clip_hash"] = store.sha("clip+", base[i], extra)
        o["base_hash"] = base[i]
    return out


def youtube_end(pid: str, cur: list[dict] | None = None) -> dict | None:
    """The YouTube Short's end slide, hashed like the Instagram one (it follows the same last content scene)."""
    cur = scene_hashes(pid) if cur is None else cur
    content = [s for s in cur if not s.get("end_slide")]
    yt = end_slide(render_settings(pid), content[-1]["spec"] if content else None, pid, "youtube_short")
    if yt and content and engine.needs_prev(yt["spec"]):
        yt["clip_hash"] = store.sha("clip+", yt["clip_hash"], [("prev", content[-1].get("base_hash", content[-1]["clip_hash"]))])
    return yt


END_ID = "end"
END_GAP = 0.55                                            # pause between the end slide's spoken lines


def end_slide_spec(lines: list[dict], spoken: list[str], transition: str = "crossfade", end_id: str = "end",
                   safe_area: dict | None = None) -> dict:
    """The end slide as a kinetic scene: each line appears on its spoken word (or in turn, when the word is not said);
    plain lines in the text colour, accent lines in the accent colour, the brand line last and largest."""
    said = {engine.norm_word(w) for s in spoken for w in s.split()}
    out = []
    for i, l in enumerate(lines):
        if not isinstance(l, dict) or not str(l.get("text", "")).strip():
            continue
        at = {"word": l["at"]} if l.get("at") and engine.norm_word(l["at"]) in said else 0.3 + 0.6 * i
        size = 120 if l.get("brand") else (96 if l.get("accent") else 84)
        out.append({"text": l["text"], "at": at, "accent": bool(l.get("accent")), "brand": bool(l.get("brand")), "keep": True, "size": size})
    spec = {"id": end_id, "title": "End slide", "treatment": "kinetic", "lines": out, "cues": [], "locked": True,
            "end_slide": True, "pad_start": 0.4, "pad_end": 1.8, "transition": transition,
            "reason": "Added at export from Settings; not part of the AI script."}
    if safe_area:
        spec["safe_area"] = dict(safe_area)
    return spec


def audio_hash(pid: str, sid: str, parts: tuple, sentences: list[str]) -> str:
    """The narration cache key: the inputs plus only the pronunciation entries that apply to these words. Narration
    recorded under the earlier full-table key is kept while none of the newer entries applies to it."""
    new = store.sha(*parts, tts.applied(sentences))
    legacy = store.sha(*parts, tts.LEGACY_PRONUNCIATION)
    hfile = store.pdir(pid) / "audio" / f"{sid}.hash" if pid else None
    if hfile and hfile.exists() and hfile.read_text() == legacy and \
            set(tts.applied(sentences)) <= set(tts.LEGACY_PRONUNCIATION):
        return legacy
    return new


# Standing rule: every production exports two videos with identical content, differing only in the end slide.
# key -> (end-slide id, output file, settings prefix). The Instagram Reel is the main export (also video.mp4).
VARIANTS = {"instagram": (END_ID, "video-instagram.mp4", ""), "youtube_short": ("end-yt", "video-youtube-short.mp4", "youtube_")}
SHORTS_MAX_SECONDS = 180.0


def end_slide(rs: dict, last_spec: dict | None, pid: str = "", variant: str = "instagram") -> dict | None:
    """The end slide entry for scene_hashes (Instagram) or for the YouTube Short, or None when it is switched off. Its
    narration and clip are hashed from the end-slide settings and the production's voice, speed, template, format and
    captions only."""
    s = store.get_settings()
    if not s.get("end_slide", True):
        return None
    sid, _, pre = VARIANTS[variant]
    d = getattr(store, "DEFAULT_SETTINGS", {})
    spoken = [x.strip() for x in s.get(pre + "end_slide_spoken", []) if str(x).strip()]
    if not spoken:                                       # every video's end slide is narrated: fall back to the default
        spoken = list(d.get(pre + "end_slide_spoken", []))
    if not spoken:
        return None
    tr = (last_spec or {}).get("transition", "fade")
    safe = (s.get("youtube_safe_area") or d.get("youtube_safe_area")) if variant == "youtube_short" and rs["h"] > rs["w"] else None
    spec = end_slide_spec(s.get(pre + "end_slide_lines") or d.get(pre + "end_slide_lines", []), spoken,
                          tr if tr in engine.TRANSITIONS[1:] else "crossfade", sid, safe)
    ah = audio_hash(pid, sid, (("audio-end", spoken, rs["voice"], rs["speed"], END_GAP) if sid == END_ID else
                               ("audio-" + sid, spoken, rs["voice"], rs["speed"], END_GAP)), spoken)
    ch = store.sha("clip", spec, ah, rs["w"], rs["h"], rs["fps"], rs["theme"], rs["captions"], rs["engine"],
                   *([rs["caption_style"]] if rs["caption_style"] != "phrase" else []))
    return {"id": sid, "title": "End slide" + ("" if variant == "instagram" else " (YouTube Short)"), "audio_hash": ah, "clip_hash": ch,
            "sentences": spoken, "spec": spec, "gap": END_GAP, "end_slide": True, "variant": variant}


def resolve_template(pid: str, b: dict) -> str:
    """The brief's template; "auto" means the Creative Director's choice, else noir-network for 9:16 and paper for 16:9."""
    t = b.get("theme", "premium-technical")
    if t != "auto":
        return t if t in engine.design.TEMPLATES else "premium-technical"
    chosen = (store.read_json(pid, "strategy/strategy.json", {}) or {}).get("template", "")
    if chosen in engine.design.TEMPLATES:
        return chosen
    return "noir-network" if b.get("format") == "9:16" else "paper"


def plan(pid: str) -> dict:
    """What a rebuild would do, in words, before anything runs."""
    man = store.read_json(pid, "export/manifest.json", {"scenes": []})
    old = {s["id"]: s for s in man.get("scenes", [])}
    clips_dir = store.pdir(pid) / "clips"
    items, n_audio, n_clip = [], 0, 0
    cur = scene_hashes(pid)
    for s in cur:
        o = old.get(s["id"], {})
        audio = o.get("audio_hash") != s["audio_hash"]
        cached = (clips_dir / f"{s['clip_hash']}.mp4").exists()
        clip = o.get("clip_hash") != s["clip_hash"]
        if audio or clip:
            items.append({"scene": s["id"], "title": s["title"], "narration": audio, "clip": "restore from cache" if (clip and cached) else ("render" if clip else "keep")})
        n_audio += audio
        n_clip += (clip and not cached)
    order_changed = [s["id"] for s in cur] != [s["id"] for s in man.get("scenes", [])]
    fin = man.get("final_hash") != final_hash(pid, cur)
    summary = (f"Rebuilds {n_clip} clip{'s' if n_clip != 1 else ''} and {n_audio} narration file{'s' if n_audio != 1 else ''}; "
               f"{len(cur) - len(items)} of {len(cur)} scenes are untouched. " + ("Then re-joins the video." if (items or fin or order_changed) else "Nothing to do."))
    return {"scenes": items, "renders": n_clip, "narrations": n_audio, "rejoin": bool(items or fin or order_changed), "summary": summary, "total_scenes": len(cur)}


def final_hash(pid: str, cur: list[dict] | None = None) -> str:
    rs = render_settings(pid)
    cur = cur or scene_hashes(pid)
    yt = youtube_end(pid, cur)
    return store.sha("final", [(s["id"], s["clip_hash"]) for s in cur], rs["music"], rs["sfx"], *([rs["score"]] if rs.get("score") else []),
                     *([("youtube_short", yt["clip_hash"])] if yt else []))


def prepare_3d(pid: str, s: dict, rs: dict, ctx: Ctx) -> dict:
    """A blender3d scene's render spec: its frames rendered (or reused) under shots/<scene>/3d, or the 2D fallback when
    Blender is missing, 3D is switched off in the brief, or the render fails. The reason goes to the production log."""
    spec = s["spec"]
    if spec.get("treatment") != "blender3d":
        return spec
    from .render import blender3d
    log = (lambda m: store.job_log(ctx.job_id, m)) if ctx.job_id else (lambda m: ctx.say(m, None))
    if not blender3d.wanted(_brief(pid)):
        log(f"3D: {s['id']} uses the 2D fallback ({'Blender not found' if not blender3d.available() else '3D is off for this production'}).")
        return blender3d.fallback_spec(spec)
    dur = engine.Scene(spec, s["timing"], rs["theme"]).dur
    spec2 = dict(spec, seconds=round(dur, 2))
    t0 = time.time()
    ctx.say(f"3D: rendering {spec.get('shot')} for {s['id']} in Blender (about {blender3d.estimate_seconds(spec2, rs['h']) / 60:.1f} min)", None)
    d = blender3d.render_shot(spec2, store.pdir(pid) / "shots" / s["id"] / "3d", rs["w"], rs["h"], rs["fps"], log=log)
    if d is None:
        return blender3d.fallback_spec(spec)
    log(f"3D: {s['id']} {spec.get('shot')} ready in {time.time() - t0:.0f} s ({d.name}).")
    return dict(spec2, _shot_dir=str(d))


def run_produce(pid: str, ctx: Ctx) -> bool:
    rs = render_settings(pid)
    d = store.pdir(pid)
    cur = scene_hashes(pid)
    yt = youtube_end(pid, cur)
    work = cur + ([yt] if yt else [])                     # the YouTube Short's end slide: narrated and rendered once more
    man_scenes, t0 = [], 0.0
    n = len(work)
    for i, s in enumerate(work):
        wav = d / "audio" / f"{s['id']}.wav"
        hfile = d / "audio" / f"{s['id']}.hash"
        if not (wav.exists() and hfile.exists() and hfile.read_text() == s["audio_hash"]):
            ctx.say(f"Audio Producer: narrating scene {i + 1} of {n}", 0.40 + 0.15 * i / n)
            tts.narrate_scene(s["sentences"], wav, rs["voice"], rs["speed"], gap=s.get("gap", "auto"))
            hfile.write_text(s["audio_hash"])
        s["timing"] = json.loads(wav.with_suffix(".timing.json").read_text(encoding="utf-8"))
        if s["spec"].get("treatment") == "footage":
            s["spec"] = align_footage(s["spec"], s["timing"])
    tts.unload()  # free the voice model before rendering
    n_main = len(cur)
    variants = {}
    for i, s in enumerate(work):
        if s.get("variant") == "youtube_short":         # follows the last content scene, like the Instagram end slide
            content = [x for x in cur if not x.get("end_slide")]
            prev_s = content[-1] if content else None
            nxt_spec = {}
        else:
            prev_s = cur[i - 1] if i > 0 else None
            nxt_spec = cur[i + 1]["spec"] if i + 1 < n_main else {}
        clip = d / "clips" / f"{s['clip_hash']}.mp4"
        if not clip.exists():
            base = 0.55 + 0.35 * i / n
            ctx.say(f"Animation Producer: rendering scene {i + 1} of {n} ({s['spec'].get('treatment')})", base)
            t_start = time.time()
            tmp = clip.with_suffix(".part.mp4")
            prev = {"spec": prev_s["spec"], "timing": prev_s["timing"]} if prev_s else None
            nxt = nxt_spec
            fade_out = not (nxt and (engine.needs_prev(nxt) or nxt.get("transition") == "cut")) and not s.get("end_slide")  # the end slide holds
            spec_r = prepare_3d(pid, s, rs, ctx)
            info = engine.render_clip(spec_r, s["timing"], str(tmp), rs["w"], rs["h"], rs["fps"], rs["theme"], rs["captions"],
                                      progress=lambda k, b=base: store.update_job(ctx.job_id, progress=round(b + 0.35 / n * k, 3)) if ctx.job_id else None,
                                      caption_style=rs["caption_style"], prev=prev, fade_out=fade_out)
            tmp.replace(clip)
            store.job_log(ctx.job_id, f"Rendered {s['id']}: {info['frames']} frames in {time.time() - t_start:.1f} s") if ctx.job_id else None
        sw, sh = (540, 960) if rs["h"] > rs["w"] else (960, 540)
        (d / "storyboard" / f"{s['id']}.png").write_bytes(engine.render_still(s["spec"], s["timing"], None, sw, sh, theme=rs["theme"],
                                                                                 caption_band=bool(rs["captions"])))
        sc = engine.Scene(s["spec"], s["timing"], rs["theme"])
        events = [{"t": round(e["t"], 3), "action": e["action"]} for e in sc.events]
        if s.get("end_slide"):                                # a soft sound as each line appears
            events = [{"t": round(sc.cue_time(l["at"]) or 0.0, 3), "action": "line"} for l in s["spec"]["lines"]]
        entry = {"id": s["id"], "title": s["title"], "audio_hash": s["audio_hash"], "clip_hash": s["clip_hash"], "start": round(t0, 3),
                 "duration": round(round(sc.dur * rs["fps"]) / rs["fps"], 3), "pad_start": sc.pad0, "audio_lead": float(s["spec"].get("audio_lead", 0.0)), "treatment": s["spec"].get("treatment"), "transition": s["spec"].get("transition", "fade"),
                 "events": events, **({"end_slide": True, "locked": True} if s.get("end_slide") else {})}
        if s.get("variant") == "youtube_short":
            variants["youtube_short"] = entry
            continue
        man_scenes.append(entry)
        t0 += entry["duration"]
    if "youtube_short" in variants:                    # it replaces the Instagram end slide (or follows the content)
        content_end = sum(x["duration"] for x in man_scenes if not x.get("end_slide"))
        variants["youtube_short"]["start"] = round(content_end, 3)
    store.write_json(pid, "export/manifest.json", {"scenes": man_scenes, "duration": round(t0, 3), "settings": rs, "final_hash": "",
                                                   "variants": variants})
    return True


def empty_skip(man: dict) -> list[tuple[float, float]]:
    """Intervals the empty-frame check ignores: each scene's entry transition (0.5 s), recorded footage, the end slide."""
    out = []
    for s in man["scenes"]:
        a, b = s["start"], s["start"] + s["duration"]
        if s.get("end_slide") or s.get("treatment") == "footage":
            out.append((a, b))
        else:
            out.append((a - 0.3, a + 0.5))
    return out


def align_footage(spec: dict, timing: dict) -> dict:
    """Pads a footage scene so the aligned word lands on the clip's beat and the scene lasts exactly as long as the
    clip. spec["align"] = {"word": "play", "beat": "play_pressed"} (beat from <clip>-timing.json) or {"word", "at"}."""
    path = engine.footage_path(spec)
    dur = engine.footage_duration(str(path))
    al = spec.get("align") or {}
    beat = al.get("at")
    tfile = path.with_name(path.stem.replace("-9x16", "") + "-timing.json")
    if beat is None and al.get("beat") and tfile.exists():
        beat = json.loads(tfile.read_text(encoding="utf-8")).get("beats_s", {}).get(al["beat"])
    pad0 = float(spec.get("pad_start", 0.4))
    if beat is not None and al.get("word"):
        w = next((x for x in timing.get("words", []) if engine.norm_word(x["w"]) == engine.norm_word(al["word"])), None)
        if w is not None:
            pad0 = max(0.0, float(beat) - float(w["s"]))
    pad1 = max(0.0, dur - pad0 - float(timing.get("duration", 0.0)))
    return dict(spec, pad_start=round(pad0, 3), pad_end=round(pad1, 3))


def footage_audio(pid: str, s: dict) -> str | None:
    """The footage clip's own sound as a wav (cached next to the narration)."""
    board = store.read_json(pid, "storyboard/board.json", {"scenes": []})
    spec = next((x for x in board["scenes"] if x["id"] == s["id"]), None)
    if not spec:
        return None
    out = store.pdir(pid) / "audio" / f"{s['id']}.footage.wav"
    if not out.exists():
        import subprocess
        r = subprocess.run([config.ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(engine.footage_path(spec)), "-vn",
                            "-ac", "1", "-ar", "48000", str(out)], capture_output=True)
        if r.returncode != 0:
            return None
    return str(out)


SFX_FOR = {"packet": "packet", "highlight": "highlight", "callout": "callout", "count": "count", "enter": "enter", "type": "type",
           "line": "soft", "soft": "soft", "keys": "keys", "thud": "thud", "whoosh_soft": "whoosh_soft", "transition": "transition",
           "ticks": "ticks", "rise": "rise", "chime": "chime", "buzz": "buzz",
           "vault": "vault", "keyclick": "keyclick", "clunk": "clunk", "glitch": "glitch", "stamp": "stamp"}


def score_markers(man: dict) -> list[tuple[float, str]]:
    """The generated score's markers: every scene cue "score:<name>" at its absolute time, and the end slide's quiet
    drone ("sec:end") from the end slide's start."""
    out = [(s["start"] + e["t"], e["action"][6:]) for s in man["scenes"] for e in s.get("events", []) if e["action"].startswith("score:")]
    out += [(s["start"], "sec:end") for s in man["scenes"] if s.get("end_slide")]
    return sorted(out)


def score_for(man: dict):
    from .render import music
    mood = (man["settings"].get("score") or {}).get("mood", "suspense")
    return music.score(man["duration"], score_markers(man), mood)


def assemble(pid: str, man: dict, out: Path, silent: Path, mixwav: Path, ctx: Ctx | None = None) -> dict:
    """Joins a manifest's clips (no re-render), mixes its narration, music and effects, and encodes `out`."""
    d = store.pdir(pid)
    rs = man["settings"]
    compose.concat([str(d / "clips" / f"{s['clip_hash']}.mp4") for s in man["scenes"]], str(silent))
    if ctx:
        ctx.say("Audio Producer: mixing narration, music and effects", 0.93)
    # "audio_lead" (J-cut): the scene's narration starts that many seconds before its picture does (it must stay within the
    # previous scene's end padding, which the storyboard guarantees)
    narr = [(s["start"] + s["pad_start"] - float(s.get("audio_lead", 0.0)), str(d / "audio" / f"{s['id']}.wav")) for s in man["scenes"]]
    recorded = [(s["start"], footage_audio(pid, s)) for s in man["scenes"] if s.get("treatment") == "footage"]
    recorded = [r for r in recorded if r[1]]
    events = []
    for s in man["scenes"]:
        if s.get("treatment") != "footage" and s.get("transition") != "cut":   # seamless joins get no whoosh
            events.append((s["start"], "transition"))
        events += [(s["start"] + e["t"], SFX_FOR[e["action"]]) for e in s["events"] if e["action"] in SFX_FOR]
    score = score_for(man) if rs.get("score") and rs["music"] else None
    mixinfo = sound.mix(narr, events, man["duration"], str(mixwav), rs["music"], rs["sfx"], recorded, score=score)
    if ctx:
        ctx.say("Encoding the final MP4", 0.95)
    compose.mux(str(silent), str(mixwav), str(out), normalize=False)   # sound.mix masters every path to -14 LUFS (pro upgrade 7)
    for f in (silent, silent.with_suffix(".txt"), mixwav):   # intermediates (the join list too)
        f.unlink(missing_ok=True)
    return mixinfo


def run_export(pid: str, ctx: Ctx) -> bool:
    from .heavy import heavy
    with heavy("final export"):                           # one heavy job at a time (EXPOSIT_HEAVY_LOCK=1 in Docker)
        return _run_export(pid, ctx)


def _run_export(pid: str, ctx: Ctx) -> bool:
    d = store.pdir(pid)
    p = store.get_production(pid)
    man = store.read_json(pid, "export/manifest.json")
    rs = man["settings"]
    ex = d / "export"
    variants = {"instagram": man}
    if (man.get("variants") or {}).get("youtube_short"):   # same content clips, only the end slide differs
        yt_scenes = [s for s in man["scenes"] if not s.get("end_slide")] + [man["variants"]["youtube_short"]]
        variants["youtube_short"] = dict(man, scenes=yt_scenes, duration=round(sum(s["duration"] for s in yt_scenes), 3))
    mixes = {}
    for key, vman in variants.items():
        label = "Instagram Reel" if key == "instagram" else "YouTube Short"
        ctx.say(f"Joining scenes ({label})", 0.91)
        mixes[key] = assemble(pid, vman, ex / VARIANTS[key][1], ex / f"{key}-silent.mp4", ex / f"{key}-mix.wav", ctx)
    mixinfo = mixes["instagram"]
    shutil.copyfile(ex / VARIANTS["instagram"][1], ex / "video.mp4")      # the studio's player and older tools read video.mp4
    for f in ("silent.mp4", "silent.txt", "mix.wav", "video-youtube-short.mp4", "thumbnail-youtube.png", "youtube.txt"):
        if f.startswith(("silent", "mix")) or "youtube_short" not in variants:
            (ex / f).unlink(missing_ok=True)
    timings = [(s["start"] + s["pad_start"], json.loads((d / "audio" / f"{s['id']}.timing.json").read_text(encoding="utf-8"))) for s in man["scenes"]]
    srt, vtt = compose.subtitles(timings)
    (ex / "subtitles.srt").write_text(srt, encoding="utf-8")
    (ex / "subtitles.vtt").write_text(vtt, encoding="utf-8")
    script = store.read_json(pid, "script/script.json", {"scenes": []})
    facts = store.read_json(pid, "research/facts.json", {"claims": []})
    (ex / "script.md").write_text(f"# {p['title']}\n\n" + "\n\n".join(f"## {s['title']}\n\n" + " ".join(x["text"] for x in s["sentences"]) for s in script["scenes"]) + "\n", encoding="utf-8")
    (ex / "sources.md").write_text(f"# Sources for {p['title']}\n\nArrangement depicted: {facts.get('arrangement','')}\n\n" + "\n".join(
        f"- **{c['id']}** {c['text']}\n" + "".join(f"  - [{s['title']}]({s['url']}) ({s.get('kind','')})\n" for s in c.get("sources", [])) for c in facts["claims"]), encoding="utf-8")
    board_now = store.read_json(pid, "storyboard/board.json", {"scenes": []})
    if any(sc.get("effect") in ("globe", "flat_map") or sc.get("shot") == "globe3d" for sc in board_now.get("scenes", [])):   # credit off screen, here
        with (ex / "sources.md").open("a", encoding="utf-8") as f:
            from .render import earth
            f.write(f"{chr(10)}## Imagery credit{chr(10)}{chr(10)}{earth.CREDIT}{chr(10)}")
    try:                                                   # the cover never blocks an export, and a failure is logged
        write_cover(pid, rs, man)
        if "youtube_short" in variants:
            write_cover(pid, rs, man, "youtube_short")
    except Exception as e:                                 # noqa: BLE001
        store.job_log(ctx.job_id, f"Cover not written: {e}") if ctx.job_id else None
    write_post_texts(pid, "youtube_short" in variants)
    ctx.say("Quality Reviewer: automated checks on the final video", 0.97)
    brief = _brief(pid)
    checks = []
    for key, vman in variants.items():
        tail = sum(s["duration"] for s in vman["scenes"] if s.get("end_slide"))
        cs = compose.checks(str(ex / VARIANTS[key][1]), {"width": rs["w"], "height": rs["h"], "fps": rs["fps"], "duration": _target_seconds(brief),
                                                         "tolerance": max(3.0, 0.08 * _target_seconds(brief)), "exclude_tail": tail,
                                                         "empty_skip": empty_skip(vman),
                                                         "end_slide": next(([s["start"], s["start"] + s["duration"]] for s in vman["scenes"] if s.get("end_slide")), None)})
        if key == "youtube_short":
            full = compose.probe(str(ex / VARIANTS[key][1]))["duration"]
            cs.append({"name": "Under 3 minutes", "passed": full < SHORTS_MAX_SECONDS, "detail": f"{full:.1f} s (YouTube Shorts limit {SHORTS_MAX_SECONDS:.0f} s)"})
            cs.append({"name": "Same content as the Instagram Reel", "passed": [s["clip_hash"] for s in vman["scenes"] if not s.get("end_slide")] ==
                       [s["clip_hash"] for s in man["scenes"] if not s.get("end_slide")], "detail": "Only the end slide differs"})
            cs = [dict(c, name="YouTube Short: " + c["name"]) for c in cs]
        checks += cs + cover_criterion(pid, key)
    treatments = sorted({s["treatment"] for s in man["scenes"] if not s.get("end_slide")})
    checks.append({"name": "No paid service was used", "passed": not any(j["paid"] for j in store.list_jobs(500, pid)), "detail": "Job log shows local tools only"})
    gate = {"gate": "final", "passed": all(c["passed"] for c in checks), "criteria": checks, "treatments": treatments, "mix": mixinfo}
    _save_gate(pid, gate, True)
    man["final_hash"] = final_hash(pid)
    store.write_json(pid, "export/manifest.json", man)
    write_record(pid)
    with zipfile.ZipFile(ex / "project.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in d.rglob("*"):
            if f.is_file() and f.name != "project.zip" and "clips" not in f.parts and f.suffix not in (".part",) and f.name not in (
                    "instagram-silent.mp4", "instagram-mix.wav", "youtube_short-silent.mp4", "youtube_short-mix.wav", "video.mp4"):
                z.write(f, f.relative_to(d))
    save_version(pid, "Export", auto=True)
    p = store.get_production(pid)
    p["final"] = "awaiting_approval" if gate["passed"] else "checks_failed"
    store.save_production(p)
    return True


def write_cover(pid: str, rs: dict, man: dict, variant: str = "instagram") -> Path:
    """export/cover.png (or thumbnail-youtube.png): the click-worthy design of render/thumbs.py (AGENTS.md section 7),
    from brief["thumbnail"] and the cover headline. Without Blender (or EXPOSIT_THUMBS=0) or when its render fails,
    the plain template cover is written instead: the brand, the headline and the first iconflow or cards scene."""
    d = store.pdir(pid)
    p = store.get_production(pid)
    out = d / "export" / ("thumbnail-youtube.png" if variant == "youtube_short" else "cover.png")
    brief = _brief(pid)
    headline = (brief.get("cover_headline") or "").strip() or p["title"]
    from . import qc_final
    from .render import blender3d, thumbs
    checkfile = d / "thumbnails" / f"{out.stem}.check.json"
    checkfile.unlink(missing_ok=True)
    problem = "Blender is not available"
    if config.env("EXPOSIT_THUMBS", "1") != "0" and blender3d.available():
        try:
            st = store.get_settings()                          # the brand follows the target (AGENTS.md section 7)
            if variant == "youtube_short":
                target, brand = "youtube", st.get("youtube_brand") or store.DEFAULT_SETTINGS["youtube_brand"]
            else:
                target = "instagram"
                brand = next((l.get("text", "") for l in st.get("end_slide_lines", []) if isinstance(l, dict) and l.get("brand")), "")
            spec = thumbs.spec_for(brief, headline, rs["h"] > rs["w"], target, brand)
            (d / "thumbnails").mkdir(parents=True, exist_ok=True)
            meta = thumbs.render(spec, out, d / "thumbnails", log=log.info, meta_out=d / "thumbnails" / f"{out.stem}.json")
            q = qc_final.thumbnail_click(out, meta)
            checkfile.write_text(json.dumps({"passed": bool(q["ok"]), "detail": json.dumps(q["value"]) +
                                             ("" if brief.get("thumbnail") else " Automatic headline, no labels: set brief.thumbnail "
                                              "(AGENTS.md section 7).")}), encoding="utf-8")
            return out
        except Exception as e:                               # noqa: BLE001  a cover never blocks an export
            problem = f"{type(e).__name__}: {e}"
            log.warning("thumbnail design failed (%s); writing the plain cover", problem)
    if config.env("EXPOSIT_THUMBS", "1") != "0":             # the owner sees it in the final checks
        checkfile.parent.mkdir(parents=True, exist_ok=True)
        checkfile.write_text(json.dumps({"passed": False, "detail": f"Plain cover only, the thumbnail rule is not met: {problem}"}),
                             encoding="utf-8")
    board = store.read_json(pid, "storyboard/board.json", {"scenes": []})
    vis = next((s for s in board["scenes"] if s.get("cover")), None) or         next((s for kind in ("iconflow", "cards", "compare", "sequence", "motion") for s in board["scenes"] if s.get("treatment") == kind), None)
    visual = None
    if vis and (d / "audio" / f"{vis['id']}.timing.json").exists():
        visual = (vis, json.loads((d / "audio" / f"{vis['id']}.timing.json").read_text(encoding="utf-8")))
        if vis.get("treatment") == "blender3d":              # reuse the production's rendered shot (same length as the clip)
            from .render import blender3d
            spec3 = dict(vis, seconds=round(engine.Scene(vis, visual[1], rs["theme"]).dur, 2))
            w3, h3 = blender3d.render_size(rs["w"], rs["h"])
            shot = d / "shots" / vis["id"] / "3d" / blender3d.shot_hash(spec3, w3, h3, rs["fps"])
            if (shot / "done.json").exists():
                visual = (dict(spec3, _shot_dir=str(shot)), visual[1])
    st = store.get_settings()
    if variant == "youtube_short":                        # the YouTube thumbnail carries the channel's own brand
        brand = st.get("youtube_brand") or store.DEFAULT_SETTINGS["youtube_brand"]
    else:
        brand = next((l.get("text", "") for l in st.get("end_slide_lines", []) if isinstance(l, dict) and l.get("brand")), "")
    png = engine.render_cover(rs["theme"], headline, brand, visual, rs["h"] > rs["w"], brand)
    out.write_bytes(png)
    return out


def cover_criterion(pid: str, variant: str = "instagram") -> list[dict]:
    """The last write_cover result as a final-gate criterion ([] when the design is switched off)."""
    stem, name = ("thumbnail-youtube", "YouTube Short: thumbnail") if variant == "youtube_short" else ("cover", "Cover")
    r = store.read_json(pid, f"thumbnails/{stem}.check.json", None)
    return [{"name": f"{name} meets the thumbnail rule", "passed": r["passed"], "detail": r["detail"]}] if r else []


YOUTUBE_TITLE_MAX = 70
DEFAULT_DISCLAIMERS = ["Statuses and figures as published by the sources on the dates shown; check them for updates.",
                       "Product names belong to their owners. Not affiliated with or endorsed by them."]


def _tags(raw, need_shorts: bool) -> list[str]:
    tags = []
    for t in raw or []:
        t = "#" + str(t).strip().lstrip("#").replace(" ", "")
        if len(t) > 1 and t.lower() not in [x.lower() for x in tags]:
            tags.append(t)
    if need_shorts:
        tags = ["#Shorts"] + [t for t in tags if t.lower() != "#shorts"]
        for t in ("#Tech", "#Explained", "#TechNews"):          # YouTube: 3-5 hashtags
            if len(tags) >= 3:
                break
            if t.lower() not in [x.lower() for x in tags]:
                tags.append(t)
        tags = tags[:5]
    return tags


def youtube_title(title: str) -> str:
    """Under 70 characters: the brief's title, cut at a word boundary with an ellipsis when it is longer."""
    title = " ".join(title.split())
    if len(title) < YOUTUBE_TITLE_MAX:
        return title
    cut = title[:YOUTUBE_TITLE_MAX - 2].rsplit(" ", 1)[0].rstrip(" ,:;-")
    return cut + "…"


def write_post_texts(pid: str, youtube: bool = True, instagram: bool = True) -> None:
    """export/caption-instagram.txt and export/youtube.txt (title, description, sources, disclaimers, 3-5 hashtags
    with #Shorts). The brief may supply caption_instagram, youtube_title, youtube_description, disclaimers, hashtags;
    otherwise they are built from the script and the facts."""
    d = store.pdir(pid)
    p = store.get_production(pid)
    b = _brief(pid)
    script = store.read_json(pid, "script/script.json", {"scenes": []})
    facts = store.read_json(pid, "research/facts.json", {"claims": []})
    body = b.get("caption_instagram") or (p["title"] + "\n\n" + "\n".join(
        " ".join(x["text"] for x in s["sentences"]) for s in script["scenes"]))
    srcs, seen = [], set()
    cited = {cid for s in script["scenes"] for x in s["sentences"] for cid in x.get("claims", [])}
    for c in facts.get("claims", []):
        if cited and c.get("id") not in cited:             # only what the video actually says
            continue
        for s in c.get("sources", []):
            if s.get("url") and s["url"] not in seen:
                seen.add(s["url"])
                srcs.append(f"- {s.get('title', '')}: {s['url']}")
    disc = [x for x in (b.get("disclaimers") or DEFAULT_DISCLAIMERS) if str(x).strip()]
    ig_tags = _tags(b.get("hashtags"), False)
    ex = d / "export"
    if not b.get("caption_instagram"):
        body += "\n\nSources are listed in sources.md.\n" + "\n".join(disc)
    if instagram:
        (ex / "caption-instagram.txt").write_text(body.rstrip() + ("\n\n" + " ".join(ig_tags) if ig_tags else "") + "\n", encoding="utf-8")
    if not youtube:
        return
    title = youtube_title(b.get("youtube_title") or p["title"])
    desc = b.get("youtube_description") or " ".join(" ".join(x["text"] for x in s["sentences"]) for s in script["scenes"])
    yt = (f"Title: {title}\n\nDescription:\n{desc.strip()}\n\nSources:\n" + ("\n".join(srcs) or "- (none)") +
          "\n\nDisclaimers:\n" + "\n".join(f"- {x}" for x in disc) + "\n\nHashtags: " + " ".join(_tags(b.get("hashtags"), True)) + "\n")
    (ex / "youtube.txt").write_text(yt, encoding="utf-8")


def write_record(pid: str) -> None:
    p = store.get_production(pid)
    s = store.read_json(pid, "strategy/strategy.json", {})
    jobs = store.list_jobs(500, pid)
    board = store.read_json(pid, "storyboard/board.json", {"scenes": []})
    rec = {"production": pid, "title": p["title"], "written": time.time(), "chosen_treatment": s.get("chosen"), "recipes_used": s.get("recipes_used", []),
           "scene_recipes": {sc["id"]: sc.get("recipes", []) for sc in board["scenes"]}, "edits": len(p.get("history", [])) - 1 if p.get("history") else 0,
           "gates": {g: store.read_json(pid, f"gates/{g}.json", {}).get("passed") for g in ("research", "strategy", "script", "storyboard", "final")},
           "jobs": [{"kind": j["kind"], "state": j["state"], "seconds": round((j["finished"] or 0) - (j["started"] or 0), 1), "paid": j["paid"]} for j in jobs],
           "results": p.get("results", "none supplied")}
    store.write_json(pid, "record/production-record.json", rec)


STAGE_FUNCS = {"research": run_research, "strategy": run_strategy, "script": run_script, "storyboard": run_storyboard,
               "produce": run_produce, "export": run_export}


def run_pipeline(pid: str, ctx: Ctx, start: str = "research", only: bool = False) -> None:
    brief = _brief(pid)
    every_gate = brief.get("review_mode", "final_only") == "every_gate"
    for st in ORDER[ORDER.index(start):]:
        store.set_stage(pid, st, state="running", started=time.time(), error="")
        try:
            ok = STAGE_FUNCS[st](pid, ctx)
        except Exception as e:
            store.set_stage(pid, st, state="failed", error=str(e)[:500])
            raise
        if not ok:
            store.set_stage(pid, st, state="needs_you", finished=time.time())
            ctx.say(f"The {st} gate did not pass after repair. It needs you.", None)
            return
        if st in AUTO_GATED and every_gate and st != "research":
            store.set_stage(pid, st, state="awaiting_approval", finished=time.time())
            ctx.say(f"The {st} is waiting for your approval.", None)
            return
        store.set_stage(pid, st, state="passed", finished=time.time(), by="automatically" if st in AUTO_GATED else "")
        if only:
            return
    ctx.say("Finished. The final video is waiting for your approval.", 1.0)


def approve_gate(pid: str, stage: str) -> str:
    """Manual approval of a script or storyboard gate; continues the pipeline."""
    store.set_stage(pid, stage, state="passed", by="you", finished=time.time())
    g = store.read_json(pid, f"gates/{stage}.json")
    if g:
        g["decided"] = "by you"
        store.write_json(pid, f"gates/{stage}.json", g)
    nxt = ORDER[ORDER.index(stage) + 1]
    return store.add_job("pipeline", pid, {"start": nxt})


def approve_final(pid: str) -> None:
    p = store.get_production(pid)
    p["final"] = "approved"
    p["approved_at"] = time.time()
    store.save_production(p)
    g = store.read_json(pid, "gates/final.json", {})
    g["decided"] = "by you"
    store.write_json(pid, "gates/final.json", g)


# ------------------------------------------------------------------ history, versions, edits
def _snapshot(pid: str) -> dict:
    return {"script": store.read_json(pid, "script/script.json"), "board": store.read_json(pid, "storyboard/board.json"), "brief": _brief(pid)}


def _restore(pid: str, snap: dict) -> None:
    if snap.get("script"):
        store.write_json(pid, "script/script.json", snap["script"])
    if snap.get("board"):
        store.write_json(pid, "storyboard/board.json", snap["board"])
    if snap.get("brief"):
        store.write_json(pid, "brief.json", snap["brief"])


def push_history(pid: str, label: str) -> None:
    p = store.get_production(pid)
    hist = p.get("history", [])[: p.get("hpos", -1) + 1]
    hid = store.new_id("h")
    store.write_json(pid, f"history/{hid}.json", _snapshot(pid))
    hist.append({"id": hid, "label": label, "at": time.time()})
    p["history"], p["hpos"] = hist[-60:], len(hist[-60:]) - 1
    store.save_production(p)


def undo_redo(pid: str, step: int) -> dict:
    p = store.get_production(pid)
    pos = p.get("hpos", -1) + step
    if not (0 <= pos < len(p.get("history", []))):
        raise ValueError("Nothing to undo" if step < 0 else "Nothing to redo")
    _restore(pid, store.read_json(pid, f"history/{p['history'][pos]['id']}.json"))
    p["hpos"] = pos
    store.save_production(p)
    return plan(pid)


def save_version(pid: str, label: str, auto: bool = False) -> dict:
    p = store.get_production(pid)
    vid = store.new_id("v")
    store.write_json(pid, f"versions/{vid}.json", _snapshot(pid))
    v = {"id": vid, "label": label, "at": time.time(), "auto": auto}
    p.setdefault("versions", []).append(v)
    store.save_production(p)
    return v


def restore_version(pid: str, vid: str) -> dict:
    snap = store.read_json(pid, f"versions/{vid}.json")
    if not snap:
        raise ValueError("Version not found")
    _restore(pid, snap)
    push_history(pid, "Restored a version")
    return plan(pid)


EDITABLE = ("title", "heading", "treatment", "theme", "elements", "links", "cues", "lines", "code", "ui", "data", "camera", "pad_start", "pad_end",
            "motion_scale", "objective", "container_label", "reason",
            # transitions, motion effects and the newer treatments' content
            "transition", "effects", "effect", "items", "rows", "messages", "lanes", "panel", "client", "origin", "footer",
            "strip", "legend", "arcs", "auto_arcs", "variant", "subtitle", "value", "label", "source", "icon", "model",
            "card", "counter", "backdrop", "window")


def update_scene(pid: str, sid: str, patch: dict, label: str = "") -> dict:
    board = store.read_json(pid, "storyboard/board.json")
    spec = next((s for s in board["scenes"] if s["id"] == sid), None)
    if spec is None:
        raise ValueError("Scene not found")
    for k, v in patch.items():
        if k in EDITABLE:
            if v is None:
                spec.pop(k, None)
            else:
                spec[k] = v
    schemas.SceneSpec.model_validate(spec)
    if spec.get("treatment") not in schemas.TREATMENTS:
        raise ValueError(f"Unknown treatment {spec.get('treatment')}")
    store.write_json(pid, "storyboard/board.json", board)
    push_history(pid, label or f"Edited {sid}")
    return plan(pid)


def update_script(pid: str, sid: str, sentences: list[str]) -> dict:
    script = store.read_json(pid, "script/script.json")
    sc = next((s for s in script["scenes"] if s["id"] == sid), None)
    if sc is None:
        raise ValueError("Scene not found")
    old = sc["sentences"]
    sc["sentences"] = [{"text": t.strip(), "claims": (old[i]["claims"] if i < len(old) else [])} for i, t in enumerate(sentences) if t.strip()]
    store.write_json(pid, "script/script.json", script)
    push_history(pid, f"Edited narration of {sid}")
    return plan(pid)


def insert_scene(pid: str, after: str, script_scene: dict, spec: dict) -> dict:
    """Adds one scene (its narration and its specification) after scene `after`. The other scenes are untouched, so
    only the new scene is narrated and rendered (and a neighbour whose transition depends on it). Returns the plan."""
    board = store.read_json(pid, "storyboard/board.json")
    script = store.read_json(pid, "script/script.json")
    sc = schemas.ScriptScene.model_validate(script_scene).model_dump()
    sp = schemas.SceneSpec.model_validate(dict(spec, id=sc["id"])).model_dump(exclude_none=True)
    if sc["id"] in {s["id"] for s in board["scenes"]} or sc["id"] == END_ID:
        raise ValueError(f"A scene with id {sc['id']} already exists")
    ids = [s["id"] for s in board["scenes"]]
    if after not in ids:
        raise ValueError(f"No scene {after}")
    i = ids.index(after) + 1
    new_board = dict(board, scenes=board["scenes"][:i] + [sp] + board["scenes"][i:])
    new_script = dict(script, scenes=[s for s in script["scenes"] if s["id"] in ids[:i]] + [sc] +
                      [s for s in script["scenes"] if s["id"] in ids[i:]])
    gate = gates.storyboard_gate({"scenes": [sp]}, {"scenes": [sc]}, store.read_json(pid, "research/facts.json", {}),
                                 render_settings(pid)["theme"])
    bad = [c for c in gate["criteria"] if not c["passed"] and c["name"] != "One specification per script scene"]
    if bad:
        raise ValueError("; ".join(f"{c['name']}: {c['detail']}" for c in bad))
    store.write_json(pid, "storyboard/board.json", new_board)
    store.write_json(pid, "script/script.json", new_script)
    push_history(pid, f"Added scene {sc['id']} after {after}")
    return plan(pid)


def reorder(pid: str, ids: list[str]) -> dict:
    board = store.read_json(pid, "storyboard/board.json")
    script = store.read_json(pid, "script/script.json")
    if sorted(ids) != sorted(s["id"] for s in board["scenes"]):
        raise ValueError("The new order must contain the same scenes")
    board["scenes"].sort(key=lambda s: ids.index(s["id"]))
    script["scenes"].sort(key=lambda s: ids.index(s["id"]))
    store.write_json(pid, "storyboard/board.json", board)
    store.write_json(pid, "script/script.json", script)
    push_history(pid, "Reordered scenes")
    return plan(pid)


def propose_edit(pid: str, sid: str, instruction: str, ctx: Ctx) -> dict:
    """Natural-language edit: the Animation Producer role proposes a new specification. Nothing is applied here."""
    board = store.read_json(pid, "storyboard/board.json")
    script = store.read_json(pid, "script/script.json")
    spec = next(s for s in board["scenes"] if s["id"] == sid)
    sc = next(s for s in script["scenes"] if s["id"] == sid)
    new = roles.run("scene_editor", {"instruction": instruction, "specification": spec, "narration": [s["text"] for s in sc["sentences"]]}, ctx.meta(pid)).model_dump(exclude_none=True)
    new["id"] = sid
    changed = sorted(k for k in set(spec) | set(new) if spec.get(k) != new.get(k))
    store.write_json(pid, f"storyboard/proposal-{sid}.json", {"instruction": instruction, "spec": new, "changed": changed})
    return {"spec": new, "changed": changed}


def set_override(pid: str, key: str, choice: str) -> None:
    p = store.get_production(pid)
    p.setdefault("overrides", {})[key] = choice
    store.save_production(p)
    s = store.read_json(pid, "strategy/strategy.json")
    if s:
        store.write_json(pid, "strategy/strategy.json", apply_overrides(s, p["overrides"]))
        (store.pdir(pid) / "strategy" / "strategy.md").write_text(strategy_markdown(s, p["title"]), encoding="utf-8")
    for st in ("script", "storyboard", "produce", "export"):
        if p["stages"].get(st, {}).get("state") in ("passed", "awaiting_approval"):
            store.set_stage(pid, st, stale=True)
    knowledge.add_item({"kind": "preference", "category": "User preferences", "title": f"Override: {key}", "body": choice, "tier": "preference",
                        "source": f"Production {pid}", "date": time.strftime("%Y-%m-%d"), "applies": "Recorded from an override; review before reuse", "confidence": "stated by you"})


# ------------------------------------------------------------------ import of prepared role outputs (examples, bridge in bulk)
def import_artifacts(pid: str, facts: dict, strategy: dict, script: dict, board: dict, by: str) -> dict:
    """Validates prepared role outputs against the schemas and runs the same gates as a live run."""
    facts = schemas.Facts.model_validate(facts).model_dump()
    strategy = schemas.Strategy.model_validate(strategy).model_dump()
    script = schemas.Script.model_validate(script).model_dump()
    board = schemas.Storyboard.model_validate(board).model_dump(exclude_none=True)
    p = store.get_production(pid)
    store.write_json(pid, "research/facts.json", facts)
    store.write_json(pid, "strategy/strategy.json", strategy)
    (store.pdir(pid) / "strategy" / "strategy.md").write_text(strategy_markdown(strategy, p["title"]), encoding="utf-8")
    store.write_json(pid, "script/script.json", script)
    store.write_json(pid, "storyboard/board.json", board)
    res = {"research": gates.research_gate(facts), "script": gates.script_gate(script, facts, strategy, _target_seconds(_brief(pid)), None),
           "storyboard": gates.storyboard_gate(board, script, facts)}
    res["strategy"] = {"gate": "strategy", "passed": len(strategy["treatments"]) >= 3, "criteria": [gates._crit("Three treatments compared", len(strategy["treatments"]) >= 3)]}
    for st, g in res.items():
        g["role_output_by"] = by
        _save_gate(pid, g, True)
        store.set_stage(pid, st, state="passed" if g["passed"] else "needs_you", by="automatically", finished=time.time(), imported=by)
    knowledge.note_usage(strategy.get("recipes_used", []), pid)
    push_history(pid, "Storyboard imported")
    return {k: v["passed"] for k, v in res.items()}


def delete_production(pid: str) -> None:
    shutil.rmtree(config.DATA / "productions" / pid, ignore_errors=True)
    store.q("DELETE FROM productions WHERE id=?", (pid,))
    store.q("DELETE FROM jobs WHERE production_id=?", (pid,))
