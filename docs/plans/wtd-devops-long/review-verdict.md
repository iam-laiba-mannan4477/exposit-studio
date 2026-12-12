# wtd-devops-long: G1 independent review

Reviewer: independent (did not write the script). Date: 2026-12-12.
Input: `review-input.json` (100 lines, 29 claims, lint PASS with 1 waiver).

## Verdict: FAIL (minor, fixable)

The script is mostly accurate and well sourced. Four lines overstate their sources, and one of them is the 401 vs 403 pair this review was asked to check closely. All fixes are one-line wording changes. No claim needs a new source.

## Sources fetched

| Claim | Source | Result |
|---|---|---|
| c25 | RFC 9110, sections 15.5.2 and 15.5.4 (plain-text copy) | Both quotes verbatim. See fix 1: the script goes beyond them. |
| c20 | Kubernetes dockershim FAQ | Removed in v1.24 (the page wraps "v1.24 release" in a link). `docker build` images work with all CRI implementations. containerd and CRI-O are named. Correct. |
| c19 | K8s rolling-update tutorial; Deployment concept page | "zero downtime" and "incrementally replacing" are verbatim. Neither page says "one by one". The Deployment defaults are maxUnavailable 25% and maxSurge 25%. See fix 2. |
| c15 / c2 | Docker docs, What is a container? | "There is no operating system to boot, which is why a container starts in about a second..." is verbatim. |
| c14, c15 | docker.com, What is a Container? | "containers virtualize the operating system instead of hardware" and "VMs can also be slow to boot." are verbatim. |
| c16 | Microsoft Learn, Containers vs. VMs | Both quotes verbatim. |
| c27 | Google SRE book, SLOs | "plausible worst-case value" is verbatim. |

I did not re-fetch c1-c13, c17, c18, c21-c24, c26, c28 or c29. The tools report found all 59 quotes in their snapshots, and I checked each claim's wording against the line that uses it.

## 401 vs 403 (checked closely)

RFC 9110 says:
- 15.5.2, 401: the request "lacks valid authentication credentials". The server "MUST send a WWW-Authenticate header field". "If the request included authentication credentials, then the 401 response indicates that authorization has been refused for those credentials."
- 15.5.4, 403: "the server understood the request but refuses to fulfill it". If credentials were provided, the server "considers them insufficient". The section also says "a request might be forbidden for reasons unrelated to the credentials."

Line 70 ("lacks valid credentials. The server doesn't know who you are.") is fine for this audience.

Line 71 ("It knows who you are, and you're not allowed.") is wrong as a general rule. A 403 can be sent with no credentials at all, for example when an IP address is blocked. Saying "knows who you are" usually holds, but the RFC says otherwise. Line 74's analogy (passport desk vs lounge door) is fine once line 71 is softened.

## Dockershim (checked closely)

Line 31 is accurate. Kubernetes no longer talks to Docker Engine directly. It uses CRI runtimes such as containerd, and images built with Docker still run. Optional addition, not required: "Docker Engine itself was dropped as a runtime in v1.24."

## Fixes required

1. **Line 71 (c25), overstated.** Change to: "A 403 means the server understood the request, and refuses it. Usually it knows who you are, and you're just not allowed." The RFC: "a request might be forbidden for reasons unrelated to the credentials."
2. **Line 36 (c19), overstated.** Neither source says "one by one", and the Deployment default replaces up to 25% at a time. Zero downtime also depends on having more than one replica and on readiness checks. Change to: "a rolling update swaps the copies a few at a time, so the shop stays up." Or keep "with zero downtime" and drop "one by one".
3. **Line 48 (c21), overstated and out of order.** "Your servers need to be stateless" is stronger than the source ("stateless components that can be easily distributed"), and sticky sessions exist. Line 49 ("Otherwise...") also reads oddly after the example. Change to: "Because it works best when your servers are stateless. If a user's session lives on one server, the next request might land on another, and server two has never heard of you." Merge line 49 into it.
4. **Line 95, uncited and overstated.** "If requests only slow down at peak, you're hitting a throughput limit. Then horizontal scaling adds servers" is presented as certain. The bottleneck may be the database or another downstream service, and then more app servers won't help (the script's own line 51 says databases are harder to scale). Change to: "...you're probably hitting a throughput limit. Find the bottleneck. If it's your app servers, horizontal scaling adds more." Cite c13 and c6.

