# ai-agents-long: storyboard (G3, pending review)

16:9, 1920x1080, 30 fps. One template family for the whole video: **premium-technical** (dark). Why: it is the studio's own
dark system-design look, matches the Shorts, and its palette already holds all five layer colours. Contrast on the card
fill (#171720) measured: text #EDEDF2 15.3:1; blue #52A7F5 7.0:1; green #3DCB8C 8.6:1; red #F0575C 5.3:1; grey #A3A3B2 7.2:1;
amber #F2B34A 9.6:1; purple #7C6CF6 4.5:1 (the lowest; all at or above 4.5:1, computed from the WCAG formula). Node labels are 38 px in the world and never below 30 px on screen; code is 34 px mono.

**Layer colours (one meaning, everywhere: diagram, code highlights, cards):**
knowledge = blue, tools = green (refund cap and human approval are TOOLS, always), security = red, infra = grey,
observability = purple, the model/agent itself = white. Amber is used only for warnings and the "question" cards.

## The growing diagram: one fixed layout (`diagram.py`)

The finished system has fixed positions, so each chapter only reveals more of the same picture, the cold-open montage shows
the real finished diagram and the recap replays the same build. World 2400x1150; the whole system fits the screen at zoom 0.78.

| Chapter | Adds to the diagram | Layer |
|---|---|---|
| 1 | Model (first box), Tools, Memory | white, green, blue |
| 2 | Hosted models, Self-hosted (GPUs), Model gateway | grey |
| 3 | Help pages -> Vector database -> Model | blue |
| 4 | get_order_status, issue_refund, Refund cap + approval (green TOOLS layer) | green |
| 5 | Memory gets its stores (short-term, long-term, session state) | blue |
| 6 | Guardrails sits on the model -> tools line (replaces the straight arrow) | red |
| 7 | Evals in CI | purple |
| 8 | Users, API gateway + auth, Queue + workers, Postgres, Redis, Object storage, Observability | grey, purple |
| 10 | The same build replays in about 10 s; the quiz lights the red and green layers | all |

## Cue rules used everywhere
Each action lands (is half visible) 25 ms before its spoken word starts (window -0.10 .. +0.05 s). Word times are measured by
CTC forced alignment of the spoken text; on-screen words map to the spoken words (for example "GPUs" = "G P Use").
Cuts and card changes sit on sentence boundaries; camera moves are eased (`motion2.Camera`); a camera move at least every 20-30 s;
something meaningful moves every 2-4 s; no static frame longer than about 5 s. Music: a calm bed from the cached library, a sting
on every chapter card, ducked under the voice. SFX: Kenney CC0, at least 18 dB under the voice.

## Pattern interrupts (about every 60-90 s)
Cold-open chat, question card ch1 (65 s), 3D loop orbit (75 s), scorecard ch2 (100 s), front-desk card (117 s), question ch3 (~130 s),
open-book card, 3D fly-through (end of ch3), quiz-like question ch4, OWASP source card ch6, 3D layered stack ch8, the quiz ch10.

## Interview-answer cards (G3 feedback: 9 texts for the reviewer; each statement is in the script and its claims)
Format: a title that is the interview question, then 3 short bullets (one idea each, at most about 60 characters, so
each fits one line on the card at the card font size). Layer colour of the chapter on the bullet marker. The card
shows after the chapter's last spoken line (script lines 17, 28, 43, 53, 61, 71, 81, 96, 104) and leaves into the B-roll.
| Ch | Card title | Bullets | Claims |
|---|---|---|---|
| 1 | What is an AI agent? | A model that uses tools, in a loop. / Your code runs each tool and returns the result. / A hard step limit stops it. | c1, c2, c14 |
| 2 | Why put a gateway in front of the models? | One door for every model call. / It routes, falls back, limits traffic, tracks spend. / Swap models behind it; the app does not change. | c5 |
| 3 | How does an agent answer from your documents? | Split into chunks, turn each into an embedding. / Search a vector database for the closest chunks. / Rerank, put the best in the prompt, ask for a source link. | c6, c9-c12 |
| 4 | How do you let an agent act safely? | The model asks; your code checks and runs the tool. / Give each tool the least access it needs. / Keep the refund limit in code; a person approves big ones. | c14, c17, c18, c19 |
| 5 | What should an agent remember? | Short-term: the history in the context window. / Long-term: useful facts. Session state: a database. / Do not keep personal data you do not need; mask logs. | c13, c23 |
| 6 | How do you defend against prompt injection? | Assume the model can be fooled. / Emails, pages, tool results are data, not orders. / Limit the damage: allow-list, refund cap, sandbox, audit log. | c17, c20-c22, c40, c42 |
| 7 | How do you test an agent? | A golden set: real questions, expected outcomes. / Rules check facts; a model judges tone, so spot-check it. / Evals in CI before release; measure real traffic after. | c24-c27 |
| 8 | What does a production agent need? | Gateway and auth, containers that autoscale, a queue. / Databases, cache, a model gateway to hosted or GPU. / Traces, token counts, cost, p99 latency. | c4, c5, c28-c36, c39, c41 |
| 9 | How do you ship it safely? | Shadow mode, then a small canary, then everyone. / Feedback buttons and a human review queue. / Cost alerts, weekly evals. An agent is never done. | c37, c38 |
Changes from the first draft: shorter bullets (card 1, 2, 5, 8 were too long for one line); card 2 no longer cites c43
(not used by that line); card 4 cites c18 (refund cap); card 6 adds c20-c22 (the data-not-orders and injection lines);
card 8 adds c4, c5, c36. Long-term memory and session state (card 5) are spoken without a claim id; the reviewer
should confirm they need none.

## Scene-by-scene (every line of the script)
`L` = line id. Camera: Z = zoom, P = pan. Music: bed continues; STING = chapter sting; SFX in brackets.

### Cold open (30 s) - STEP 1 of the brief's montage
| L | Visual (cues on words) | Camera / music / SFX |
|---|---|---|
| cold_01 | Chat window already on screen at frame 1. Agent reply "Refund issued $89.00" lands on "refunds"; a second identical reply lands on "refunds" (2nd); DUPLICATE flag on "again" | slow push-in 4%; calm intro bed; [pop][pop][buzz] |
| cold_02 | A reply with an internal phone number lands on "shares"; digits blur and an INTERNAL NUMBER flag lands on "number" | [pop][buzz] |
| cold_03 | Chat dims on "not"; stamp ENGINEERING PROBLEM slams on "engineering" | [stamp] |
| cold_04 | Chat leaves; the finished diagram builds in 5 layers: blue+white on "Here's", green on "companies", grey on "build", red on "limit", purple on "damage"; edges draw on after their boxes | camera pulls from zoom 1.25 to 0.78; [enter][pop x5] |
| cold_05 | Every edge pulses in turn on "draw" (passing flash); slow drift | zoom 0.78 -> 0.80 |
| cold_06 | The montage collapses into one box on "first"; the Model box pulses on "agent"; chapter card 1 | camera pushes to zoom 1.35; STING [chime] |

### Chapter 1: What an agent really is (70 s)
| L | Visual | Camera / SFX |
|---|---|---|
| ch1_01 | Northwind Outfitters written on ("Northwind"); FICTIONAL STORE tag on "invented" | clean card |
| ch1_02 | Chatbot box lands on "chatbot"; speech icon on "talk"; arrow in draws on "ask"; arrow out on "answers" | |
| ch1_03 | Box morphs into a hexagon on "agent" (`motion2.morph`); MODEL chip on "model"; TOOLS chip on "tools"; the loop ring draws on "loop" | [flip] |
| ch1_04 | The shape becomes the first diagram box on "model"; box pulses on "brain" | [pop] |
| ch1_05 | Tools box + arrow on "Tools"; Memory box + arrow on "Memory" | camera pans to frame both |
| ch1_06 | Loop overlay on the dimmed diagram: ring on "loop", GOAL on "goal", THINK on "thinks", PICK A TOOL on "picks" | [highlight x3] |
| ch1_07 | RUN THE TOOL on "runs", READ THE RESULT on "reads", the repeat arrow on "again", STOP on "done"; a packet circulates | |
| ch1_08 | CODE 1 types in on "code" (52 chars/s, caret); line 5 on "short", lines 1 and 5 on "hard" with MAX_STEPS circled, line 5 on "confused" | [type] |
| ch1_09 | Focus follows the words: "Ask" line 6, "wants" line 8, "run" line 10, "save" lines 7 and 11, "If not" lines 8-9, "done" line 9; the four side chips light with them | [highlight x6] |
| ch1_10 | Question card on "smarter" | [pop] |
| ch1_11 | MYTH stamp on "Not"; equation MODEL / + TOOLS / + LOOP / + MEMORY on "model", "tools", "act", "return"; then the interview card | [stamp][pop x4][ding] |
| ch1_12 | B-roll: agent-loop orbit (2D stand-in in this preview; Blender shot at G4) | |

### Chapter 2: Choosing the brain (60 s)
| L | Visual | Camera / SFX |
|---|---|---|
| ch2_01 | Chapter card 2 (STING); Hosted models box on "hosted", arrow, API tag on "API" | camera pans right |
| ch2_02 | A packet carries the text out on "sends" and back on "runs"; caption PROVIDER RUNS THE MODEL | |
| ch2_03 | Self-hosted (GPUs) box on "open-weight"; OPEN-WEIGHT FILES chip on "files" | |
| ch2_04 | QUICK START (green) on "quick"; DATA LEAVES (amber) on "data" | |
| ch2_05 | DATA STAYS on "keeps"; YOU RUN THE SERVERS on "servers" | |
| ch2_06 | Scorecard: COST, SPEED, PRIVACY, CONTROL tiles on their words; TEST ON YOUR OWN TASKS on "tasks" | [flip x4] |
| ch2_07 | Model gateway box on "gateway"; direct arrows fade, arrows through the gateway draw; ONE DOOR tag on "door" | camera pulls back to 0.78 |
| ch2_08 | An easy-question packet goes to the cheaper model on "easy"; CHEAPER MODEL tag on "cheaper" | |
| ch2_09 | Hosted goes DOWN (red) on "down"; the packet falls back to self-hosted on "tries"; RATE LIMIT on "limits"; SPEND meter on "spend" | [buzz] |
| ch2_10 | Front-desk card on "front"; YOUR APP on "app"; a new model swaps in on "swap"; then the interview card | [pop][ding] |
| ch2_11 | "?" and the Help pages box (blue) land on "help"; the box is outside the brain | camera moves down-left |

### Chapter 3: Giving it knowledge: RAG (80 s) - G4
ch3_01 model box with help pages outside it (blue). ch3_02 question card. ch3_03 CONTEXT WINDOW box overflows with pages on "context window". ch3_04 label RAG on "RAG", blue band lights. ch3_05 open-book analogy card. ch3_06 a page splits into chunks on "chunks" (morph). ch3_07 each chunk becomes a row of numbers on "embedding". ch3_08 Vector database box; dots cluster on "similar". ch3_09 a question packet travels to the closest chunks on "closest" (top 4 light). ch3_10 cards reorder on "rerank". ch3_11 CODE 2 types in, lines focus: embed, search, sort, return. ch3_12 label PROMPT on "prompt". ch3_13 answer card with a source link on "source link". ch3_14 interview card, then a fly-through B-roll.

### Chapter 4: Giving it hands: tools (70 s) - G4
ch4_01-02 the green tools layer: get_order_status, issue_refund appear on their words. ch4_03 CODE 3 (the schema, 12 lines) with focus per field. ch4_04 an arrow from the model stops at YOUR CODE on "requests"; "runs it" passes through. ch4_05 checklist gate. ch4_06 MCP label on "MCP". ch4_07 a key with one door on "least". ch4_08 question card. ch4_09 approval queue, HUMAN IN THE LOOP; Refund cap + approval box lights (green). ch4_10 interview card. B-roll.

### Chapter 5: Memory and state (45 s) - G4
ch5_01 the history replays into the context window. ch5_02-04 SHORT-TERM, LONG-TERM, SESSION STATE labels. ch5_05 question card. ch5_06 PII label, a card number struck out. ch5_07 masked digits, interview card. ch5_08 a red flag rises.

### Chapter 6: Guardrails and security (70 s) - G4
ch6_01 email card. ch6_02 PROMPT INJECTION label. ch6_03 source card: OWASP Top 10 for LLM Applications 2026, LLM01:2026. ch6_04 the red layer draws around the model; Guardrails box inserted on the model-to-tools line. ch6_05 UNTRUSTED tags on email, page, tool result. ch6_06 filters in and out, redaction. ch6_07 allow-list and rate limit (red); the Refund cap lights on the green TOOLS layer. ch6_08 sandbox box, audit log lines. ch6_09 interview card. B-roll.

### Chapter 7: Testing: evals (60 s) - G4
ch7_01 Evals in CI box (purple). ch7_02-03 golden set table; two rows tick. ch7_04 rule graders. ch7_05-06 model-as-judge, scales tilt to the long answer. ch7_07 CI pipeline gate blocks a worse build. ch7_08 online metrics chart. ch7_09 analogy and interview cards. B-roll: the diagram pulls back.

### Chapter 8: Production infrastructure (90 s) - G4
ch8_01-05 a packet follows one request: Users -> API gateway + auth -> agent service (containers, copies multiply on "Kubernetes") -> queue + workers. ch8_06-07 model gateway splits to hosted / GPU servers (GPU rack); vector database. ch8_08 Postgres, Redis, Object storage. ch8_09 streaming text, timeout, retry, fallback. ch8_10 two requests, one refund (unique ID). ch8_11-13 the purple layer: traces, token counter, p99 bar. ch8_14 **Blender: the layered production stack** + interview card. B-roll.

### Chapter 9: Shipping and running it (45 s) - G4
ch9_01-03 shadow mode (mirrored arrow, answers to a log, tool calls stubbed). ch9_04 canary 1% / 10% / 100%, roll back. ch9_05 feedback buttons, review queue. ch9_06 alert bell, the golden set grows. ch9_07 interview card. **Blender: the finale diagram in 3D** as B-roll.

### Chapter 10: Recap and quiz (40 s) - G4
ch10_01-02 the diagram replays its build in about 10 s. ch10_03 quiz card. ch10_04 3-second timer ring. ch10_05 red layer lights; ch10_06 green TOOLS layer lights (refund cap, human approval); ch10_07 green pulses. ch10_08 fade.

### Outro (20 s) - G4
outro_01 comment prompt, end-screen safe. outro_02 the approved `end-yt.wav`, whole; on-screen lines on the measured words (0.04, 0.78, 2.49, 3.67, 4.89, 5.71 s after the file starts).

## Blender shots (max 5; commands for the owner, one at a time, in G4)
Builders in `exposit/render/blender3d.py`: 1. Agent-loop orbit (end of ch1; `path3d` or `network3d`, chosen when the shot is built). 2. Inference rack with GPUs (`cluster3d`). 3. Layered production stack (ch8, `layers3d`). 4. The full diagram in 3D (end of ch9, `network3d`). 5. Optional data-flow tunnel (`path3d`), only if time allows. Each is a command for the owner, one at a time, in tmux, at G4.
This preview uses a 2D stand-in for shot 1, labelled on screen.
