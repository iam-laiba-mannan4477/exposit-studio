# ai-agents-long: G1 independent review

Reviewer: independent (did not write the script). Date: 2026-12-16. Reviewed commit: **755453f** (an earlier
version of this file, for d184a1f, is replaced; line numbers below are the new ones).
Input: `review-input.json` (117 lines, 42 claims), `script.md`, `sources.md`, `code_blocks.md`.

## Verdict: FAIL (fixable)

Most of the technical content is sound and the code is correct. It fails mainly because the security claims cite
a superseded OWASP edition while `sources.md` says it is current. A few lines also say more than their sources,
or cite a source that does not cover them.

## What was checked

- `review_tools.coverage`: **PASS** (42 claim ids; no uncited factual line, unknown id, missing quote or URL, or
  claim backed only by tier 3-4 sources).
- `review_tools.verify_quotes` on `sources.md`: **58 found, 0 not found**.
- `verify_quotes` on the replacement quotes and new sources suggested below: **13 found, 0 not found**.
- The text around the quotes for c1-c39 on the live pages, against the lines that use each claim; the changes for
  c40-c42.
- OWASP's current edition, on genai.owasp.org and in its GitHub source.
- Code 1 and 2: compiled and run with stub objects (normal finish, step limit, four results). Code 3: parses as
  JSON. `code_blocks.md` is unchanged since d184a1f.

## Required fixes

