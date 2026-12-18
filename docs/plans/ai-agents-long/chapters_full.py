"""The script, line by line, as ops (see scenes_full.py). One function per chapter; each reads like the storyboard's "on screen" column.
Words are ON-SCREEN words of the line (timeline.Timeline.word resolves them to the measured spoken time)."""
import lines as LL
import scenes
from kit import *

TITLES = {cid: t for cid, t, *_ in LL.CHAPTERS}

# interview-answer cards 3-9 (storyboard.md; the reviewer checks them against the claims)
scenes.CARDS.update({
    "ch3": ("How does an agent answer from your documents?", ["Split into chunks, turn each into an embedding.", "Search a vector database for the closest chunks.", "Rerank, put the best in the prompt, ask for a source link."]),
    "ch4": ("How do you let an agent act safely?", ["The model asks; your code checks and runs the tool.", "Give each tool the least access it needs.", "Keep the refund limit in code; a person approves big ones."]),
    "ch5": ("What should an agent remember?", ["Short-term: the history in the context window.", "Long-term: useful facts. Session state: a database.", "Do not keep personal data you do not need; mask logs."]),
    "ch6": ("How do you defend against prompt injection?", ["Assume the model can be fooled.", "Emails, pages, tool results are data, not orders.", "Limit the damage: allow-list, refund cap, sandbox, audit log."]),
    "ch7": ("How do you test an agent?", ["A golden set: real questions, expected outcomes.", "Rules check facts; a model judges tone, so spot-check it.", "Evals in CI before release; measure real traffic after."]),
    "ch8": ("What does a production agent need?", ["Gateway and auth, containers that autoscale, a queue.", "Databases, cache, a model gateway to hosted or GPU.", "Traces, token counts, cost, p99 latency."]),
    "ch9": ("How do you ship it safely?", ["Shadow mode, then a small canary, then everyone.", "Feedback buttons and a human review queue.", "Cost alerts, weekly evals. An agent is never done."]),
})


def last_line(cid):
    return [u for u, c, *_ in __import__("timeline").all_lines() if c == cid][-1]


def start(f, n, cid, prev_cid_last):
    f.chap_last = last_line(cid)
    f.chapter(n, TITLES[cid], f"{cid}_01", prev_cid_last)


def ch3(f):
    start(f, 3, "ch3", "ch2_11")
    f.camera(("s", "ch3_01", 0.1), 1150, 640, 0.9)
    f.chip("TRAINING DATA", "agent", "ch3_01", "training", "core", "book-open", out=("e", "ch3_01"))
    f.chip("YOUR RETURN POLICY?", "docs", "ch3_01", "return", "warn", "info", out=("e", "ch3_01"), dy=-98)
    f.pulse("docs", "ch3_01", "policy")
    f.pages_out = f.until(("w", "ch3_04", "RAG"), "the ? over the help pages goes")
    f.q("So why not just give it all your documents?", "ch3_02", "why", ("s", "ch3_03", 0.1))
    f.board("window", "", [dict(label=f"page {i}", line="ch3_03", word=w) for i, w in
                           enumerate(["model", "only", "read", "so", "much", "once", "space", "context", "window"])],
            "ch3_03", "Because", ("e", "ch3_03", 0.2), cap=6)
    f.band("knowledge", ["mem", "vec", "docs"], "ch3_04", "RAG", ("e", "ch3_14"))
    f.chip("RAG", "vec", "ch3_04", "RAG", "knowledge", "search", out=("e", "ch3_04"), dy=-110)
    f.board("tiles", "ANALOGY", [dict(label="OPEN-BOOK EXAM", icon="book-open", layer="knowledge", line="ch3_05", word="open-book"),
                                 dict(label="LOOK UP THE PAGE", icon="search", layer="knowledge", line="ch3_05", word="look")],
            "ch3_05", "like", ("e", "ch3_05", 0.1))
    f.board("flow", "STEP 1: SPLIT INTO CHUNKS", [dict(label="DOCUMENT", icon="file-text", layer="knowledge", line="ch3_06", word="document"),
                                                  dict(label="CHUNKS", icon="layers", layer="knowledge", line="ch3_06", word="chunks", count=3, sub="small pieces")],
            "ch3_06", "First", ("e", "ch3_06", 0.1))
    f.board("flow", "STEP 2: TURN EACH CHUNK INTO NUMBERS", [dict(label="CHUNK", icon="file-text", layer="knowledge", line="ch3_07", word="chunk"),
                                                             dict(label="EMBEDDING", icon="list", layer="knowledge", line="ch3_07", word="embedding", sub="[0.21  -0.64  0.88 ...]", mono=True)],
            "ch3_07", "Then", ("e", "ch3_07", 0.1))
    f.camera(("w", "ch3_08", "vector"), 1100, 700, 0.95)
    f.node("vec", "ch3_08", "vector", edges=["docs>vec", "agent>vec"])
    f.dots("vec", "ch3_08", "Similar", dy=108, lit_line="ch3_09", lit_word="closest", out=("e", "ch3_14"))
    f.pulse("vec", "ch3_08", "database")
    f.pkt("agent", "vec", "ch3_09", "question", 1.0, LAYER["core"])
    f.pkt("vec", "agent", "ch3_09", "closest", 1.0, LAYER["knowledge"])
    f.board("reorder", "RERANK: BEST FIRST", [dict(label="Shipping times", sub="0.71", layer="knowledge", to=3),
                                              dict(label="Return policy", sub="0.69", layer="knowledge", to=0),
                                              dict(label="Gift cards", sub="0.64", layer="knowledge", to=2),
                                              dict(label="Refund steps", sub="0.62", layer="knowledge", to=1)],
            "ch3_10", "rerank", ("e", "ch3_10", 0.1), swap=f.c("rerank swap", "ch3_10", "best", 1, 0.8, e_io))
    f.code_block("code2", CODE2, "python", ("w", "ch3_11", "code"), ("e", "ch3_11", 0.1),
                 [("ch3_11", "embed", {2}, "embed the question"), ("ch3_11", "search", {3}, "search the store"),
                  ("ch3_11", "rerank", {4}, "rerank"), ("ch3_11", "four", {4}, "keep four")],
                 caption="Turn the question into numbers, find the closest chunks, keep the best four.", cps=90)
    f.camera(("w", "ch3_12", "Put"), 1000, 660, 0.95)
    f.chip("PROMPT", "agent", "ch3_12", "prompt", "knowledge", "file-text", out=("e", "ch3_12"))
    f.pkt("vec", "agent", "ch3_12", "chunks", 0.9, LAYER["knowledge"])
    f.board("answer", "", [dict(label="northwind.example/returns", icon="link", layer="knowledge", line="ch3_13", word="source")],
            "ch3_13", "ask", ("e", "ch3_13", 0.2), text="Returns are free within 30 days of delivery.", tag="THE AGENT'S ANSWER")
    f.ans("ch3", ("e", "ch3_13", 0.35), ("e", "ch3_14", -0.1))
    f.camera(("s", "ch3_14", 0.0), 1200, 560, 0.8)


