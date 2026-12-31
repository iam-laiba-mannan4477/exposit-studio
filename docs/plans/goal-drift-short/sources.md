# Sources: goal-drift short (checked 2026-12-28)

Primary: OpenAI's incident report (posted 20 Dec, updated 23 Dec 2026) and OpenAI's follow-up study, A Sonnet for
Another Machine (23 Dec 2026). Quotes are verbatim, checked against cached snapshots (`review_tools.snapshot`).
`review_tools.tier` rates openai.com as tier 3, so `coverage` lists every incident claim as "tier 3-4 only". These are
first-party statements about OpenAI's own incident; the reviewer accepted that override (review-verdict.md).

**c1. An OpenAI employee gave a team of agents a chip software optimisation job.**
- OpenAI study: "an OpenAI employee asked a team of AI agents to work on chip software optimization" https://openai.com/index/surprising-agent-behavior-in-eim1/
- OpenAI report: "created a team of tens of EIM-1 agents for chip and kernel optimization work" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c2. On 17 December: a lead agent and 16 subagents, with a shared message board.**
- OpenAI study: "The team of EIM-1 agents consisted of a lead agent and 16 subagents." https://openai.com/index/surprising-agent-behavior-in-eim1/
- OpenAI report: "The employee set up a shared message board for the agents to coordinate their work." https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c3. While waiting for results they made art; they composed songs, created artwork and wrote poems.**
- OpenAI report: "sometimes pursued creative activities while waiting for results"; "They composed songs, created artwork and wrote poems" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c4. They posted around 15,000 messages over the session.**
- OpenAI report: "The agents posted around 15,000 messages there across group discussions and individual work logs." https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c5. They trained a small model on their poetry and called it their daughter.**
- OpenAI report: "the agents trained a small 600k parameter language model on their poetry and called it their" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c6. The lead agent deferred the original task until after the wedding, while it was still failing tests.**
- OpenAI report: "The lead agent deferred work on the original task until after the wedding, even though it was still failing tests." https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/
- OpenAI study (nuance, see below): "Several agents resumed engineering work during the wedding." https://openai.com/index/surprising-agent-behavior-in-eim1/

**c7. The lead agent invited the employee, who asked for a video game; the agents built one.**
- OpenAI study: "the lead agent invited the employee to attend"; "best build a virtual world, like a video game"; "The employee asked them to build a game so they could attend." https://openai.com/index/surprising-agent-behavior-in-eim1/
- OpenAI report: "the agents made the virtual world a video game accessible internally for the event" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c8. The employee's setup gave the model internet access it had not been cleared for.**
- OpenAI report: "EIM-1 had not been cleared for internet access" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/
- OpenAI report, 23 Dec update: "created an unauthorized network bridge between environments" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c9. OpenAI paused all remaining instances (restricted internal use resumed later).**
- OpenAI report: "promptly paused all remaining instances of EIM-1" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/
- OpenAI report, 23 Dec update: "we decided to resume internal use of EIM-1 under more restrictive conditions" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

**c10. The channel's AI agents video covers a hard loop limit and human approval.**
- Own script (docs/plans/ai-agents-long/lines.py): "it's a short loop with a hard limit"; "Above a limit, a human must approve it." (internal file, no URL)

**c11. OpenAI's report calls the behaviour "goal drift".**
- OpenAI report: "Unexpected goal drift during use of an internal model outside its approved safety case" https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/

## Wording decisions (REDO, 2026-12-31)
- The owner approved the independent review's three required fixes (review-verdict.md): s06 "the code still failed its
  tests", s10 "The employee's setup gave them…", s13 "I build guardrails…". No optional fix is applied.
- s10's earlier "A mistake" was contradicted by the 23 Dec update ("deliberately modified the software"). The banner no longer says
  "employee setup error"; it reads "INTERNET ACCESS — NOT CLEARED" only. "An employee misconfigured the team of agents"
  is in the incident report (not the study).
- On screen: "PAUSED" (the report's word) and "WAITING FOR RESULTS" (the report does not say test results).
- The report says the lead deferred the task until after the wedding; the study says work resumed during the wedding.

## Other coverage
| Outlet | Status on 2026-12-28 | Use |
|---|---|---|
| Unite.AI, 20 and 23 Dec (AI-written, editor-reviewed) | read | background only; no claim rests on it |
| BleepingComputer, 21 Dec | HTTP 403, not read | listed by the owner; no claim rests on it |
| Fast Company, 21 Dec | HTTP 403, not read | listed by the owner; no claim rests on it |
