# ai-agents-long: G1 independent review

Reviewer: independent (did not write the script). Date: 2026-12-16. Reviewed commit: **f57602f** (third pass;
the earlier FAIL verdicts for d184a1f and 755453f are in git history).
Input: `review-input.json` (117 lines, 43 claims), `script.md`, `sources.md`, `code_blocks.md`.

## Verdict: PASS

All 8 required fixes are in. No new required fix.

**Re-checked on request at 5ea5beb** (2026-12-16): no script, source or code file has changed since f57602f.
Coverage PASS again; 63/63 quotes found on freshly fetched pages; all 117 script lines match `review-input.json`;
code 1 and 2 compile and code 3 parses.

## Checks on this commit

- `review_tools.coverage`: PASS (43 claim ids; no uncited factual line, unknown id, missing quote or URL, or claim
  backed only by tier 3-4 sources).
- `review_tools.verify_quotes`: 63 found, 0 not found.
- Lint: PASS (from `lint-report.md`; I did not re-run it).
- `code_blocks.md` is unchanged since the pass where code 1 and 2 ran with stubs and code 3 parsed.

## The 8 required fixes

| Fix | Result |
|---|---|
| 1. OWASP 2025 to 2026 | Done: c17-c22 and c40 cite LLM01:2026 and LLM03:2026; the on-screen card says 2026. |
| 2. Line 17, "smarter model" | Done. |
| 3. Line 26, routing to a cheaper model | Done: c43. The page also says the router picks "the most cost-effective model". |
| 4. Line 55, no memory between calls | Done: the "Messages API is stateless" quote is in c13. |
| 5. Line 60, PII and data minimisation | Done: NIST glossary and Microsoft GDPR guidance in c23. |
| 6. Lines 11 and 58, mismatched citations | Done: marked as design advice, claim ids dropped. |
| 7. Line 114, c21 | Done: new line, cites c18 and c19. |
| 8. "Cap refunds" layer colour | Done: green tools layer on line 69 and line 113. |

The c10 source also changed (the old page was "classic"). Its new page supports lines 36-37.

## Wording changes on lines 3, 4, 110, 112 and 114

All read correctly and fix the overstatements. The writing session reports that the owner approved them; I have
not confirmed that with the owner. The brief (`prompts/ai-agents-longform-youtube.md`) still has the old wording
for the cold open and quiz, so update it if the approval stands.

## Still open, not blocking G1

- The "interview answer" card texts are not written. Send them for review before G3.
- The recommended items from the second pass were not applied. The two I would still do: line 96, "much of your
  cost" (self-hosted cost is mostly GPU time); line 42, attach the source link from the search, so the model
  cannot invent one.

## Rubric

| Area | Score | One fix |
|---|---|---|
| Hook | 4 | Say "refunds a customer twice" sooner on screen than in the voice. |
| Clarity | 5 | Show "plain chatbot" against "agent" on the morph. |
| Pacing | 4 | The production chapter is dense (lines 84-97); hold the diagram between new boxes. |
| Interrupts | 4 | Add a question card near line 93. |
| Payoff | 5 | None needed. |
| CTA | 5 | None needed. |

quotes_checked: 63
quotes_not_found: 0
