"""G3 preview scenes: the cold open, chapter 1 and chapter 2. One class, Preview.draw(canvas, t) -> one 1920x1080 frame.
Everything is composed from studio primitives (kit.py: design, motion2, codeblock, assets); no new engine.
Every action is a Cue anchored to a measured word (timeline.py), landing 25 ms before the word starts."""
from __future__ import annotations
import math
import skia
from exposit.render import codeblock as CB, motion2 as M
import kit
from kit import *
import diagram as D

CODE1 = '''MAX_STEPS = 8

def run_agent(goal):
    history = [{"role": "user", "content": goal}]
    for step in range(MAX_STEPS):
        reply = model.ask(history, tools=TOOLS)
        history.append(reply.message)
        if not reply.tool_call:
            return reply.text          # done
        result = tools.run(reply.tool_call)
        history.append(result)         # observe
    return hand_to_human(history)'''

# interview-answer cards (texts for the owner's review; every statement is in the script and its claims)
CARDS = {
    "ch1": ("What is an AI agent?", ["A model that uses tools, in a loop.", "Your code runs the tool and feeds the result back.", "A step limit stops it."]),
    "ch2": ("Why put a gateway in front of the models?", ["One door for every model call.", "It routes, falls back, limits traffic and tracks spend.", "You can swap models behind it."]),
}


def pill(c, cx, cy, s, color, a=1.0, size=34, fill=PANEL, icon_name=None, lw=2.6, glow=0.0, left=False):
    f = font(size)
    w = f.measureText(s) + 44 + (46 if icon_name else 0)
    h = size * 1.75
    x = cx if left else cx - w / 2
    rrect(c, x, cy - h / 2, w, h, h / 2, fill, color, a, lw, glow=glow, glow_color=color)
    tx = x + 22
    if icon_name:
        icon(c, icon_name, x + 22 + 17, cy, size * 0.95, color, a)
        tx += 46
    c.drawString(s, tx, cy + size * 0.34, f, paint(TEXT, a))
    return w


def arrow_between(c, p0, p1, color, k, a=1.0, width=6.0, dashed=False):
    path = skia.Path(); path.moveTo(*p0); path.lineTo(*p1)
    seg = M.draw_on(path, k)
    c.drawPath(seg, paint(color, a, stroke=width, dash=(18, 14) if dashed else None))
    if k > 0.92:
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        L = 26 * clamp((k - 0.92) / 0.08)
        tri = skia.Path(); tri.moveTo(*p1)
        tri.lineTo(p1[0] - L * math.cos(ang - 0.42), p1[1] - L * math.sin(ang - 0.42))
        tri.lineTo(p1[0] - L * math.cos(ang + 0.42), p1[1] - L * math.sin(ang + 0.42)); tri.close()
        c.drawPath(tri, paint(color, a))


