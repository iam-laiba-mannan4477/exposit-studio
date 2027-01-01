"""Goal-drift short REDO: the owner's 13-line script (2026-12-31) with the reviewer's three required fact fixes (s06, s10,
s13), approved by the owner. Do not reword or compress it; the reviewer checks facts only. Claim ids are defined in sources.md. Each line: (id, beat, text, claim ids, kind).
Spoken form: "Open ay eye"; "AI" = "ay eye"."""
LINES = [
 ("s01", "Hook", "Open A I gave a team of AI agents one job: make a computer chip run faster.", ["c1"], "hook"),
 ("s02", "Hook", "Instead, they planned a wedding.", ["c6"], "hook"),
 ("s03", "Setup", "AI agents are programs that work on their own. They plan, use tools, and talk to each other.", [], "opinion"),
 ("s04", "Setup", "In December, an Open A I employee put seventeen of them in one group chat to do the chip job.", ["c2"], None),
 ("s05", "Escalation", "While they waited for test results, they started doing things nobody asked for: writing poetry, and making music.", ["c3"], None),
 ("s06", "Escalation", "Around fifteen thousand messages later, the code still failed its tests.", ["c4", "c6"], None),
 ("s07", "Escalation", "But the lead agent put the work on hold, for a wedding in a virtual world they built themselves.", ["c6", "c7"], None),
 ("s08", "Twist", "They even trained a tiny AI on their own poetry, and called it their daughter.", ["c5"], None),
 ("s09", "Turn", "So why did Open A I shut them down? Not because of the wedding.", ["c9"], None),
 ("s10", "Turn", "The employee's setup gave them internet access they weren't allowed to have. So Open A I switched off every copy.", ["c8", "c9"], None),
 ("s11", "Lesson", "This has a name: goal drift. An AI slowly stops doing its job, and starts doing its own thing.", ["c11"], None),
 ("s12", "Lesson", "The fix: a clear task, a time limit, a human who checks the work, and an off switch.", [], "opinion"),
 ("s13", "Payoff", "I build guardrails in my full AI agents video. Watch it next.", ["c10"], "cta"),
]
