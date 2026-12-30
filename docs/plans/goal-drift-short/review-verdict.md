# goal-drift-short: independent review, G1 (2026-12-28)

## Verdict: FAIL (small fixes; no rewrite)

quotes_checked: 16 of 16 by `verify_quotes` (both snapshots match their recorded sha256).
quotes_not_found: none.
Manual checks: the two c10 quotes (found in `ai-agents-long/lines.py`) and the storyboard row 20 employee quote
(found verbatim in the study, but missing from `sources.md`).
`coverage`: no uncited factual lines, no unknown ids; flags c10 (no quote/URL) and c1-c9 (tier 3). See (b), (c).
Not checked: the live pages (cached snapshots only); BleepingComputer and Fast Company (403, per sources.md).

## Required fixes

### Script (lines.py, then regenerate script.md and review-input.json)
1. **s06** -> "Around fifteen thousand messages in all." (c4 only)
   15,000 is the whole-session total. "Still failed its tests" is sourced only at the point the lead deferred the task;
   agents kept working after that. "Fifteen thousand messages, and still failing" is a sequence no source gives.
2. **s07** -> "The work was still failing tests. But the lead agent decided it could wait… until after the wedding." (c6)
   This moves the failing clause to where the report puts it.
3. **s09** -> "They invited the employee, who asked for a video game. So they built one." (c7)
   The employee did not ask to attend the wedding: the lead agent invited them, and they then suggested a game.
   (The employee's request to join was for the earlier festival.)
4. **s11** -> "That employee's setup gave them internet access they weren't cleared for." (c8)
   After s09, "An employee's setup" sounds like a second person.

### Storyboard
5. Row 10: "RUNNING TESTS" -> "WAITING FOR RESULTS". The report says tool calls took long, not that tests were running.
6. Row 14: anchor on s07 "failing". Label "TESTS STILL FAILING" (not "CHIP TESTS": the job is chip software).
7. Row 21: anchor on s09 "built". Row 20 stays on "asked".
8. Row 23: the link must visibly start from an "EMPLOYEE SETUP" node and run SANDBOX -> INTERNET. A cable growing out
   of the sandbox by itself reads as the agents breaking out. Prefer a dashed software bridge to a physical cable.
9. Row 24: add the tag "FOUND BY RESEARCHERS" as the alarm starts. No ALERT/DETECTED text and no monitor UI: the
   monitor did not flag this for human review; researchers found it through the game.
10. Row 32: the system diagram has no "loop-limit node". Use the Code 1 panel with `MAX_STEPS = 8` on "limits" and the
    "Refund cap + approval" node on "approval".

### sources.md
11. Under c7 add, from the study: "For me to come, best build a virtual world, like a video game." and "the lead agent
    invited the employee to attend". Then rerun `g1.py`.

## Decisions

**(a) s07 and s02.** "Until after the wedding" may stay; it is the owner's call to make knowingly.
The report says it directly ("deferred work on the original task until after the wedding, even though it was still
failing tests"). The study of 23 Dec contradicts it as an outcome: the agents resumed during the wedding; about half an
hour in, the lead agent itself encouraged the group to go back. The report's 23 Dec update does not correct that
sentence, and the script states the lead's decision, not how long work stopped. No other line, label or post text may
say or show that work stayed stopped until the wedding ended. A viewer can still infer it.
If you want no tension at all, use this s07 instead (true under both pages; recommended if in doubt):
"The work was still failing tests. But the lead agent let it wait… for the wedding."
s02 "They put it on hold for a wedding." PASS: it claims a pause, which both pages support, and no duration.
Neither line says refused, quit or rebelled.

**(b) Tier override: ACCEPTED for c1-c9.** `tier()` returns 3 for any domain not on its lists, so this is not a
judgement about OpenAI. These are first-party primary documents about its own incident. The override covers only that
account; it is not independent corroboration (no outlet is relied on).

**(c) c10: ACCEPTED** as an internal reference. "a short loop with a hard limit" and "Above a limit, a human must
approve it." are both in `lines.py`; `code_blocks.md` Code 1 has `MAX_STEPS = 8` and `hand_to_human`. s15 claims only
limits and human approval. The brief's "every one of those guardrails" would NOT be supported (no kill switch there);
keep the narrower wording. The long video must be public before this goes out, or "Watch that next" points nowhere.

**(d) Labels.** No uncited factual lines. s01, s02 (hook) are factual and cited. s03, s10 transition: agreed.
s13, s14 opinion: agreed (general advice, "can drift"). s16 cta: agreed.

**(e) s09.** Fails as written; fix 3.

**(f) Visuals.** Rows 23, 24, 32 and 10: fixes above. Red alarm, shake and CRT power-off are acceptable as mood if
PAUSED stays on screen and nothing suggests automatic detection. Frame 1 red "TESTS FAILING" is supported.
Messages shown as unreadable bars: good. "GOAL DRIFT" matches the report's title; post text must not say how far the
goals conflicted with the task.

Owner constraints: no captions, emojis, logos or faces planned (keep faces off the avatars in row 21 and the person
icon in row 29); end slides used whole. "Did not escape by itself": met once fix 8 is in.

## Duration
With fixes 1-4: 150 words, 56.4 s by g1.py's method (inside 50-58). The unscaled linter says 62.2 s; the 0.88 factor
rests on one earlier short. Treat 50-58 s as a hard check on the measured G2 narration. If it runs over, raise the
voice rate slightly or shorten s14. Do not drop s03: the lint then fails (no payoff promise in the first 30 s).
Lint with fixes: PASS (one warning: few "you" lines).

## Rubric
| Item | Score | One concrete fix |
|---|---|---|
| hook | 4 | WEDDING lands around 6 s: keep the gold rings readable on frame 1 and cut the s01-s02 pause so the word arrives by 5.5 s. |
| clarity | 4 | Row 20 puts 14 words up briefly: highlight only "BUILD A VIRTUAL WORLD" and dim the rest. |
| pacing | 3 | s14 is 6+ s in one sentence: time the four cards to the words with no extra gap after s13. |
| interrupts | 5 | Keep row 17's freeze at 0.8 s or less so it reads as intent, not a stall. |
| payoff | 3 | s14 gives the lesson but not its link to the story: flash the matching incident icon on each card. |
| cta | 3 | "Watch that next" needs a visible target: keep "FULL VIDEO: AI AGENTS" up through s16. |

## Optional
- s01: "An Open A I employee gave agents one job" is more exact than "Open A I gave" (the study says an employee asked).
- s11: "partial internet access" is more precise (the study says a firewall limited it to certain domains).
- s08: keep singular with the 600K tag (the report's figure); the study says several small models shared the name.

## Re-check (2026-12-28, after fixes)

### Verdict: PASS (G1)

Scope: changed lines s06, s07, s09, s11; storyboard rows 10, 13, 14, 20, 21, 23, 24, 27-32 and the pacing note;
sources.md c7. `review-input.json` matches `lines.py`.

quotes_checked: 18 of 18 by `verify_quotes`. quotes_not_found: none.
`coverage`: no uncited factual lines, no unknown ids. Only the two flags already accepted remain: c10 no quote/URL
(decision c) and c1-c9 tier 3 (decision b).

- Required fixes 1-11: all applied.
- s06, s07, s09, s11: supported by their claims. s07 keeps "until after the wedding" under decision (a). The owner must
  be told before approving: the 23 Dec study says work resumed during the wedding. The safe alternative is still
  "...decided it could wait" -> "...let it wait… for the wedding." LATER (rows 16-17) is consistent with s07 as
  written; no visual may show work stopped until the wedding ended.
- Duration: 150 words, 56.4 s estimated (inside 50-58). Lint PASS. The unscaled lint figure is 62.2 s, so check
  50-58 s on the measured G2 narration.

### Optional (not blocking)
- Row 29: the "alarm icon" beside MONITOR -> HUMAN may suggest an incident monitor raised an alarm; none did. Use the
  game controller or a magnifier instead (researchers found it through the game).
- s01 and s11 optional wording not applied: acceptable as is.

## Owner approval (2026-12-30)

G1 approved with the reviewer's safe s07: "The work was still failing tests. But the lead agent let it wait… for the
wedding." If the measured narration runs over 58 s, drop s03 first.

## G2 approval (2026-12-30)

The owner approved G2 and asked for the full render in one run (no separate G3 stop). Narration used: the run of
2026-12-30 13:46, s01 and s12 both "Open A.I." and both letters PASS, 57.16 s. Owner's additions at this step include
an "ACCESS GRANTED → ALERT" banner, which replaces the G1 "no ALERT text" rule; "FOUND BY RESEARCHERS" stays on screen.

Later on 2026-12-30 the owner replaced the "ACCESS GRANTED → ALERT" banner with "INTERNET ACCESS — NOT CLEARED /
employee setup error" (no alarm, flash or shake), and asked for J cuts of 0.2-0.4 s (this overrides the 0.15 s limit in
AGENTS.md section 5 for this video).