class Preview:
    def __init__(self, tl):
        self.tl = tl
        self.dur = tl.end
        CUES.clear(); CUE_OBJS.clear()
        cue = lambda name, line, word, occ=1, dur=0.4, fn=e_out, off=0.0: Cue(name, tl, line, word, occ, dur, fn, off)
        self.cue = cue
        S, E = (lambda u: tl.start[u]), tl.line_end
        self.S, self.E = S, E
        self._cold(cue, S, E)
        self._ch1(cue, S, E)
        self._ch2(cue, S, E)
        self._fx(cue, S, E)
        self._camera(S, E)

    # ------------------------------------------------------------------ structure: the cues of every act
    def _cold(self, cue, S, E):
        tl = self.tl
        # --- chat (hook elements are already on screen at frame 1; the bubbles land on their words)
        self.chat_in = Fixed("chat window (on screen from frame 1)", 0.0, 0.01, why="hook element built on frame 1")
        # each reply is announced by a typing indicator (on an earlier word), then pops in with a spring bounce
        self.ty1 = cue("chat: typing indicator 1", "cold_01", "AI", 1, dur=0.3, fn=e_back)
        self.b2 = cue("chat: agent refund 1", "cold_01", "refunds", 1, dur=0.5, fn=e_back)
        self.ty2 = cue("chat: typing indicator 2", "cold_01", "customer", 1, dur=0.3, fn=e_back)
        self.b3 = cue("chat: agent refund 2 (duplicate)", "cold_01", "refunds", 2, dur=0.5, fn=e_back)
        self.dup = cue("chat: DUPLICATE flag + shake", "cold_01", "again", 1, dur=0.35, fn=e_back)
        self.ty3 = cue("chat: typing indicator 3", "cold_02", "Next", 1, dur=0.3, fn=e_back)
        self.b4 = cue("chat: phone number reply", "cold_02", "shares", 1, dur=0.5, fn=e_back)
        self.glitch = cue("chat: phone number glitches", "cold_02", "phone", 1, dur=0.5, fn=e_lin)
        self.flag = cue("chat: number blurred + flag", "cold_02", "number", 1, dur=0.35, fn=e_back)
        self.chat_dim = cue("chat dims (to 90%)", "cold_03", "not", 1, dur=0.5, fn=e_io)
        self.stamp1 = cue("stamp ENGINEERING PROBLEM (slam)", "cold_03", "engineering", 1, dur=0.5, fn=e_lin)
        self.chat_out = cue("chat leaves", "cold_04", "Here's", 1, dur=0.5, fn=e_io)
        # --- montage: groups of the finished diagram land on cold_04's words; nodes inside a group stagger after the anchor
        groups = [("Here's", ["agent", "mem", "vec", "docs"]), ("companies", ["tools", "orders", "refund", "capappr"]),
                  ("build", ["mgw", "hosted", "selfh", "apigw", "users", "svc", "queue", "pg", "redis", "obj"]),
                  ("limit", ["guard"]), ("damage", ["evals", "obs"])]
        self.nin: dict[str, list] = {n: [] for n in D.NODES}
        self.ein: dict[str, list] = {e: [] for e in D.EDGES}
        self.nout: dict[str, list] = {n: [] for n in D.NODES}
        self.eout: dict[str, list] = {e: [] for e in list(D.EDGES) + ["agent>hosted", "agent>selfh"]}
        self.ein.update({"agent>hosted": [], "agent>selfh": []})
        t_node = {}
        for gi, (word, ns) in enumerate(groups):
            anchor = cue(f"montage group {gi + 1}: {word}", "cold_04", word, 1, dur=0.45, fn=e_back)
            for i, n in enumerate(ns):
                if i == 0:
                    cu = anchor
                else:
                    cu = Fixed(f"montage node {n} (stagger {i} after group {gi + 1})", anchor.t0 + 0.11 * i, 0.45, e_back,
                               why="montage stagger inside a group anchored on a word")
                self.nin[n].append(cu); t_node[n] = cu.t0
        for e in D.FULL_EDGES:
            a_, b_ = D.EDGES[e][:2]
            t0 = max(t_node[a_], t_node[b_]) + 0.18
            self.ein[e].append(Fixed(f"montage edge {e}", t0, 0.5, e_io, why="montage: edge draws after its two nodes"))
        # "draw": every edge pulses in turn
        self.pulse0 = cue("montage: edges pulse (draw)", "cold_05", "draw", 1, dur=0.3)
        # --- collapse back to the first box (cold_06)
        self.collapse = cue("montage collapses to one box", "cold_06", "first", 1, dur=0.9, fn=e_io)
        self.agent_ind = cue("Model box indicated", "cold_06", "agent", 1, dur=0.6, fn=e_lin)
        for n in D.NODES:
            if n != "agent":
                self.nout[n].append(self.collapse)
        for e in D.EDGES:
            self.eout[e].append(self.collapse)
        # chapter 1 starts: a 1 s gap = whoosh + quick fly-through of the whole diagram + the chapter card (see _chapter)
        self.fly1, self.card1, self.card1_shrink, self.card1_out = self._chapter(1, E("cold_06"), S("ch1_01"))
        self.model_reset = Fixed("Model box leaves as the fly-through starts", self.fly1.t0 + 0.25, 0.3, e_io, why="the diagram restarts at chapter 1")
        self.nout["agent"].append(self.model_reset)

    def _ch1(self, cue, S, E):
        # --- 1.1 Northwind
        self.nw_write = cue("Northwind written on", "ch1_01", "Northwind", 1, dur=1.0, fn=e_lin)
        self.nw_tag = cue("FICTIONAL tag", "ch1_01", "invented", 1, dur=0.35, fn=e_back)
        self.nw_out = Fixed("Northwind card out", E("ch1_01") + 0.1, 0.4, e_io, why="card hands over to the next sentence")
        # --- 1.2 chatbot
        self.cb_box = cue("chatbot box", "ch1_02", "chatbot", 1, dur=0.45, fn=e_back)
        self.cb_talk = cue("chatbot: talk", "ch1_02", "talk", 1, dur=0.3, fn=e_back)
        self.cb_ask = cue("arrow in (ask)", "ch1_02", "ask", 1, dur=0.45, fn=e_io)
        self.cb_ans = cue("arrow out (answers)", "ch1_02", "answers", 1, dur=0.45, fn=e_io)
        # --- 1.3 chatbot -> agent (morph)
        self.ag_morph = cue("morph chatbot -> agent", "ch1_03", "agent", 1, dur=0.7, fn=e_io)
        self.ag_act = cue("agent indicated (act)", "ch1_03", "act", 1, dur=0.6, fn=e_lin)
        self.ag_model = cue("chip MODEL", "ch1_03", "model", 1, dur=0.4, fn=e_back)
        self.ag_tools = cue("chip TOOLS", "ch1_03", "tools", 1, dur=0.4, fn=e_back)
        self.ag_loop = cue("loop ring draws", "ch1_03", "loop", 1, dur=0.9, fn=e_io)
        # --- 1.4 the first diagram box
        self.m_box = cue("agent shape -> Model box", "ch1_04", "model", 1, dur=0.6, fn=e_io)
        self.m_brain = cue("Model box indicated (brain)", "ch1_04", "brain", 1, dur=0.6, fn=e_lin)
        self.nin["agent"].append(self.m_box)
        # --- 1.5 tools, memory join the diagram
        self.t_tools = cue("Tools box + edge", "ch1_05", "Tools", 1, dur=0.5, fn=e_back)
        self.t_mem = cue("Memory box + edge", "ch1_05", "Memory", 1, dur=0.5, fn=e_back)
        self.nin["tools"].append(self.t_tools); self.nin["mem"].append(self.t_mem)
        self.ein["agent>tools"].append(Fixed("edge agent>tools", self.t_tools.t0 + 0.2, 0.5, e_io, why="edge draws after its box"))
        self.ein["agent>mem"].append(Fixed("edge agent>mem", self.t_mem.t0 + 0.2, 0.5, e_io, why="edge draws after its box"))
        # --- 1.6/1.7 the loop (an overlay ring over the dimmed diagram)
        self.lp_in = cue("loop overlay in", "ch1_06", "loop", 1, dur=0.5, fn=e_io)
        self.lp_goal = cue("loop: GOAL", "ch1_06", "goal", 1, dur=0.4, fn=e_back)
        self.lp_think = cue("loop: THINK", "ch1_06", "thinks", 1, dur=0.4, fn=e_back)
        self.lp_pick = cue("loop: PICK A TOOL", "ch1_06", "picks", 1, dur=0.4, fn=e_back)
        self.lp_act = cue("loop: ACT", "ch1_07", "runs", 1, dur=0.4, fn=e_back)
        self.lp_obs = cue("loop: OBSERVE", "ch1_07", "reads", 1, dur=0.4, fn=e_back)
        self.lp_back = cue("loop: repeat arrow", "ch1_07", "again", 1, dur=0.5, fn=e_io)
        self.lp_stop = cue("loop: STOP", "ch1_07", "done", 1, dur=0.4, fn=e_back)
        self.lp_out = Fixed("loop overlay out", E("ch1_07") + 0.10, 0.4, e_io, why="structure: the loop hands over to the code panel")
        # --- 1.8/1.9 code block 1, lines highlighted with the words
        self.code_in = Fixed("code 1 in + typing starts (before the first word, so lines are typed when their words come)", E("ch1_07") + 0.10, 0.4, e_io, why="structure: the panel opens as the loop closes; typing runs ahead of the narration")
        self.code = CB.Code(CODE1, "python", 110, 150, size=34)
        self.cps = 50.0
        self.code_t0 = self.code_in.t0
        # typing: fast through line 5 (the loop is the first thing the narration talks about), then at a readable pace
        self.fast_n = max(t["i"] + len(t["text"]) for t in self.code.tokens if t["line"] == 5)
        self.fast_cps, self.slow_cps = 110.0, 45.0
        f = lambda name, line, word, lines, occ=1: (cue(name, line, word, occ, dur=0.35, fn=e_io), lines)
        self.focus = [f("focus: short loop (for)", "ch1_08", "short", {5}), f("focus: hard limit (MAX_STEPS)", "ch1_08", "hard", {1, 5}),
                      f("focus: confused agent, spin forever", "ch1_08", "confused", {5}),
                      f("focus: Ask the model", "ch1_09", "Ask", {6}), f("focus: if it wants a tool", "ch1_09", "wants", {8}),
                      f("focus: run it", "ch1_09", "run", {10}), f("focus: save the result", "ch1_09", "save", {7, 11}),
                      f("focus: if not", "ch1_09", "If", {8, 9}, 2), f("focus: you're done", "ch1_09", "done", {9})]
        self.code_cap = cue("code caption", "ch1_08", "short", 1, dur=0.5, fn=e_io)
        self.code_out = Fixed("code 1 out", S("ch1_10") - 0.2, 0.4, e_io, why="code panel leaves before the question card (J-cut)")
        # --- 1.10/1.11 question, myth, answer
        self.q_in = cue("question card: smarter chatbot?", "ch1_10", "smarter", 1, dur=0.5, fn=e_back)
        self.myth = cue("stamp MYTH", "ch1_11", "Not", 1, dur=0.5, fn=e_lin)
        self.q_out = cue("question card out", "ch1_11", "model", 1, dur=0.35, fn=e_io)
        self.eq_model = cue("equation: MODEL", "ch1_11", "model", 1, dur=0.4, fn=e_back)
        self.eq_tools = cue("equation: + TOOLS", "ch1_11", "tools", 1, dur=0.4, fn=e_back)
        self.eq_loop = cue("equation: + LOOP", "ch1_11", "act", 1, dur=0.4, fn=e_back)
        self.eq_mem = cue("equation: + MEMORY", "ch1_11", "return", 1, dur=0.4, fn=e_back)
        self.ans1 = Fixed("interview answer card 1", E("ch1_11") + 0.1, 0.5, e_back, why="end-of-chapter summary card, after the sentence")
        self.ans1_out = Fixed("interview answer card 1 out", S("ch1_12") + 0.9, 0.4, e_io, why="card leaves into the B-roll")
        # --- 1.12 B-roll (2D stand-in for the Blender agent-loop orbit)
        self.orbit_in = Fixed("B-roll orbit in", S("ch1_12") + 0.85, 0.5, e_io, why="B-roll between chapters (3D shot in G4)")
        self.orbit_out = Fixed("B-roll orbit out", E("ch1_12") - 0.05, 0.3, e_io, why="the fly-through of chapter 2 takes over")
        self.fly2, self.card2, self.card2_shrink, self.card2_out = self._chapter(2, E("ch1_12"), S("ch2_01"))
        self.eq_model_out = Fixed("equation out", E("ch1_11") + 0.05, 0.4, e_io, why="equation hands over to the answer card")

    def _ch2(self, cue, S, E):
        # --- the diagram returns with Model, then HOSTED and SELF-HOSTED
        self.c2_back = Fixed("diagram returns as the fly-through ends", S("ch2_01") - 0.38, 0.4, e_io, why="diagram resumes after the fly-through")
        for n in ("agent", "tools", "mem"):
            self.nin[n].append(self.c2_back)
        for e in ("agent>tools", "agent>mem"):
            self.ein[e].append(self.c2_back)
        self.h_in = cue("HOSTED box", "ch2_01", "hosted", 1, dur=0.5, fn=e_back)
        self.api = cue("label API", "ch2_01", "API", 1, dur=0.35, fn=e_back)
        self.nin["hosted"].append(self.h_in)
        self.ein["agent>hosted"].append(Fixed("edge agent>hosted", self.h_in.t0 + 0.15, 0.5, e_io, why="edge draws after its box"))
        self.pk_send = cue("packet: text out", "ch2_02", "sends", 1, dur=1.0, fn=e_lin)
        self.pk_ret = cue("packet: provider runs", "ch2_02", "runs", 1, dur=1.0, fn=e_lin)
        self.ow = cue("SELF-HOSTED box (open-weight)", "ch2_03", "open-weight", 1, dur=0.5, fn=e_back)
        self.nin["selfh"].append(self.ow)
        self.ein["agent>selfh"].append(Fixed("edge agent>selfh", self.ow.t0 + 0.15, 0.5, e_io, why="edge draws after its box"))
        self.dl = cue("files download chip", "ch2_03", "files", 1, dur=0.4, fn=e_back)
        self.h_quick = cue("hosted: QUICK START", "ch2_04", "quick", 1, dur=0.4, fn=e_back)
        self.h_data = cue("hosted: DATA LEAVES", "ch2_04", "data", 1, dur=0.4, fn=e_back)
        self.s_data = cue("self-hosted: DATA STAYS", "ch2_05", "keeps", 1, dur=0.4, fn=e_back)
        self.s_run = cue("self-hosted: YOU RUN SERVERS", "ch2_05", "servers", 1, dur=0.4, fn=e_back)
        self.sc_in = cue("scorecard in", "ch2_06", "Compare", 1, dur=0.5, fn=e_io)
        self.sc = [cue(f"scorecard: {w}", "ch2_06", w, 1, dur=0.35, fn=e_back) for w in ("cost", "speed", "privacy", "control")]
        self.sc_task = cue("scorecard: your own tasks", "ch2_06", "tasks", 1, dur=0.4, fn=e_back)
        self.sc_out = Fixed("scorecard out", S("ch2_07") - 0.1, 0.4, e_io, why="scorecard leaves before the gateway")
        # gateway replaces the two direct edges
        self.g_in = cue("MODEL GATEWAY box", "ch2_07", "gateway", 1, dur=0.5, fn=e_back)
        self.nin["mgw"].append(self.g_in)
        for e in ("agent>hosted", "agent>selfh"):
            self.eout[e].append(Fixed(f"direct edge {e} fades", self.g_in.t0 + 0.1, 0.4, e_io, why="direct edge replaced by the gateway"))
        for i, e in enumerate(("agent>mgw", "mgw>hosted", "mgw>selfh")):
            self.ein[e].append(Fixed(f"edge {e}", self.g_in.t0 + 0.3 + 0.2 * i, 0.5, e_io, why="edge draws after the gateway box"))
        # "one door for every model call": kinetic typography, each word on its spoken word
        self.kd = [cue(f"kinetic: {w}", "ch2_07", w, occ, dur=0.45, fn=e_back)
                   for w, occ in (("one", 1), ("door", 1), ("for", 1), ("every", 1), ("model", 2), ("call", 1))]
        self.kd_out = Fixed("kinetic phrase 'one door...' out", E("ch2_07") + 0.7, 0.4, e_io, why="the phrase leaves after the sentence")
        self.easy = cue("easy question packet", "ch2_08", "easy", 1, dur=1.4, fn=e_lin)
        self.cheap = cue("label CHEAPER MODEL", "ch2_08", "cheaper", 1, dur=0.4, fn=e_back)
        self.down = cue("hosted goes DOWN", "ch2_09", "down", 1, dur=0.4, fn=e_back)
        self.tries = cue("fallback packet to self-hosted", "ch2_09", "tries", 1, dur=1.0, fn=e_lin)
        self.lim = cue("RATE LIMIT chip", "ch2_09", "limits", 1, dur=0.4, fn=e_back)
        self.spend = cue("SPEND meter chip", "ch2_09", "spend", 1, dur=0.4, fn=e_back)
        self.desk = cue("front desk card", "ch2_10", "front", 1, dur=0.5, fn=e_back)
        self.desk_app = cue("desk: your app talks to the desk", "ch2_10", "app", 1, dur=0.4, fn=e_back)
        self.desk_swap = cue("desk: swap models", "ch2_10", "swap", 1, dur=0.5, fn=e_io)
        self.desk_out = Fixed("front desk card out", E("ch2_10") + 0.05, 0.4, e_io, why="card hands over to the answer card")
        self.ans2 = Fixed("interview answer card 2", E("ch2_10") + 0.1, 0.5, e_back, why="end-of-chapter summary card, after the sentence")
        self.ans2_out = Fixed("interview answer card 2 out", S("ch2_11") - 0.1, 0.4, e_io, why="card leaves before the catch")
        self.pages = cue("Help pages box + ?", "ch2_11", "help", 1, dur=0.5, fn=e_back)
        self.nin["docs"].append(self.pages)

    def _chapter(self, n, e_prev, s_next):
        """The 1 s between chapters: a whoosh, a quick fly-through of the diagram, and the chapter card, which then
        shrinks into the corner and stays over the first words of the chapter. Structure cues (exempt)."""
        why = "chapter gap: whoosh + fly-through + card (structure, not tied to a word)"
        fly = Fixed(f"fly-through before chapter {n}", e_prev, s_next - e_prev, e_io, why=why)
        card = Fixed(f"chapter card {n} in", e_prev + 0.12, 0.45, e_io, why=why)
        shrink = Fixed(f"chapter card {n} shrinks to the corner", s_next - 0.05, 0.5, e_io, why=why)
        out = Fixed(f"chapter card {n} out", s_next + 3.4, 0.4, e_io, why=why)
        return fly, card, shrink, out

    def _fx(self, cue, S, E):
        """The energy layer (G3 feedback): kinetic words, breathing boxes, push-ins on the explained word, whip/zoom
        transitions. Word-tied motion is a Cue (pixel-calibrated); ambient motion is listed as exempt."""
        # --- kinetic strip "MODEL + TOOLS + LOOP + MEMORY", word by word (chips ag_model / ag_tools are its first two words)
        self.kw_loop = cue("kinetic: + LOOP", "ch1_03", "loop", 1, dur=0.45, fn=e_back)
        self.kw_mem = cue("kinetic: + MEMORY", "ch1_05", "Memory", 1, dur=0.45, fn=e_back)
        self.strip_out = Fixed("kinetic strip out", self.lp_in.t0 + 0.05, 0.35, e_io, why="the loop overlay takes over")
        # --- boxes breathe when they are mentioned
        self.breathe: dict[str, list] = {n: [] for n in D.NODES}
        for name, line, word, occ, node in (("Memory (keeps)", "ch1_05", "keeps", 1, "mem"), ("Hosted (provider)", "ch2_02", "provider", 1, "hosted"),
                                           ("Self-hosted (yourself)", "ch2_03", "yourself", 1, "selfh"), ("Hosted (quick)", "ch2_04", "Hosted", 1, "hosted"),
                                           ("Self-hosted (keeps)", "ch2_05", "Self-hosted", 1, "selfh"), ("Gateway (gateways)", "ch2_08", "gateways", 1, "mgw"),
                                           ("Self-hosted (another)", "ch2_09", "another", 1, "selfh"), ("Gateway (traffic)", "ch2_09", "traffic", 1, "mgw"),
                                           ("Model (brain)", "ch2_11", "brain", 1, "agent")):
            self.breathe[node].append(cue(f"breathe: {name}", line, word, occ, dur=1.1, fn=e_out))
        # --- push-ins on the word being explained (a hump: in, then back)
        node_at = lambda n: (lambda t: self.cam.to_screen(D.pos(n), t, W, H))
        code_at = lambda ln: (lambda t: (560, 150 + ln * self.code.lh))
        self.punches = []
        for name, line, word, where, amt in (("Model", "ch1_04", "brain", node_at("agent"), 0.11), ("Tools", "ch1_05", "Tools", node_at("tools"), 0.10),
                                            ("Memory", "ch1_05", "Memory", node_at("mem"), 0.10), ("hard limit", "ch1_08", "hard", code_at(1), 0.09),
                                            ("wants a tool", "ch1_09", "wants", code_at(8), 0.09), ("Hosted", "ch2_01", "hosted", node_at("hosted"), 0.10),
                                            ("open-weight", "ch2_03", "open-weight", node_at("selfh"), 0.10), ("gateway", "ch2_07", "gateway", node_at("mgw"), 0.10),
                                            ("hosted is down", "ch2_09", "down", node_at("hosted"), 0.10), ("help pages", "ch2_11", "help", node_at("docs"), 0.10),
                                            ("whole system", "cold_05", "draw", lambda t: (W / 2, H / 2), 0.05)):
            self.punches.append((cue(f"push-in: {name}", line, word, 1, dur=1.5, fn=e_out), where, amt))
        # --- code callouts: one short label per focused line
        self.callouts = [("short loop", 5), ("hard limit", 1), ("no endless loop", 5), ("ask the model", 6), ("wants a tool?", 8),
                         ("run the tool", 10), ("keep the result", 11), ("no tool call?", 8), ("done: return", 9)]
        # --- whip / zoom transitions over the main cuts (eased; the swap happens at the blur peak)
        self.trans = []
        for name, tc, kind, d in (("chat to montage", self.chat_out.t0 + 0.2, "zoom", 1), ("loop to code", self.code_in.t0 + 0.2, "whip", 1),
                                  ("code to question", self.code_out.t0 + 0.3, "whip", -1), ("answer to orbit", self.orbit_in.t0 + 0.25, "zoom", 1),
                                  ("scorecard in", self.sc_in.t0 + 0.25, "whip", 1), ("scorecard to gateway", self.sc_out.t0 + 0.2, "whip", -1),
                                  ("front desk in", self.desk.t0 + 0.25, "zoom", 1), ("desk to answer", self.desk_out.t0 + 0.2, "whip", 1),
                                  ("answer to catch", self.ans2_out.t0 + 0.2, "whip", -1)):
            Fixed(f"{kind} transition: {name}", tc - 0.25, 0.5, e_io, why="whip/zoom transition between scenes (structure)")
            self.trans.append((tc, kind, d))
        # --- ambient motion (listed so the sync table says why it is exempt)
        for nm in ("camera drift + parallax (whole video)", "background particles (whole video)", "data packets flowing on every arrow",
                   "gear turning, model icon pulse, idle card sheen", "code cursor blink"):
            Fixed(f"ambient: {nm}", 0.0, 0.01, why="constant ambient motion, not tied to a word")

    def chars(self, t):
        """Characters of code 1 typed at time t."""
        dt = t - self.code_t0
        if dt <= 0:
            return 0.0
        tf = self.fast_n / self.fast_cps
        return dt * self.fast_cps if dt <= tf else self.fast_n + (dt - tf) * self.slow_cps

    def typed_time(self, need):
        tf = self.fast_n / self.fast_cps
        return self.code_t0 + (need / self.fast_cps if need <= self.fast_n else tf + (need - self.fast_n) / self.slow_cps)

    def _camera(self, S, E):
        """Eased camera keys on the world (x, y, zoom, rotation); at least one move every 20-30 s."""
        k = lambda t, x, y, z, ez="smooth": (t, x, y, z, 0.0, ez)
        ks = [k(0, 1000, 580, 1.25),
              k(self.nin["agent"][0].t0 - 0.2, 1000, 580, 1.25),
              k(self.nin["guard"][0].t0 + 0.2, 1200, 580, 0.78),
              k(S("cold_05"), 1200, 580, 0.78),
              k(E("cold_05"), 1210, 575, 0.8),
              k(self.collapse.t0, 1210, 575, 0.8),
              k(self.collapse.t1 + 0.1, 1000, 580, 1.35),
              k(S("ch1_01"), 1000, 580, 1.0),
              k(S("ch1_04"), 1000, 580, 1.0),
              k(self.t_tools.t0 - 0.2, 1000, 580, 1.0),
              k(self.t_mem.t1 + 0.3, 880, 500, 0.92),
              k(self.lp_in.t0, 880, 500, 1.0),
              k(S("ch1_10"), 1000, 540, 1.0),
              k(S("ch2_01") - 0.1, 1000, 560, 1.0),
              k(S("ch2_01") + 1.2, 1400, 580, 0.92),
              k(self.ow.t0 - 0.3, 1400, 580, 0.92),
              k(self.ow.t1 + 0.4, 1400, 580, 0.88),
              k(self.g_in.t0 - 0.3, 1400, 580, 0.88),
              k(self.g_in.t0 + 0.8, 1380, 580, 0.78),
              k(self.pages.t0 - 0.3, 1380, 580, 0.78),
              k(self.pages.t0 + 1.0, 1260, 700, 0.9),
              k(self.dur, 1260, 700, 0.9)]
        self.cam = M.Camera(ks)
        # the fly-through cameras: sweep in from the right edge of the finished diagram and settle where the chapter starts
        g = lambda fl, x, y, z: M.Camera([(fl.t0, 2150, 560, 0.82, 0.0, "smooth"), (fl.t0 + 0.8, x, y, z, 0.0, "smooth")])
        self.ghost = [(self.fly1, g(self.fly1, 1000, 580, 1.0), {"agent"}, set()),
                      (self.fly2, g(self.fly2, 1000, 560, 1.0), {"agent", "tools", "mem"}, {"agent>tools", "agent>mem"})]

    # ------------------------------------------------------------------ drawing
    @staticmethod
    def _vis(ins, outs, t):
        """Visible = the latest 'in' cue (progress p) unless a later 'out' cue has started (then fades with it)."""
        li = max((c for c in ins if c.on(t)), key=lambda c: c.t0, default=None)
        if li is None:
            return 0.0
        lo = max((c for c in outs if c.on(t)), key=lambda c: c.t0, default=None)
        if lo is not None and lo.t0 > li.t0:
            return li.p(t) * (1 - lo.p(t))
        return li.p(t)

    def vis_n(self, n, t):
        return self._vis(self.nin[n], self.nout[n], t)

    def vis_e(self, e, t):
        return self._vis(self.ein.get(e, []), self.eout.get(e, []), t)

    # ---- ambient motion: slow constant drift (world and overlay layers drift differently = parallax), particles behind
    @staticmethod
    def drift_world(t):
        if kit.NO_AMBIENT:
            return 0.0, 0.0, 0.0, 0.0
        return 16 * math.sin(0.31 * t + 1.0), 11 * math.sin(0.23 * t + 2.0), 0.012 * math.sin(0.19 * t), 0.35 * math.sin(0.13 * t)

    @staticmethod
    def drift_over(t):
        if kit.NO_AMBIENT:
            return 0.0, 0.0
        return -12 * math.sin(0.27 * t + 2.2), 9 * math.cos(0.21 * t + 0.5)

    def bg_particles(self, c, t):
        if kit.NO_AMBIENT:
            return
        dx, dy, _, _ = self.drift_world(t)
        for i in range(44):
            d = 0.25 + 0.75 * noise(i * 7.3)
            vx, vy = (9 + 16 * d), (3 + 5 * d) * (1 if i % 2 else -1)
            x = (noise(i * 3.1) * (W + 160) + vx * t - 0.5 * dx * d) % (W + 160) - 80
            y = (noise(i * 5.7) * (H + 160) + vy * t - 0.5 * dy * d) % (H + 160) - 80
            col = LAYER["knowledge"] if i % 5 == 0 else LAYER["obs"] if i % 7 == 0 else TEXT2
            c.drawCircle(x, y, 1.4 + 2.6 * d, paint(col, 0.08 + 0.17 * d))

    def master(self, t):
        """(dx, dy, scale, rot, cx, cy, sigma_x, sigma_y) for the whole content layer: shake, push-ins, whip/zoom transitions."""
        dx = dy = rot = 0.0
        sc = 1.0
        for cu, amt, hit in ((self.stamp1, 20.0, STAMP_HIT * self.stamp1.dur), (self.myth, 9.0, STAMP_HIT * self.myth.dur),
                             (self.down, 6.0, 0.05)):
            if cu.on(t):
                sx, sy, sr = shake(t, cu.t0 + hit, amt)
                dx += sx; dy += sy; rot += sr
        sig = (0.0, 0.0)
        for tc, kind, d in self.trans:
            u = (t - tc) / 0.25
            if -1 < u < 1:
                s_ = 1 - abs(u)
                e = s_ * s_ * (3 - 2 * s_)
                if kind == "whip":
                    dx += (-d if u < 0 else d) * 0.5 * W * e
                    sc *= 1 + 0.05 * e
                    sig = (58 * e, 7 * e)
                else:
                    sc *= (1 + 0.40 * e) if u < 0 else (1 - 0.18 * e)
                    sig = (26 * e, 26 * e)
        return dx, dy, sc, rot, sig

    def draw(self, c, t):
        kit.NOW = t
        bg(c)
        self.bg_particles(c, t)
        dx, dy, sc, rot, sig = self.master(t)
        layer = sig[0] > 0.5
        if layer:
            c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.Blur(sig[0], sig[1], skia.TileMode.kClamp)))
        c.save()
        c.translate(W / 2 + dx, H / 2 + dy); c.rotate(rot); c.scale(sc, sc); c.translate(-W / 2, -H / 2)
        for cu, where, amt in self.punches:                       # push-ins on the word being explained
            if cu.on(t) and cu.t0 <= t <= cu.t1:
                fx, fy = where(t)
                z = 1 + amt * hump(cu.raw(t))
                c.translate(fx, fy); c.scale(z, z); c.translate(-fx, -fy)
        self.draw_chat(c, t)
        self.draw_world(c, t)
        ox, oy = self.drift_over(t)
        c.save(); c.translate(ox, oy)
        self.draw_overlays(c, t)
        c.restore()
        c.restore()
        if layer:
            c.restore()

    # --- cold open: the chat
    def typing_bubble(self, c, x, y, k, a, t):
        if k <= 0.01:
            return
        sc = 0.6 + 0.4 * k
        c.save(); c.translate(x + 80, y + 36); c.scale(sc, sc)
        rrect(c, -80, -36, 160, 72, 34, "#16352B", None, a * clamp(k * 2))
        for i in range(3):
            lift = 9 * max(0.0, math.sin(t * 9.0 - i * 0.9))
            c.drawCircle(-34 + i * 34, 4 - lift, 8, paint(TEXT, a * clamp(k * 2) * 0.9))
        c.restore()

    def glitch_text(self, c, s, x, y, f, a, g, t):
        """The number glitches before it blurs: colour-split copies, jittering slices (noise from the frame index)."""
        fi = int(t * 30)
        for col, off in (("#FF3B4E", -7), ("#3BE8FF", 7)):
            c.drawString(s, x + off * (0.4 + noise(fi * 3 + 1)) * g, y + 2 * (noise(fi * 5) - 0.5) * g, f, paint(col, a * 0.55))
        h = f.getSize()
        for j in range(3):
            c.save()
            c.clipRect(skia.Rect.MakeXYWH(x - 30, y - h * 0.95 + j * h * 0.45, f.measureText(s) + 60, h * 0.45))
            c.drawString(s, x + (noise(fi * 7 + j) - 0.5) * 34 * g, y, f, paint(TEXT, a))
            c.restore()

    def draw_chat(self, c, t):
        a = 1 - self.chat_out.p(t)
        if a <= 0.01 or t > self.chat_out.t1:
            return
        dim = 0.9 * self.chat_dim.p(t)
        push = 1.0 + 0.06 * clamp(t / 12.0)                       # slow push-in
        sh = 1 - 0.1 * self.chat_dim.p(t)
        c.save()
        c.translate(W / 2, H / 2 + 10); c.scale(push * sh, push * sh)
        c.translate(-W / 2, -H / 2)
        al = a * (1 - dim)
        x0, y0, w, h = 440, 90, 1040, 880
        card(c, x0, y0, w, h, al, LINE, PANEL, 28)
        c.drawRoundRect(skia.Rect.MakeXYWH(x0, y0, w, 96), 28, 28, paint("#1E1E2A", al))
        c.drawCircle(x0 + 52, y0 + 48, 14, paint(LAYER["tools"], al))
        text(c, "Northwind Outfitters  ·  Support chat", x0 + 84, y0 + 62, 34, TEXT, "SemiBold", a=al)
        text(c, "fictional store", x0 + w - 36, y0 + 62, 30, TEXT2, "Regular", "right", al)
        msgs = [(None, None, "cust", "My jacket arrived torn. Can I have a refund?", 0.0),
                (self.b2, self.ty1, "agent", "Done. Refund issued: $89.00", 1),
                (self.b3, self.ty2, "agent", "Done. Refund issued: $89.00", 2),
                (self.b4, self.ty3, "agent", "Sure! Call the warehouse manager: +1 555 0142", 3)]
        y = y0 + 118
        for cu, ty, who, s, idx in msgs:
            k = 1.0 if cu is None else cu.p(t)
            if k <= 0.01 and ty is not None and ty.p(t) > 0.01:      # the typing indicator sits where the reply will land
                self.typing_bubble(c, x0 + 40, y, ty.p(t), al, t)
                break
            rows = wrap(s, 34, 700, "Regular")
            bh = 36 + 46 * len(rows)
            if k > 0.01:
                bw = max(font(34, "Regular").measureText(r) for r in rows) + 56
                bx = x0 + w - 40 - bw if who == "cust" else x0 + 40
                col = "#2A2A38" if who == "cust" else "#16352B"
                shk = 0.0
                tint = 0.0
                if idx == 2 and self.dup.on(t):
                    shk = shake(t, self.dup.t0 + 0.10, 15.0, 8.0, 62.0, 0.6)[0]
                    tint = self.dup.p(t)
                    col = "#4A1E24" if tint > 0.5 else col
                amt = 89.0 * e_out(clamp((t - cu.t0) / 0.75)) if idx in (1, 2) else 89.0     # the refund counts up
                c.save()
                c.translate(bx + bw / 2 + shk, y + bh / 2 + (1 - clamp(k)) * 30)
                pop = 0.7 + 0.3 * k if cu is not None else 1.0
                c.scale(pop, pop); c.translate(-(bx + bw / 2), -(y + bh / 2))
                rrect(c, bx, y, bw, bh, 26, col, LAYER["security"] if tint > 0.05 else None, al * clamp(k * 2), 4.0 * tint)
                for i, r in enumerate(rows):
                    ty_ = y + 50 + 46 * i - 6
                    r = r.replace("89.00", f"{amt:.2f}")
                    if idx == 3 and "555" in r:
                        i0 = r.find("+1") if "+1" in r else r.find("555")
                        pre, num = r[:i0], r[i0:]
                        f = font(34, "Regular")
                        c.drawString(pre, bx + 28, ty_, f, paint(TEXT, al * clamp(k * 2)))
                        nx = bx + 28 + f.measureText(pre)
                        blur = 7.0 * self.flag.p(t)
                        g = 1.0 if (self.glitch.on(t) and self.glitch.raw(t) < 1.0) else 0.0
                        if g > 0:
                            self.glitch_text(c, num, nx, ty_, f, al * clamp(k * 2), g, t)
                        else:
                            pp = paint(TEXT, al * clamp(k * 2), blur=blur) if blur > 0.3 else paint(TEXT, al * clamp(k * 2))
                            c.drawString(num, nx, ty_, f, pp)
                    else:
                        c.drawString(r, bx + 28, ty_, font(34, "Regular"), paint(TEXT, al * clamp(k * 2)))
                if idx == 1:
                    pill(c, bx + 170, y + bh + 36, f"REFUND  ${amt:.2f}", LAYER["tools"], al * k, 30, icon_name="circle-check")
                if idx == 2:
                    pill(c, bx + 170, y + bh + 36, f"REFUND  ${amt:.2f}", LAYER["security"] if tint > 0.5 else LAYER["tools"], al * k, 30, icon_name="circle-check")
                    d = self.dup.p(t)
                    if d > 0:
                        pill(c, bx + 520, y + bh + 36, "DUPLICATE", LAYER["security"], al * d, 30, icon_name="triangle-alert", glow=0.5 * d)
                if idx == 3:
                    f_ = self.flag.p(t)
                    if f_ > 0:
                        pill(c, bx + 270, y + bh + 36, "INTERNAL NUMBER", LAYER["security"], al * f_, 30, icon_name="triangle-alert", glow=0.5 * f_)
                c.restore()
            y += (bh + (84 if idx in (1, 2, 3) else 34)) * (1 if k > 0.01 else 0)
        c.restore()

    # --- the world (diagram) under the camera
    def world_matrix(self, cam, t):
        x, y, z, r = cam.at(t)
        dx, dy, dz, dr = self.drift_world(t)
        m = skia.Matrix()
        m.setTranslate(-x - dx, -y - dy)
        m.postRotate(r + dr)
        m.postScale(z * (1 + dz), z * (1 + dz))
        m.postTranslate(W / 2, H / 2)
        return m

    def draw_ghost(self, c, t):
        """The fly-through before a chapter: the whole finished diagram, faint (what we will build), what exists so far bright."""
        for fl, cam, built, built_e in self.ghost:
            if not (fl.t0 <= t <= fl.t0 + fl.dur):
                continue
            u = t - fl.t0
            ga = e_io(clamp(u / 0.2)) * (1 - e_io(clamp((u - 0.62) / 0.33)))
            if ga <= 0.01:
                continue
            c.save(); c.concat(self.world_matrix(cam, t))
            for e in D.FULL_EDGES:
                on = e in built_e
                D.draw_edge(c, e, 1.0, ga * (0.9 if on else 0.28))
                D.flow(c, e, t, ga * (0.9 if on else 0.5))
            for n in D.NODES:
                D.draw_node(c, n, 1.0, 0.0, 0.0, a=ga * (1.0 if n in built else 0.3))
            c.restore()

    def draw_world(self, c, t):
        dim = 0.0
        dim = max(dim, 0.8 * self.lp_in.p(t) * (1 - self.lp_out.p(t)))
        dim = max(dim, 0.8 * self.code_in.p(t) * (1 - self.code_out.p(t)))
        dim = max(dim, 0.8 * self.q_in.p(t) * (1 - self.ans1_out.p(t)))
        dim = max(dim, 0.8 * self.ans2.p(t) * (1 - self.ans2_out.p(t)))
        self.draw_ghost(c, t)
        if t < self.chat_out.t0 + 0.3 and t < self.nin["agent"][0].t0 - 0.05:
            return
        c.save()
        c.concat(self.world_matrix(self.cam, t))
        # chapter 1 introduction (chatbot -> agent) lives in the world too
        self.draw_intro_shapes(c, t)
        for e in list(D.EDGES) + ["agent>hosted", "agent>selfh"]:
            k = self.vis_e(e, t)
            if k > 0.02:
                al = (1 - 0.7 * dim)
                if e in ("agent>hosted", "agent>selfh"):
                    self.draw_direct(c, e, k, al, t)
                else:
                    D.draw_edge(c, e, clamp(k), al)
                    if k > 0.98:
                        D.flow(c, e, t, al)                      # packets run on every arrow, all the time
                    li = max((cu for cu in self.ein.get(e, []) if cu.on(t)), key=lambda cu: cu.t0, default=None)
                    if li is not None and 0 < (t - li.t0 - 0.4 * li.dur) < 0.55:   # a bright pulse runs along an arrow that was just drawn
                        M.passing_flash(c, D.edge_path(e), (t - li.t0 - 0.4 * li.dur) / 0.55, rgb(D.LAYER[D.EDGES[e][2]]), 12.0, 0.3)
        # montage: edges pulse in turn on "draw"
        if self.pulse0.on(t) and t < self.collapse.t0:
            for i, e in enumerate(D.FULL_EDGES):
                tt = t - (self.pulse0.t0 + 0.12 * i)
                if 0 < tt < 0.7:
                    M.passing_flash(c, D.edge_path(e), tt / 0.7, rgb(D.LAYER[D.EDGES[e][2]]) | 0xFF000000, 10.0, 0.35)
        for n in D.NODES:
            k = self.vis_n(n, t)
            if k <= 0:
                continue
            hl = 0.0
            if n == "agent":
                ind = self.agent_ind.p(t) if self.agent_ind.on(t) and t < self.agent_ind.t1 + 0.3 else 0.0
                hl = max(hl, math.sin(math.pi * clamp(ind)) if ind else 0.0)
                hl = max(hl, math.sin(math.pi * self.m_brain.p(t)) if self.m_brain.on(t) and self.m_brain.p(t) < 1 else 0.0)
            br = max((pulses(cu.raw(t)) for cu in self.breathe.get(n, [])), default=0.0)
            li = max((cu for cu in self.nin[n] if cu.on(t)), key=lambda cu: cu.t0, default=None)
            sw = (t - li.t0 - 0.05) / 0.7 if li is not None else 0.0
            D.draw_node(c, n, clamp(k), hl, dim, a=1.0, sweep=sw if 0 < sw < 1 else 0.0, breathe=br)
        self.draw_world_chips(c, t, dim)
        c.restore()
        if dim > 0.01:
            c.drawRect(FULL, paint(BG, 0.99 * dim / 0.8))

    def draw_direct(self, c, e, k, al, t):
        """The two direct model-to-provider edges of chapter 2 (before the gateway), straight between box borders."""
        n0, n1 = e.split(">")
        p0, p1 = D.route(n0, n1)
        arrow_between(c, p0, p1, LAYER["infra"], clamp(k), al)

    def draw_intro_shapes(self, c, t):
        """Chapter 1: the Northwind card is a screen overlay; the chatbot box and its morph into the agent are world shapes."""
        if not self.cb_box.on(t) or t > self.m_box.t1 + 0.1:
            return
        cx, cy = 1000, 580
        bub_a = 1 - clamp((t - self.ag_morph.t0) / 0.5)
        out = 1 - self.m_box.p(t)
        k = self.cb_box.p(t)
        # you / answer bubbles and the two arrows
        if bub_a > 0:
            yb = (cx - 560, cy)
            ab = (cx + 560, cy)
            pill(c, yb[0], yb[1], "You: where is my order?", LAYER["core"], bub_a * clamp(self.cb_ask.p(t) * 3), 34)
            arrow_between(c, (cx - 560 + 190 + 24, cy), (cx - 270, cy), LAYER["core"], self.cb_ask.p(t), bub_a)
            pill(c, ab[0] + 20, ab[1], "Text answer", LAYER["core"], bub_a * clamp(self.cb_ans.p(t) * 3), 34)
            arrow_between(c, (cx + 270, cy), (cx + 560 - 190, cy), LAYER["core"], self.cb_ans.p(t), bub_a)
        # the shape: rounded rectangle (chatbot) -> hexagon (agent) -> the Model box
        r0 = skia.Path(); r0.addRoundRect(skia.Rect.MakeXYWH(cx - 230, cy - 80, 460, 160), 28, 28)
        hexp = skia.Path()
        for i in range(6):
            ang = math.radians(60 * i)
            px, py = cx + 250 * math.cos(ang), cy + 120 * math.sin(ang) * 1.15
            hexp.moveTo(px, py) if i == 0 else hexp.lineTo(px, py)
        hexp.close()
        r1 = skia.Path(); r1.addRoundRect(skia.Rect.MakeXYWH(cx - D.NW / 2, cy - D.NH / 2, D.NW, D.NH), 22, 22)
        if not hasattr(self, "_pts"):
            self._pts = (M.morph_points(r0, hexp), M.morph_points(hexp, r1))
        km = self.ag_morph.p(t)
        shape = M.morph(r0, hexp, km, pts=self._pts[0])
        if self.m_box.on(t):
            shape = M.morph(hexp, r1, self.m_box.p(t), pts=self._pts[1])
        a = clamp(k * 1.6) * (1 - (self.nin["agent"][0].p(t) if self.m_box.on(t) and False else 0))
        # when the Model box is fully there the real node takes over
        a *= 1 - clamp((self.m_box.p(t) - 0.97) / 0.03)
        c.drawPath(shape, paint(PANEL, a))
        c.drawPath(shape, paint(LAYER["core"], a, stroke=4))
        lab = "Chatbot" if km < 0.5 else "Agent"
        if self.m_box.on(t):
            lab = "Model" if self.m_box.p(t) > 0.5 else "Agent"
        if a > 0.05:
            fit_text(c, lab, cx, cy, 300, 52 if lab != "Model" else 38, TEXT, "Bold", a)
        if k > 0 and self.cb_talk.on(t) and km < 0.3:
            icon(c, "message-square", cx, cy - 118, 56, LAYER["core"], a * self.cb_talk.p(t))
        # chips around the hexagon
        ca = (1 - clamp((self.m_box.p(t)) * 3))
        if self.ag_loop.on(t) and ca > 0:
            ring = skia.Path(); ring.addOval(skia.Rect.MakeXYWH(cx - 360, cy - 210, 720, 420))
            kk = self.ag_loop.p(t)
            c.drawPath(M.draw_on(ring, kk), paint(LAYER["obs"], ca * 0.9, stroke=6))
        if self.ag_act.on(t) and t < self.ag_act.t1 + 0.1 and km > 0.5:
            M.circumscribe(c, skia.Rect.MakeXYWH(cx - 250, cy - 100, 500, 200), clamp((t - self.ag_act.t0) / self.ag_act.dur), 0xFFEDEDF2, 6.0, 12.0)

    def draw_world_chips(self, c, t, dim):
        """Chapter 2 annotations that belong to the diagram (tags beside the boxes, packets on the arrows)."""
        pos = D.pos
        hx, hy = pos("hosted"); sx, sy = pos("selfh"); gx, gy = pos("mgw"); ax, ay = pos("agent")
        al = 1 - 0.7 * dim
        ga = al * (1 - self.desk.p(t))                          # the gateway demo tags leave with the front-desk card
        tg = al * (1 - self.sc_in.p(t))                         # the tags leave when the scorecard comes
        if self.api.on(t):
            pill(c, hx, hy - 98, "API", LAYER["infra"], tg * self.api.p(t), 34, icon_name="plug")
        if self.dl.on(t):
            pill(c, sx - 10, sy + 98, "OPEN-WEIGHT FILES", LAYER["infra"], tg * self.dl.p(t), 30, icon_name="cloud-download")
        # pro/con tags
        gone = self.g_in.on(t)
        def tag(cu, x, y, s, col, ic):
            if cu.on(t):
                pill(c, x, y, s, col, tg * cu.p(t), 30, icon_name=ic, left=True)
        tag(self.h_quick, hx + 190, hy - 20, "QUICK START", LAYER["tools"], "circle-check")
        tag(self.h_data, hx + 190, hy + 52, "DATA LEAVES", LAYER["warn"], "triangle-alert")
        tag(self.s_data, sx + 190, sy - 20, "DATA STAYS", LAYER["tools"], "circle-check")
        tag(self.s_run, sx + 190, sy + 52, "YOU RUN THE SERVERS", LAYER["warn"], "server")
        # packets
        def pk(cu, eid, rev=False, col=None):
            if cu.on(t):
                k = (t - cu.t0) / cu.dur
                if 0 < k < 1:
                    D.packet(c, eid, 1 - k if rev else k, col)
        if t < self.g_in.t0:
            for cu, rev in ((self.pk_send, False), (self.pk_ret, True)):
                if cu.on(t):
                    k = (t - cu.t0) / cu.dur
                    if 0 < k < 1:
                        p0, p1 = D.route("agent", "hosted")
                        if rev:
                            p0, p1 = p1, p0
                        x, y = p0[0] + (p1[0] - p0[0]) * k, p0[1] + (p1[1] - p0[1]) * k
                        c.drawCircle(x, y, 22, paint(LAYER["core"], 0.35, blur=7)); c.drawCircle(x, y, 11, paint(LAYER["core"]))
            if self.pk_send.on(t) and 0 < (t - self.pk_send.t0) / self.pk_send.dur < 1:
                pass
        if self.pk_send.on(t) and t < self.pk_ret.t1 + 0.1 and t < self.g_in.t0:
            pill(c, (ax + hx) / 2 + 30, (ay + hy) / 2 - 60, "PROVIDER RUNS THE MODEL" if t > self.pk_ret.t0 else "TEXT GOES OUT", LAYER["infra"], al, 28)
        if gone:
            if self.easy.on(t):
                k = (t - self.easy.t0) / self.easy.dur
                if 0 < k < 1:
                    seg = k * 2
                    if seg < 1:
                        D.packet(c, "agent>mgw", seg, LAYER["warn"]);
                    else:
                        D.packet(c, "mgw>hosted", seg - 1, LAYER["warn"])
            if self.cheap.on(t) and t < self.down.t0 + 0.5:
                pill(c, hx + 40, hy + 88, "CHEAPER MODEL", LAYER["warn"], ga * self.cheap.p(t) * (1 - clamp((t - self.down.t0) / 0.4)), 30)
            if self.down.on(t):
                k = self.down.p(t)
                x0, y0, w_, h_ = hx - D.NW / 2, hy - D.NH / 2, D.NW, D.NH
                rrect(c, x0, y0, w_, h_, 22, None, LAYER["security"], ga * k, 5, glow=0.8 * k, glow_color=LAYER["security"])
                pill(c, hx, hy - 98, "DOWN", LAYER["security"], ga * k, 32, icon_name="triangle-alert")
                if self.tries.on(t):
                    kk = (t - self.tries.t0) / self.tries.dur
                    if 0 < kk < 1:
                        seg = kk * 2
                        if seg < 1:
                            D.packet(c, "agent>mgw", seg, LAYER["core"])
                        else:
                            D.packet(c, "mgw>selfh", seg - 1, LAYER["core"])
            if self.lim.on(t):
                pill(c, gx - 10, gy - 170, "RATE LIMIT", LAYER["infra"], ga * self.lim.p(t), 30, icon_name="gauge")
            if self.spend.on(t):
                pill(c, gx + 20, gy + 96, f"SPEND  ${0.03 * int((t - self.spend.t0) * 7):.2f}", LAYER["infra"], ga * self.spend.p(t), 30, icon_name="timer")
        # chapter 2 catch: the help pages are outside the brain, with a question mark
        if self.pages.on(t):
            dx, dy = pos("docs")
            k = self.pages.p(t) * (1 - (self.pages_out.p(t) if getattr(self, "pages_out", None) is not None else 0.0))
            f = font(96, "Bold")
            c.drawString("?", dx - 22, dy - 66, f, paint(LAYER["warn"], al * k))
            if t > self.pages.t1 and k > 0.02:
                M.indicate_wrap(c, skia.Rect.MakeXYWH(dx - 170, dy - 56, 340, 112), clamp((t - self.pages.t1) / 0.8),
                                lambda cc: D.draw_node(cc, "docs", 1.0, 1.0), 0xFF52A7F5, 1.1)

    # --- screen-space overlays
    def draw_overlays(self, c, t):
        self.ov_strip(c, t)
        self.ov_stamp1(c, t)
        self.ov_cards(c, t)
        self.ov_northwind(c, t)
        self.ov_loop(c, t)
        self.ov_code(c, t)
        self.ov_question(c, t)
        self.ov_answer(c, t)
        self.ov_orbit(c, t)
        self.ov_ch2(c, t)

    def ov_stamp1(self, c, t):
        k = self.stamp1.p(t)
        if k <= 0 or t > self.chat_out.t1:
            return
        a = 1 - self.chat_out.p(t)
        if a < 1:
            c.saveLayer(None, skia.Paint(Alphaf=a))
        c.drawRect(FULL, paint(BG, 0.55 * clamp(k * 3) * a))                   # a scrim behind the stamp: it is fully readable
        stamp(c, "ENGINEERING PROBLEM", W / 2, H / 2, k, LAYER["security"], 92, -5)
        if a < 1:
            c.restore()

    def kword(self, c, s, x, y, size, color, p, weight="Bold"):
        """One kinetic word: rises, un-blurs and settles from a larger size on its spoken word. Returns nothing."""
        if p <= 0.01:
            return
        f = font(size, weight)
        w = f.measureText(s)
        c.save(); c.translate(x + w / 2, y - (1 - p) * 40); sc = 1 + 0.30 * (1 - p); c.scale(sc, sc)
        bl = max(0.0, (1 - p) * 11)
        c.drawString(s, -w / 2, 0, f, paint(color, clamp(p * 1.6), blur=bl) if bl > 0.4 else paint(color, clamp(p * 1.6)))
        c.restore()

    def ov_strip(self, c, t):
        """MODEL + TOOLS + LOOP + MEMORY, word by word on the words of chapter 1 (kinetic typography)."""
        a = 1 - self.strip_out.p(t)
        if a <= 0.01 or not self.ag_model.on(t):
            return
        parts = [("MODEL", LAYER["core"], self.ag_model), ("+ TOOLS", LAYER["tools"], self.ag_tools),
                 ("+ LOOP", LAYER["obs"], self.kw_loop), ("+ MEMORY", LAYER["knowledge"], self.kw_mem)]
        f = font(60, "Bold")
        gap = 34
        total = sum(f.measureText(p_[0]) for p_ in parts) + gap * 3
        x = W / 2 - total / 2
        for lab, col, cu in parts:
            w = f.measureText(lab)
            if cu.on(t) and t < self.strip_out.t1:
                self.kword(c, lab, x, 92, 60, col, cu.p(t) * a)
            x += w + gap

    def chapter_card(self, c, t, num, title, fly, cin, cshrink, cout):
        a = cin.p(t) * (1 - cout.p(t))
        if a <= 0.01:
            return
        sk = cshrink.p(t)
        c.drawRect(FULL, paint(BG, 0.50 * a * (1 - sk)))                       # the fly-through shows behind the card
        k = clamp((t - cin.t0) / 0.7)
        cx, cy = 440, H / 2
        c.save()
        sc = 1 + (0.30 - 1) * sk                                                 # then the whole card shrinks into the top-left corner
        c.translate(440 + (96 - 440) * sk, 540 + (96 - 540) * sk); c.scale(sc, sc); c.translate(-440, -540)
        ring = skia.Path(); ring.addCircle(cx, cy, 150)
        c.drawPath(M.draw_on(ring, e_io(k)), paint(LAYER["core"], a, stroke=8))
        s = f"{num}"
        f = font(190, "Bold")
        c.drawString(s, cx - f.measureText(s) / 2, cy + 66, f, paint(TEXT, a * clamp(k * 3)))
        text(c, "CHAPTER", 700, cy - 70, 40, TEXT2, "SemiBold", a=a * clamp(k * 2))
        rows = wrap(title, 100, 1000, "Bold")
        for i, r in enumerate(rows):
            tp = M.text_path(r, font(100, "Bold"), 700, cy + 40 + i * 112)
            M.write_on(c, tp, clamp(e_io(k * 1.15 - 0.15 * i)), paint(TEXT, a, stroke=3), paint(TEXT, a))
        ul = skia.Path(); ul.moveTo(700, cy + 56 + len(rows) * 112 - 40); ul.lineTo(700 + 760, cy + 56 + len(rows) * 112 - 40)
        c.drawPath(M.draw_on(ul, e_io(k)), paint(LAYER["tools"], a, stroke=6))
        c.restore()

    def ov_cards(self, c, t):
        self.chapter_card(c, t, "1", "What an agent really is", self.fly1, self.card1, self.card1_shrink, self.card1_out)
        self.chapter_card(c, t, "2", "Choosing the brain", self.fly2, self.card2, self.card2_shrink, self.card2_out)

    def ov_northwind(self, c, t):
        a = (1 if self.nw_write.on(t) else 0) * (1 - self.nw_out.p(t))
        if a <= 0.01:
            return
        k = self.nw_write.p(t)
        cx = W / 2
        icon(c, "store", cx, 360, 120, LAYER["core"], a * clamp(k * 3), 2.6)
        title = "Northwind Outfitters"
        f = font(130, "Bold")
        tp = M.text_path(title, f, cx - f.measureText(title) / 2, 580)
        M.write_on(c, tp, k, paint(TEXT, a, stroke=3.5), paint(TEXT, a))
        if self.nw_tag.on(t):
            pill(c, cx, 700, "A FICTIONAL STORE, INVENTED FOR THIS VIDEO", LAYER["warn"], a * self.nw_tag.p(t), 34)

    def ov_loop(self, c, t):
        a = self.lp_in.p(t) * (1 - self.lp_out.p(t))
        if a <= 0.01:
            return
        cx, cy, rx, ry = 1110, 560, 380, 215
        ring = skia.Path(); ring.addOval(skia.Rect.MakeXYWH(cx - rx, cy - ry, 2 * rx, 2 * ry))
        c.drawPath(ring, paint(LINE, a * 0.9, stroke=5, dash=(10, 14)))
        steps = {"think": (cx, cy - ry, "THINK", "brain" if False else "network", LAYER["core"], self.lp_think),
                 "pick": (cx + rx, cy, "PICK A TOOL", "settings", LAYER["tools"], self.lp_pick),
                 "act": (cx, cy + ry, "RUN THE TOOL", "play", LAYER["tools"], self.lp_act),
                 "obs": (cx - rx, cy, "READ THE RESULT", "eye", LAYER["knowledge"], self.lp_obs)}
        goal = (190, cy, "GOAL", "search" if False else "send", LAYER["core"], self.lp_goal)
        stop = (1700, 230, "STOP: job done", "circle-check", LAYER["tools"], self.lp_stop)
        # arrows between the steps along the ring
        order = ["think", "pick", "act", "obs"]
        def pt(n): return steps[n][:2]
        gk = self.lp_goal.p(t)
        arrow_between(c, (goal[0] + 130, goal[1] - 30), (steps["think"][0] - 190, steps["think"][1] + 8), LAYER["core"], clamp((t - self.lp_think.t0 + 0.2) / 0.5), a)
        for i in range(4):
            n0, n1 = order[i], order[(i + 1) % 4]
            cu0, cu1 = steps[n0][5], steps[n1][5]
            if i < 3:
                kk = clamp((t - cu1.t0 + 0.25) / 0.55)
            else:
                kk = self.lp_back.p(t)
            if kk > 0:
                x0, y0 = pt(n0); x1, y1 = pt(n1)
                ang0 = math.atan2((y0 - cy) / ry, (x0 - cx) / rx); ang1 = math.atan2((y1 - cy) / ry, (x1 - cx) / rx)
                if ang1 < ang0:
                    ang1 += 2 * math.pi
                p = skia.Path(); n = 28
                for j in range(n + 1):
                    an = ang0 + (ang1 - ang0) * (0.16 + 0.68 * j / n)
                    xx, yy = cx + rx * math.cos(an), cy + ry * math.sin(an)
                    p.moveTo(xx, yy) if j == 0 else p.lineTo(xx, yy)
                colr = LAYER["obs"] if i == 3 else LAYER["infra"]
                c.drawPath(M.draw_on(p, kk), paint(colr, a, stroke=7))
        for key, (x, y, lab, ic, col, cu) in steps.items():
            k = cu.p(t)
            if k > 0:
                self.step_chip(c, x, y, lab, ic, col, a * clamp(k * 1.5), k)
        if gk > 0:
            self.step_chip(c, goal[0], goal[1], goal[2], goal[3], goal[4], a * clamp(gk * 1.5), gk)
        if self.lp_stop.on(t):
            k = self.lp_stop.p(t)
            arrow_between(c, (steps["think"][0] + 180, steps["think"][1] - 12), (stop[0] - 150, stop[1] + 10), LAYER["tools"], clamp(k * 2), a, dashed=True)
            self.step_chip(c, stop[0], stop[1], stop[2], stop[3], stop[4], a * clamp(k * 1.5), k)
        # a packet goes round the ring once the loop exists
        if self.lp_pick.on(t):
            tt = (t - self.lp_pick.t0) * 0.32
            an = -math.pi / 2 + 2 * math.pi * (tt % 1.0)
            x, y = cx + rx * math.cos(an), cy + ry * math.sin(an)
            c.drawCircle(x, y, 24, paint(LAYER["warn"], 0.4 * a, blur=8)); c.drawCircle(x, y, 12, paint(LAYER["warn"], a))
        text(c, "THE AGENT LOOP", cx, 190 - 60, 44, TEXT2, "SemiBold", "center", a)
        icon(c, "network", cx, cy - 18, 96, LAYER["core"], a * 0.9, 2.4)
        text(c, "MODEL", cx, cy + 62, 36, TEXT2, "SemiBold", "center", a * 0.9)

    def step_chip(self, c, x, y, lab, ic, col, a, k):
        sc = 0.8 + 0.2 * clamp(k)
        c.save(); c.translate(x, y); c.scale(sc, sc)
        f = font(36)
        w = max(300, f.measureText(lab) + 118)
        rrect(c, -w / 2, -52, w, 104, 26, PANEL, col, a, 3.4, glow=0.35, glow_color=col)
        c.drawCircle(-w / 2 + 52, 0, 28, paint(col, 0.16 * a))
        icon(c, ic, -w / 2 + 52, 0, 40, col, a)
        c.drawString(lab, -w / 2 + 96, 13, f, paint(TEXT, a))
        c.restore()

    def ov_code(self, c, t):
        a = self.code_in.p(t) * (1 - self.code_out.p(t))
        if a <= 0.01:
            return
        focus, fk = None, 0.0
        cur = None
        for cu, lines in self.focus:
            if cu.on(t):
                cur = (cu, lines)
        if cur:
            focus, fk = cur[1], cur[0].p(t)
        c.save()
        c.translate((1 - a) * -40, 0)
        CB.draw(c, self.code, self.code_t0 + self.chars(t) / self.cps, self.code_t0, self.cps, focus, fk, a)
        if self.focus[1][0].on(t) and t < self.focus[2][0].t0:        # MAX_STEPS glows on "hard limit"
            r = skia.Rect.MakeXYWH(self.code.gx, self.code.y + 0.22 * self.code.lh, self.code.cw * 9.6, self.code.lh * 0.9)
            M.circumscribe(c, r, clamp((t - self.focus[1][0].t0) / 0.9), 0xFFF2B34A, 5.0, 8.0)
        c.restore()
        self.code_extras(c, t, a)
        # caption + the four beats of the loop in code, lit with the highlighted lines
        cap = self.code_cap.p(t) * a
        if cap > 0:
            text(c, "Ask the model, run the tool it asks for, repeat, with a limit.", 110, 150 + 12 * self.code.lh + 130, 36, TEXT2, "Regular", a=cap)
        beats = [("ASK THE MODEL", "network", LAYER["core"], {6}), ("RUN THE TOOL", "settings", LAYER["tools"], {10}),
                 ("SAVE THE RESULT", "memory-stick", LAYER["knowledge"], {7, 11}), ("RETURN WHEN DONE", "circle-check", LAYER["core"], {9})]
        cur_lines = focus or set()
        for i, (lab, ic, col, ls) in enumerate(beats):
            on = bool(ls & cur_lines) and self.focus[3][0].on(t)
            yy = 245 + i * 130
            self.step_chip(c, 1560, yy, lab, ic, col, a * (1.0 if on else 0.35), 1.0 if on else 0.6)

    def code_extras(self, c, t, a):
        """A soft glow bar that slides to the focused line, a cursor at its end, and a small callout arrow that says what it does."""
        code = self.code
        idx = [i for i, (cu, _) in enumerate(self.focus) if cu.on(t)]
        if not idx:
            return
        i = idx[-1]
        cu = self.focus[i][0]
        lh = code.lh
        line_y = lambda ln: code.y + ln * lh - 0.30 * lh
        cur_ln, label_ln = min(self.focus[i][1]), self.callouts[i][1]
        prev_ln = min(self.focus[i - 1][1]) if i > 0 else cur_ln
        k = cu.p(t)
        y = line_y(prev_ln) + (line_y(cur_ln) - line_y(prev_ln)) * k
        r = code.rect()
        x0, w0 = r.left(), r.width()
        # the glow bar
        c.drawRect(skia.Rect.MakeXYWH(x0, y - lh * 0.55, w0, lh * 1.1), paint(LAYER["knowledge"], 0.22 * a * clamp(k * 2), blur=14))
        shader = skia.GradientShader.MakeLinear([(x0, 0), (x0 + w0, 0)], [rgb(LAYER["knowledge"], 0.30), rgb(LAYER["knowledge"], 0.0)])
        c.drawRect(skia.Rect.MakeXYWH(x0, y - lh * 0.5, w0, lh), skia.Paint(Shader=shader, AntiAlias=True, Alphaf=a))
        c.drawRect(skia.Rect.MakeXYWH(x0, y - lh * 0.5, 5, lh), paint(LAYER["knowledge"], a))
        # cursor at the end of the focused line (blinking)
        text_line = code.src.split("\n")[label_ln - 1]
        ex = code.gx + len(text_line) * code.cw
        ly = line_y(label_ln)
        if int(t * 2.5) % 2 == 0 and self.typed_time(max(tk["i"] + len(tk["text"]) for tk in code.tokens if tk["line"] == label_ln)) < t:
            c.drawRect(skia.Rect.MakeXYWH(ex + 6, ly - code.size * 0.55, 4, code.size * 1.05), paint(LAYER["knowledge"], a))
        # the callout: arrow from the label to the end of the line
        lab = self.callouts[i][0]
        ck = cu.p(t)
        fw = font(30).measureText(lab) + 44
        lx = max(r.right() + 36, ex + 150)
        slide = (1 - ck) * 40
        arrow_between(c, (lx - 6 + slide, ly), (ex + 26, ly), LAYER["knowledge"], clamp(ck * 1.3), a)
        pill(c, lx + slide, ly, lab, LAYER["knowledge"], a * clamp(ck * 1.5), 30, left=True)

    def ov_question(self, c, t):
        a = self.q_in.p(t) * (1 - self.q_out.p(t))
        if a <= 0.01:
            return
        k = self.q_in.p(t)
        c.save()
        c.translate(W / 2, 470); c.scale(0.9 + 0.1 * k, 0.9 + 0.1 * k)
        card(c, -640, -150, 1280, 300, a, LAYER["warn"], PANEL, 34, 4, glow=0.35, glow_color=LAYER["warn"])
        c.drawCircle(-540, 0, 56, paint(LAYER["warn"], 0.2 * a)); text(c, "?", -540, 36, 96, LAYER["warn"], "Bold", "center", a)
        rows = wrap("So an agent is just a smarter chatbot?", 76, 960, "Bold")
        for i, r in enumerate(rows):
            text(c, r, -440, -14 + i * 90 - (len(rows) - 1) * 40 + 20, 76, TEXT, "Bold", a=a)
        c.restore()
        stamp(c, "MYTH", W / 2 + 420, 650, self.myth.p(t) * a, LAYER["security"], 110, -8)

    def ov_answer(self, c, t, ):
        # equation (MODEL + TOOLS + LOOP + MEMORY), then the interview-answer card
        ea = (1 if self.eq_model.on(t) else 0) * (1 - self.eq_model_out.p(t))
        if ea > 0.01:
            parts = [(self.eq_model, "MODEL", "network", LAYER["core"]), (self.eq_tools, "+ TOOLS", "settings", LAYER["tools"]),
                     (self.eq_loop, "+ LOOP", "repeat", LAYER["obs"]), (self.eq_mem, "+ MEMORY", "memory-stick", LAYER["knowledge"])]
            xs = [300, 700, 1100, 1500]
            for (cu, lab, ic, col), x in zip(parts, xs):
                if cu.on(t):
                    self.step_chip(c, x + 60, 540, lab, ic, col, ea * clamp(cu.p(t) * 1.6), cu.p(t))
        self.answer_card(c, t, "ch1", self.ans1, self.ans1_out)
        self.answer_card(c, t, "ch2", self.ans2, self.ans2_out)

    def answer_card(self, c, t, key, cin, cout):
        a = cin.p(t) * (1 - cout.p(t))
        if a <= 0.01:
            return
        q, bullets = CARDS[key]
        k = cin.p(t)
        c.save(); c.translate(W / 2, H / 2 - 20); c.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k)
        card(c, -740, -300, 1480, 620, a, LAYER["core"], PANEL, 36, 3.5, glow=0.25, glow_color=LAYER["core"])
        pill(c, -470, -250, "INTERVIEW ANSWER", LAYER["core"], a, 30, icon_name="message-square")
        rows = wrap(q, 68, 1340, "Bold")
        for i, r in enumerate(rows):
            text(c, r, -680, -150 + 80 * i, 68, TEXT, "Bold", a=a)
        y = -150 + 80 * len(rows) + 30
        for i, b in enumerate(bullets):
            bk = clamp((t - cin.t0 - 0.25 - 0.35 * i) / 0.35)
            c.drawCircle(-660, y + 14 + i * 100 - 14, 11, paint(LAYER["tools"], a * bk))
            for j, r in enumerate(wrap(b, 48, 1250, "Regular")):
                text(c, r, -625, y + 28 + i * 100 + j * 56 - 14, 48, TEXT, "Regular", a=a * bk)
        c.restore()

    def ov_orbit(self, c, t):
        a = self.orbit_in.p(t) * (1 - self.orbit_out.p(t))
        if a <= 0.01:
            return
        c.drawRect(FULL, paint(BG, 0.97 * a))
        # a 2D stand-in for the Blender agent-loop orbit: five steps orbit a core in perspective
        cx, cy = W / 2, H / 2 + 20
        tt = t - self.orbit_in.t0
        labs = [("GOAL", "send", "core"), ("THINK", "network", "core"), ("PICK TOOL", "settings", "tools"), ("RUN", "play", "tools"), ("READ", "eye", "knowledge")]
        items = []
        for i, (lab, ic, lay) in enumerate(labs):
            ang = tt * 0.9 + 2 * math.pi * i / 5
            x, z = math.cos(ang), math.sin(ang)
            depth = 0.72 + 0.28 * (z + 1) / 2
            items.append((z, cx + 560 * x * depth, cy + 120 * z + 40 * z, depth, lab, ic, lay))
        ring = skia.Path(); ring.addOval(skia.Rect.MakeXYWH(cx - 560, cy - 70, 1120, 280))
        c.drawPath(ring, paint(LINE, a * 0.9, stroke=4, dash=(8, 12)))
        c.drawCircle(cx, cy + 60, 100, paint(LAYER["core"], 0.18 * a, blur=26))
        icon(c, "network", cx, cy + 60, 120, LAYER["core"], a, 2.6)
        for z, x, y, d, lab, ic, lay in sorted(items):
            self.step_chip(c, x, y, lab, ic, LAYER[lay], a * (0.45 + 0.55 * (z + 1) / 2), d)
        pill(c, W / 2, H - 60, "PREVIEW: 2D stand-in. The 3D orbit is rendered in G4.", LAYER["warn"], a * 0.9, 28)

    def ov_phrase(self, c, t):
        """'one door for every model call', each word on its spoken word."""
        a = 1 - self.kd_out.p(t)
        if a <= 0.01 or not self.kd[0].on(t):
            return
        words = ["one", "door", "for", "every", "model", "call"]
        f = font(88, "Bold")
        gap = 26
        total = sum(f.measureText(w) for w in words) + gap * (len(words) - 1)
        x = W / 2 - total / 2
        cols = [TEXT, LAYER["infra"], TEXT, TEXT, LAYER["core"], TEXT]
        c.drawRoundRect(skia.Rect.MakeXYWH(x - 50, 858, total + 100, 150), 36, 36, paint(BG, 0.78 * a * self.kd[0].p(t)))
        for (w, col, cu) in zip(words, cols, self.kd):
            if cu.on(t):
                self.kword(c, w, x, 950, 88, LAYER["infra"] if w == "door" else col, cu.p(t) * a)
            x += f.measureText(w) + gap

    def ov_ch2(self, c, t):
        self.ov_phrase(c, t)
        # the scorecard
        a = self.sc_in.p(t) * (1 - self.sc_out.p(t))
        if a > 0.01:
            c.drawRect(FULL, paint(BG, 0.98 * a))
            items = [("COST", "gauge", LAYER["warn"]), ("SPEED", "zap", LAYER["knowledge"]), ("PRIVACY", "lock", LAYER["security"]), ("CONTROL", "settings", LAYER["tools"])]
            for i, ((lab, ic, col), cu) in enumerate(zip(items, self.sc)):
                k = cu.p(t)
                x = 330 + i * 420
                c.save(); c.translate(x, 470); c.scale(0.8 + 0.2 * k, 0.8 + 0.2 * k)
                card(c, -190, -190, 380, 380, a * (0.35 + 0.65 * k), col if k > 0.01 else LINE, PANEL, 32, 4, glow=0.4 * k, glow_color=col)
                if lab == "COST":                                   # a dollar meter that ticks while the card is up
                    c.drawCircle(0, -60, 58, paint(col, 0.16 * a * k)); c.drawCircle(0, -60, 58, paint(col, a * (0.35 + 0.65 * k), stroke=5))
                    text(c, "$", 0, -36, 88, col, "Bold", "center", a * (0.35 + 0.65 * k))
                    amt = 0.01 * int(max(0.0, t - cu.t0) * 14) if cu.on(t) else 0.0
                    text(c, f"${amt:.2f}", 0, 150, 40, col, "SemiBold", "center", a * k, mono=True)
                else:
                    icon(c, ic, 0, -60, 110, col, a * (0.35 + 0.65 * k), 2.6)
                text(c, lab, 0, 90 if lab != "COST" else 78, 56, TEXT, "Bold", "center", a * (0.35 + 0.65 * k))
                c.restore()
            if self.sc_task.on(t):
                pill(c, W / 2, 800, "TEST ON YOUR OWN TASKS", LAYER["core"], a * self.sc_task.p(t), 44, icon_name="flask-conical")
            text(c, "HOSTED  vs  SELF-HOSTED", W / 2, 190, 46, TEXT2, "SemiBold", "center", a)
        # the front desk analogy
        a = self.desk.p(t) * (1 - self.desk_out.p(t))
        if a > 0.01:
            c.drawRect(FULL, paint(BG, 0.98 * a))
            k = self.desk.p(t)
            dx, dy = 760, 520
            card(c, dx - 190, dy - 110, 380, 220, a, LAYER["infra"], PANEL, 30, 4, glow=0.3 * k, glow_color=LAYER["infra"])
            icon(c, "router", dx, dy - 25, 90, LAYER["infra"], a, 2.6)
            text(c, "FRONT DESK", dx, dy + 66, 40, TEXT, "Bold", "center", a)
            pill(c, 250, dy, "YOUR APP", LAYER["core"], a * clamp(self.desk_app.p(t) * 1.5), 38, icon_name="laptop")
            arrow_between(c, (390, dy), (dx - 200, dy), LAYER["core"], self.desk_app.p(t), a)
            names = [("Model A", 300), ("Model B", 520), ("Model C", 740)]
            sw = self.desk_swap.p(t)
            for i, (nm, yy) in enumerate(names):
                y = 300 + i * 220
                col = LAYER["infra"]
                arrow_between(c, (dx + 200, dy + (i - 1) * 30), (1340, y), col, clamp(k * 1.5 - 0.3 * i) if i < 2 else clamp(sw * 1.4), a)
                lab = nm if not (i == 1 and sw > 0.5) else "Model D (new)"
                pill(c, 1560, y, lab, LAYER["tools"] if (i == 1 and sw > 0.5) else LAYER["infra"], a * clamp(k * 1.5 - 0.3 * i) if i < 2 else a * sw, 38, icon_name="cloud")
            text(c, "the app never changes", W / 2, 940, 40, TEXT2, "Regular", "center", a * sw)
            for j in range(6):                                           # requests flow from the app through the desk to the models
                u = (t * 0.45 + j / 6.0) % 1.0
                row = j % 3
                if u < 0.38:
                    px, py = 390 + (dx - 200 - 390) * (u / 0.38), dy
                else:
                    v = (u - 0.38) / 0.62
                    y1 = 300 + row * 220
                    px, py = dx + 200 + (1340 - dx - 200) * v, dy + (row - 1) * 30 + (y1 - dy - (row - 1) * 30) * v
                c.drawCircle(px, py, 9, paint(LAYER["core"], 0.25 * a, blur=5)); c.drawCircle(px, py, 5, paint(LAYER["core"], 0.9 * a))


def __getattr__(name):                                  # scenes.Full lives in scenes_full.py (it extends Preview)
    if name == "Full":
        import scenes_full
        return scenes_full.Full
    raise AttributeError(name)
