# ai-agents-long: G1 independent review

Reviewer: independent (did not write the script). Date: 2026-12-16. Reviewed commit: d184a1f.
Input: `review-input.json` (116 lines, 39 claims), `script.md`, `sources.md`, `code_blocks.md`.

## Verdict: FAIL (fixable)

The structure and most of the technical content are sound, and the code is correct. It fails for two reasons:
the security claims cite a superseded OWASP edition while `sources.md` says it is current, and several lines
say more than their sources, or cite a source that does not cover them.

## What was checked

- All 54 quotes against a fresh fetch of their 38 URLs: **54 found, 0 not found**. (The c1 Microsoft quote differs
  only by a space my text extraction put before a comma.)
- The text around each quote, against the lines that use the claim.
- OWASP's current edition, on genai.owasp.org and in its GitHub source.
- Code 1 and 2: compiled and run with stub objects (normal finish, step limit, four results). Code 3: parses as JSON.
- `script.md` against `review-input.json`: all 116 lines match.

## Required fixes

### Sources

1. **c17-c22 cite the 2025 OWASP list. It is not current.** The
   [2026 edition](https://genai.owasp.org/top-10-for-llm-applications-2026/) was released on 4 August 2026
   ([README](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/README.md)). Correct the
   header note in `sources.md`, change the on-screen card (line 64) to "OWASP Top 10 for LLM Applications 2026,
   LLM01:2026", and re-cite. Prompt injection is still number one, so line 64 itself stands. Excessive Agency
   moved from LLM06 to LLM03.

   | Claim | New page | Quote (verbatim, checked today) |
   |---|---|---|
   | c17 | [LLM03:2026](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | "Limit the permissions that LLM tools are granted to other systems to the minimum necessary" |
   | c18 | LLM03:2026 | "require a human to approve high-impact actions before they are taken" |
   | c19 | LLM03:2026 | "Implement authorization in logic rather than relying on an LLM to decide if an action is allowed or not" |
   | c20 | [LLM01:2026](https://genai.owasp.org/llm2026/llm012026-prompt-injection/) | "The model ingests content from an external source (a web page, a document, an email" |
   | c21 | LLM01:2026 | "no reliable prevention mechanism exists today" |
   | c22 | LLM01:2026 | "Pass external content through a structurally separate, provenance-labeled channel" and "Filter at every modality boundary" |

   Line 68 ("Limit how fast it can act") can now cite LLM03:2026, item 9 "Rate limiting". The current c17 and c18
   quotes do not cover it.

### Overstated or misleading lines

2. **Line 3.** "That's not an AI problem" conflicts with lines 63-65: prompt injection comes from how models work.
   Use: "That's not just an AI problem. That's an engineering problem."
3. **Line 4.** "agents that don't do this" promises what line 65 says nobody can. Use: "Here's how companies build
   agents to stop this kind of damage."
4. **Line 16** (c1). A smarter model does more than "talk better", and an agent need not change anything (it may
   only read). c1 supports neither half. Use: "Not quite. A smarter model gives better answers. An agent can also
   use tools, and act on what they return."
5. **Lines 109-113, the quiz.** "Which two layers stop it?" overstates. Labelling an email as data does not stop
   injection: LLM01:2026 says such marking "reduces attack success in non-adaptive tests only". A refund under the
   limit also passes the cap and the approval step. Also, line 68 puts "Cap refunds" in the red guardrail layer,
   while line 112 puts it in the green tool layer. Use:
   - 109: "... Which two layers protect you?"
   - 111: "First, guardrails mark the email as untrusted. That helps, but it can fail."
   - 113: "So even a fooled agent can't send a big refund on its own." (cite c18, c19; c21 does not support the
     current wording)
   - Move "Cap refunds" to the tool layer in line 68's visuals, or colour the cap the same in both places.
6. **Line 25.** "It can route easy questions to a cheap model" is marked opinion, but it is a product capability,
   and the c5 page describes no routing by difficulty. Use "Some can even send easy questions to a cheaper model"
   and cite [Microsoft's model router](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router)
   ("a fast model for a quick classification or edit, and a reasoning model for planning").

### Missing or mismatched citations

7. **Line 93** is factual, not opinion. Cite [Microsoft's Retry pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry):
   "retries could cause the operation to be executed more than once".
8. **Line 54** (c13). Neither c13 quote says the model keeps no memory between calls. Add
   [Claude docs](https://platform.claude.com/docs/en/build-with-claude/working-with-messages): "the Messages API is
   stateless, so you send the full conversation history with each request".
9. **Line 59** (c23). The logging cheat sheet does not define PII or say "don't keep what you don't need". Add an
   official source for the definition and for data minimisation (the NIST glossary did not load for me, so I have
   not verified a quote), or mark the sentences as advice.
10. **Lines 11, 57, 69.** Line 11's "Memory is what it keeps between steps" is not covered by c14. c31 only says
    PostgreSQL is a database, not that session state belongs in one (line 57). Line 69 (sandbox, logging) is marked
    opinion but is security guidance. Cite each, or mark it as design advice and drop the mismatched claim id.
    For the logging half, LLM03:2026 has "Log and monitor the activity of LLM tools and downstream systems".

## Recommended, not blocking

11. Line 66: add that labelling helps but is not enough, so it is not heard as a complete defence.
12. Line 95: "They drive your cost" fits pay-per-token APIs. Self-hosted cost is mostly GPU time (line 88). Use
    "much of your cost".
13. Line 41: a model can invent links. "And attach the source link from your search, so people can check." Code 2
    already returns `source_url`.
14. Line 8: "A plain chatbot can only talk." Many chatbots now use tools.
15. Code 2: use `embedder.embed` so it does not look like the chat model from code 1 makes the embeddings.
16. Code 3: add `"additionalProperties": false`, so unexpected fields are rejected.
17. Chapter 6 could name memory poisoning (LLM01:2026, item 9), since this agent has long-term memory. OWASP also
    has a [Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) that
    suits the on-screen sources card.

## Code blocks

All three are correct for invented APIs. Code 1 returns the reply when no tool is asked for, and hands over to a
human after 8 steps. Code 2 fetches 20 and keeps 4, which matches line 39 and the caption. Code 3 is valid JSON;
it has no maximum amount, which is consistent with line 52 (the limit lives in code). Lengths: 12, 5 and 12 lines.

## Uncited, story and waived lines

- Story, opinion, transition and CTA marks are accepted except lines 25, 69 and 93 (fixes 6, 10, 7).
- Lines 19 and 20 are plain definitions; accepted without a claim id.
- Waiver on line 48 (long sentence, brief asks for one sourced sentence on MCP): accepted.

## Not reviewed

The "interview answer" cards are named on 9 lines, but their text is not written anywhere. Send it for review
before G3.

## Rubric

| Area | Score | One fix |
|---|---|---|
| Hook | 4 | Soften lines 3-4 (fixes 2, 3). |
| Clarity | 5 | Show "plain chatbot" against "agent" on the morph. |
| Pacing | 4 | Production chapter is dense (lines 83-96); hold the diagram between new boxes. |
| Interrupts | 4 | Chapter 8 has no question card or myth stamp before line 98; add one near line 92. |
| Payoff | 4 | Make the quiz answer match what the layers really guarantee (fix 5). |
| CTA | 5 | None needed. |

quotes_checked: 54
quotes_not_found: 0