1. **c17-c22 and c40 cite the 2025 OWASP list. It is not current.** The
   [2026 edition](https://genai.owasp.org/top-10-for-llm-applications-2026/) was released on 4 August 2026
   ([README](https://github.com/GenAI-Security-Project/GenAI-LLM-Top10/blob/main/2026/README.md)). Correct the
   header note in `sources.md` (and `make_sources.py`), change the on-screen card (line 65) to "OWASP Top 10 for
   LLM Applications 2026, LLM01:2026", and re-cite. Prompt injection is still number one, so line 65 itself
   stands. Excessive Agency moved from LLM06 to LLM03.

   | Claim | New page | Quote |
   |---|---|---|
   | c17 | [LLM03:2026](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | "Limit the permissions that LLM tools are granted to other systems to the minimum necessary" |
   | c18 | LLM03:2026 | "require a human to approve high-impact actions before they are taken" |
   | c19 | LLM03:2026 | "Implement authorization in logic rather than relying on an LLM to decide if an action is allowed or not" |
   | c20 | [LLM01:2026](https://genai.owasp.org/llm2026/llm012026-prompt-injection/) | "The model ingests content from an external source (a web page, a document, an email" |
   | c21 | LLM01:2026 | "no reliable prevention mechanism exists today" |
   | c22 | LLM01:2026 | "Pass external content through a structurally separate, provenance-labeled channel" and "Filter at every modality boundary" |
   | c40 | LLM03:2026 | "halt, rate-limit or escalate for human review" and "Log and monitor the activity of LLM tools and downstream systems" |

2. **Line 17** (c1). A smarter model does more than "talk better", and an agent need not change anything (it may
   only read). c1 supports neither half. Use: "Not quite. A smarter model gives better answers. An agent can also
   use tools, and act on what they return."
3. **Line 26.** "It can route easy questions to a cheap model" is marked opinion, but it is a product capability,
   and the c5 page describes no routing by difficulty. Use "Some can even send easy questions to a cheaper model"
   and cite [Microsoft's model router](https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router):
   "a fast model for a quick classification or edit, and a reasoning model for planning".
4. **Line 55** (c13). Neither c13 quote says the model keeps no memory between calls. Add
   [Claude docs](https://platform.claude.com/docs/en/build-with-claude/working-with-messages): "the Messages API is
   stateless, so you send the full conversation history with each request".
5. **Line 60** (c23). The logging cheat sheet does not define PII or say "don't keep what you don't need". Add an
   official source for the definition and for data minimisation (the NIST glossary did not load for me, so I have
   not verified a quote), or mark the sentences as advice.
6. **Lines 11 and 58.** "Memory is what it keeps between steps" is not covered by c14. c31 only says PostgreSQL is a
   database, not that session state belongs in one. Cite each, or mark it as design advice and drop the claim id.
7. **Line 114** cites c21 for "the other still holds for big refunds". c21 says prevention of injection is unknown,
   which does not support that. Cite c18 and c19.
8. **"Cap refunds" changes layer.** Line 69 puts it in the red guardrail layer; line 113 lights it as the green
   tool layer. Colour it the same in both places.

## For the owner to decide (wording set by the brief)

These lines are quoted word for word in `prompts/ai-agents-longform-youtube.md`, so they are not the writer's to
change without the owner's OK. I think each overstates.

- **A. Line 3:** "That's not an AI problem" sits uneasily with lines 64-66: prompt injection comes from how models
  work. Suggested: "That's not just an AI problem. That's an engineering problem."
- **B. Line 4:** "agents that don't do this" promises more than line 66 allows. Suggested: "Here's how companies
  build agents to stop this kind of damage."
- **C. Lines 110 and 112 (quiz):** "Which two layers stop it?" overstates. Labelling an email as data does not
  reliably stop injection: LLM01:2026 says such marking "reduces attack success in non-adaptive tests only". A
  refund under the limit also passes the cap and the approval step. Suggested: line 110 "... Which two layers
  protect you?"; line 112 "First, guardrails mark the email as untrusted. That helps, but it can fail."; line 114
  "So even a fooled agent can't send a big refund on its own."

## Recommended, not blocking

- Line 67: add that labelling helps but is not enough, so it is not heard as a complete defence.
- Line 96: "They drive your cost" fits pay-per-token APIs. Self-hosted cost is mostly GPU time. Use "much of your
  cost".
- Line 42: a model can invent links. "And attach the source link from your search, so people can check." Code 2
  already returns `source_url`.
- Line 8: "A plain chatbot can only talk." Many chatbots now use tools.
- c41: a stronger quote on the same page is "retries could cause the operation to be executed more than once".
- c42: the current quote mentions sandboxing only in passing. The same page has a direct one: "Allow agents to
  execute arbitrary code without sandboxing" (in its "Don't" list).
- Code 2: use `embedder.embed` so it does not look like the chat model from code 1 makes the embeddings.
- Code 3: add `"additionalProperties": false`, so unexpected fields are rejected.
- Chapter 6 could name memory poisoning (LLM01:2026), since this agent has long-term memory. OWASP also has a
  [Top 10 for Agentic Applications](https://genai.owasp.org/top-10-for-agentic-applications-2026/) that suits the
  sources card.

## Code blocks

All three are correct for invented APIs. Code 1 returns the reply when no tool is asked for, and hands over to a
human after 8 steps; new line 15 describes it correctly. Code 2 fetches 20 and keeps 4, which matches line 40 and
the caption. Code 3 is valid JSON; it has no maximum amount, which is consistent with line 53 (the limit lives in
code). Lengths: 12, 5 and 12 lines.

## Uncited, story and waived lines

- Story, opinion, transition and CTA marks are accepted except line 26 (fix 3).
- Lines 20 and 21 are plain definitions; accepted without a claim id.
- Waiver on line 49 (long sentence, brief asks for one sourced sentence on MCP): accepted.

## Not reviewed

The "interview answer" cards are named on 9 lines, but their text is not written anywhere. Send it for review
before G3.

## Rubric

| Area | Score | One fix |
|---|---|---|
| Hook | 4 | Owner points A and B. |
| Clarity | 5 | Show "plain chatbot" against "agent" on the morph. |
| Pacing | 4 | The production chapter is dense (lines 84-97); hold the diagram between new boxes. |
| Interrupts | 4 | Chapter 8 has no question card or myth stamp before line 99; add one near line 93. |
| Payoff | 4 | Make the quiz answer match what the layers really guarantee (owner point C). |
| CTA | 5 | None needed. |

quotes_checked: 58
quotes_not_found: 0
