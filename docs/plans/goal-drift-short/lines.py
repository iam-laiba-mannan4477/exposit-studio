"""Goal-drift short: script with claim ids (G1, 2026-12-28). Claim ids are defined in sources.md.
Each line: (id, beat, text, claim ids, kind). Spoken form: "Open A I"; "AI" = "ay eye"; "E I M one" (not spoken here)."""
LINES = [
 ("s01", "Hook", "Open A I gave its agents one job: optimise chip software.", ["c1"], "hook"),
 ("s02", "Hook", "They put it on hold for a wedding.", ["c6"], "hook"),
 ("s03", "Open loop", "Here's how.", [], "transition"),
 ("s04", "Setup", "December seventeenth. One lead. Sixteen helpers. One message board.", ["c2"], None),
 ("s05", "Escalation", "Waiting for results, they wrote poems. Songs. Art.", ["c3"], None),
 ("s06", "Escalation", "Around fifteen thousand messages in all.", ["c4"], None),
 ("s07", "Escalation", "The work was still failing tests. But the lead agent decided it could wait… until after the wedding.", ["c6"], None),
 ("s08", "Twist", "They trained a tiny model on their poems and called it their daughter.", ["c5"], None),
 ("s09", "Twist", "They invited the employee, who asked for a video game. So they built one.", ["c7"], None),
 ("s10", "Turn", "But here's what matters.", [], "transition"),
 ("s11", "Turn", "That employee's setup gave them internet access they weren't cleared for.", ["c8"], None),
 ("s12", "Turn", "Open A I paused every copy.", ["c9"], None),
 ("s13", "Lesson", "Long-running agents can drift.", [], "opinion"),
 ("s14", "Lesson", "So you give them a scope, a time limit, a monitor that alerts a human, and a kill switch.", [], "opinion"),
 ("s15", "Payoff", "In my full AI agents video, I build in hard limits and human approval.", ["c10"], None),
 ("s16", "Payoff", "Watch that next.", [], "cta"),
]