def ch4(f):
    start(f, 4, "ch4", "ch3_14")
    f.camera(("s", "ch4_01", 0.1), 1000, 430, 1.0)
    f.pulse("tools", "ch4_01", "tool")
    f.node("orders", "ch4_02", "order", edges=["tools>orders"])
    f.node("refund", "ch4_02", "refund", edges=["tools>refund"])
    f.code_block("code3", CODE3, "json", ("s", "ch4_03", 0.0), ("e", "ch4_03", 0.1),
                 [("ch4_03", "schema", {2}, "the tool's name"), ("ch4_03", "form", {4}, "the form"),
                  ("ch4_03", "inputs", {7, 8}, "the inputs"), ("ch4_03", "types", {7, 8}, "string, number")],
                 caption="The form the model must fill in to ask for a refund.", cps=120, lead=0.7)
    f.board("flow", "THE MODEL ONLY ASKS", [dict(label="MODEL", icon="network", layer="core", line="ch4_04", word="model"),
                                            dict(label="YOUR CODE", icon="shield-check", layer="tools", line="ch4_04", word="requests", sub="checks, then runs"),
                                            dict(label="THE TOOL", icon="settings", layer="tools", line="ch4_04", word="runs")],
            "ch4_04", "key", ("e", "ch4_04", 0.1))
    f.board("list", "YOUR CODE CHECKS FIRST", [dict(label="Is the input valid?", icon="circle-check", layer="tools", line="ch4_05", word="valid"),
                                               dict(label="Is it the customer's own order?", icon="circle-check", layer="tools", line="ch4_05", word="own")],
            "ch4_05", "checks", ("e", "ch4_05", 0.1))
    f.chip("MCP: AN OPEN STANDARD", "tools", "ch4_06", "MCP", "tools", "plug", out=("e", "ch4_06"), dy=-98)
    f.board("tiles", "LEAST ACCESS", [dict(label="ONE TOOL", icon="settings", layer="tools", line="ch4_07", word="each"),
                                      dict(label="ONE KEY", icon="key", layer="tools", line="ch4_07", word="least"),
                                      dict(label="ONE DOOR", icon="lock", layer="tools", line="ch4_07", word="access")],
            "ch4_07", "Give", ("e", "ch4_07", 0.1))
    f.q("And what if the refund is huge?", "ch4_08", "huge", ("s", "ch4_09", 0.1))
    f.board("list", "APPROVAL QUEUE", [dict(label="Refund $18", sub="AUTO", icon="circle-check", layer="tools", line="ch4_09", word="person"),
                                       dict(label="Refund $950", sub="NEEDS A HUMAN", icon="users", layer="warn", line="ch4_09", word="decides")],
            "ch4_09", "Then", ("w", "ch4_09", "Above"), y0=430)
    f.node("capappr", "ch4_09", "limit", edges=["refund>cap"])
    f.camera(("w", "ch4_09", "limit"), 820, 420, 0.95)
    f.chip("HUMAN IN THE LOOP", "capappr", "ch4_09", "human", "tools", "users", out=("e", "ch4_10"), dy=-98, dx=130)
    f.chip("IN CODE, NOT IN THE PROMPT", "capappr", "ch4_10", "code", "warn", "code", out=("e", "ch4_10"), dy=100, dx=200)
    f.ans("ch4", ("e", "ch4_10", 0.1), ("s", "ch4_11", -0.6))
    f.camera(("s", "ch4_11", -0.2), 1200, 560, 0.8)


CODE2 = '''def retrieve(question):
    vector = model.embed(question)
    matches = store.search(vector, limit=20)
    best = reranker.sort(question, matches)[:4]
    return [(m.text, m.source_url) for m in best]'''

CODE3 = '''{
  "name": "issue_refund",
  "description": "Refund part or all of one order.",
  "parameters": {
    "type": "object",
    "properties": {
      "order_id": { "type": "string" },
      "amount":   { "type": "number", "minimum": 0.01 }
    },
    "required": ["order_id", "amount"]
  }
}'''

CHAPTERS = [ch3, ch4]


def missing():
    """Chapters of the script that have no scene function yet (full.py check stops while this is not empty)."""
    need = [cid for cid, *_ in LL.CHAPTERS if cid not in ("cold", "ch1", "ch2")]
    have = {fn.__name__ for fn in CHAPTERS}
    return [c for c in need if c not in have]


def build(f):
    for fn in CHAPTERS:
        fn(f)