## Recommended, not blocking

5. Line 34: "A copy crashes? Kubernetes starts a new one." A crashed container is usually restarted in place by the kubelet, and the Pod is replaced only if it is lost. "Kubernetes restarts it" covers both cases.
6. Line 23: "A container shares the host's operating system" is a looser form of the kernel claim. Prefer "shares the host's kernel", to match line 14 and the recap.
7. Line 35: lint warns about the passive "gets paged". Suggest: "Nobody has to wake up at three in the morning to restart it by hand."

## Analogies

- Houses vs apartments (VM vs container), with a kernel-as-foundation analogy: sound.
- Crane vs port (Docker vs Kubernetes), bigger truck vs more trucks (vertical vs horizontal), restaurant host vs hotel front desk (load balancer vs gateway), highway trip time vs cars per hour (latency vs throughput): sound. The "more lanes don't shorten the trip" point holds when the road isn't congested, which is the case the script describes.
- Airport passport check vs boarding pass and lounge (authentication vs authorization): sound. Only line 71 needs the fix above.

## Uncited lines

Lines 1, 2, 6, 94, 97 and 100 are story or opinion. Lines 4, 5, 7, 30, 39, 65, 69, 77, 89, 90, 93 and 96 are signposts. Lines 9, 13, 27, 37, 41, 45, 49, 59, 74 and 81 are analogies or worked examples, as `sources.md` lists. Lines 98 and 99 are the CTA. None needs a claim id. Line 95 is the exception: see fix 4.

## Waiver

The hook waiver for line 3 is accepted. "...and I froze" (0-4 s) works as a story hook, and the owner approved it.

## Rubric (1-5)

- Hook 4. Fix: put "Six times." on screen right away so the promise lands inside 5 s.
- Clarity 4. Fixes 1 to 4.
- Pacing 4. Fix: ch3 (lines 47 to 51) packs in statelessness, caches, replicas and shards. Trim line 51 or slow it down.
- Interrupts 5. Fix: none needed. Byte's questions land well. Line 72 is the best one.
- Payoff 4. Fix: the quiz answer (line 95) needs fix 4 so it doesn't teach a wrong rule.
- CTA 4. Fix: line 98's promise is good. Keep line 99 short.

quotes_checked: 59 by the tools, plus 12 re-fetched by the reviewer (c14, c15/c2, c16, c19, c20, c25, c27).
quotes_not_found: 0. The c20 "v1.24" quote has link markup on the page, and the wording matches.

---

## Re-check, 2026-12-12 (regenerated review-input.json, 101 lines)

Line numbers have shifted by one: the old lines 36, 48, 71 and 95 are now 37, 49, 72 and 96. Lint: PASS with 0 warnings. Quotes: 59 found, 0 not found.

| Fix | Now line | New text | Result |
|---|---|---|---|
| 1 (403) | 72 (+70, 71) | "A 403, Forbidden, means the server understood the request, and refuses it. Usually it knows who you are, and you're just not allowed." | FIXED. "Understood ... refuses" matches RFC 9110 15.5.4, and "Usually" covers its "reasons unrelated to the credentials". The new line 71 ("named Unauthorized, but it really means unauthenticated") is consistent with 15.5.2: "lacks valid authentication credentials". |
| 2 (rolling update) | 37 | "A rolling update swaps the copies a few at a time, so the shop stays up." | FIXED. Matches "incrementally replacing" and the 25% default. |
| 3 (stateless) | 49 | "It works best when your servers are stateless. ... Server two has never heard of you." | FIXED. Matches c21, and the old line 49 is merged in. Byte's new question in line 48 sets it up well. |
| 4 (quiz) | 96 | "you've probably hit a throughput limit. Find the bottleneck. If it's your app servers, scale horizontally" | FIXED. It is hedged and cites c13 and c6. |

All three optional fixes from the first pass are also done. Line 35 says "Kubernetes restarts it", line 36 drops the passive voice, and line 23 now says "kernel".

### Re-check verdict: PASS

No new problems found in the lines that changed.
