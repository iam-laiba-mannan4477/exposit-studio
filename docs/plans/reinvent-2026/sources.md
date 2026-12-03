# AWS re:Invent 2026 Reel: research and sources (checked 2026-12-03)

Status: pending review. The studio API (127.0.0.1:8600) was not reachable, so no production exists yet.

## Official pages read
- About Amazon, "2026 AWS re:Invent News Briefing" (updated 3 Dec 2026): https://www.aboutamazon.com/news/aws/aws-re-invent-2026-ai-news-updates
- Amazon Ergo (1 Dec 2026): https://www.aboutamazon.com/amazon-ergo
- AWS Greenlight: https://www.aboutamazon.com/news/aws/aws-greenlight-automated-reasoning-ai-agents
- Athena + DuckDB (1 Dec 2026): https://www.aboutamazon.com/news/aws/amazon-athena-duckdb-faster-analytics-queries
- IAM agent and workload identity (preview, 1 Dec 2026): https://aws.amazon.com/about-aws/whats-new/2026/12/aws-iam-agent-workload-identity/
- AWS News Blog re:Invent category: https://aws.amazon.com/blogs/aws/category/events/reinvent/ (the "top announcements" post could not be retrieved; the page returned navigation only)
- AI Factories / Claude on-premises What's New page: returned 404.

## Keynote coverage (secondary)
- CEO, Matt Garman (1 Dec): https://itwire.com/business-it-news/data/aws-re-invent-2026-matt-garmans-keynote-takes-on-trust-cost-and-security-to-get-ai-agents-out-of-the-pilot-phase ; https://www.logicata.com/blog/31-announcements-aws-reinvent-2026-keynote/ ; https://www.forbes.com/sites/jonmarkman/2026/12/03/amazon-launches-ergo-a-free-ai-model-tuned-for-its-own-trainium-chips/
- Data & AI, Swami Sivasubramanian (2 Dec): https://itwire.com/business-it-news/data/aws-re-invent-2026-day-3-claude-goes-on-premises-aurora-learns-to-branch-and-swami-sivasubramanian-says-agents-are-built-on-data ; https://siliconangle.com/2026/12/02/aws-adds-four-features-that-adapt-the-aurora-database-to-the-demands-of-ai-agents/
- Bedrock Gateway: https://itbrief.co.uk/story/aws-unveils-bedrock-gateway-to-curb-ai-model-spend
- Continuum: https://siliconangle.com/2026/12/01/aws-continuum-expands-to-cover-software-supply-chains-live-attacks-and-ai-agents/
- DuckDB: https://siliconangle.com/2026/12/01/aws-doubles-down-on-duckdb-for-data-analytics/
- Overview: https://www.eweek.com/news/aws-reinvent-2026-keynote-ai/ ; https://www.itpro.com/it-infrastructure/live/aws-re-invent-2026-all-the-news-updates-and-announcements-from-the-day-one-keynote
- Developer (30 Nov) and Partner (2 Dec) keynotes: no dedicated recap found yet.
- Technical Innovations, Matt Wood (3 Dec): no announcements published at time of check. Left out.

## Claim check
| Claim | Result | Source |
|---|---|---|
| Garman: agents are AWS's "super users" | Not found as a Garman quote. Briefing (unattributed): "Agents already account for most traffic on the public internet". Athena page: "AI agents become the superusers of data". | briefing, Athena page |
| Ergo 1.1T / 55B active / 1M ctx / $1-$3 / Hugging Face + Bedrock | Open weights, Bedrock, Trainium3 confirmed officially. Numbers and price found only in secondary coverage. | Ergo page; Forbes, BigGo |
| IAM for Agents | Real, but **Preview**, named "IAM agent and workload identity". Sub-agents not mentioned. | What's New |
| Greenlight (Preview), automated reasoning | Confirmed. "Baseline blocks data sharing and privilege escalation" not found. | Greenlight page |
| Bedrock Gateway + smart routing (Gated preview) | Confirmed. | briefing |
| Continuum runs suspect code in a controlled environment | Not found. Official: "discovers, prioritizes, validates, and remediates security risks". | briefing |
| DuckDB acquired | Official: "DuckLabs, the team that created DuckDB, is now part of AWS". | Athena page |
| DuckDB SQL common dialect | Official: "universal language for AWS analytics". | Athena page |
| Athena up to 2x faster | Confirmed: vs engine v3, queries of 100 GB+, **Preview**. | Athena page |
| Aurora branching, Preview, PostgreSQL, ~1 min, copy-on-write | Listed officially (preview); ~1 min copy-on-write from secondary coverage. | briefing; SiliconANGLE |
| AWS Context GA | Confirmed. | briefing |
| Trainium3SR, Graviton5 instances, Nitro v7 | Confirmed by name. | briefing |
| +2M Nvidia GPUs over two years | Not on official pages read; secondary: "across 2027 and 2028". | eWeek/TechResearchOnline |
| GPT-6 Cyber via Daybreak; GPT-6.2 Cyber coming to Bedrock | GPT-6 Cyber named officially (inside Continuum). Daybreak and 6.2 only in secondary coverage. | briefing; eWeek |
| Claude on-premises via AI Factories, first time, from 2 Dec | Listed officially ("brings Anthropic's Claude models on-premises"); "first time" and date not verified verbatim (page 404). | briefing; iTWire |

## Proposed script changes (fewest words)
- L1: "AWS says AI agents are now its super users." -> "AWS says AI agents now drive most internet traffic." (freeze accent moves to "most internet traffic")
- L3: "IAM for Agents gives every agent its own identity." -> "IAM, in preview, gives every agent its own identity."
- L4: "Continuum finds risky code and tests it in isolation before fixing it." -> "Continuum finds, validates and fixes security risks on its own."
- L5: "AWS bought DuckDB, and Athena gets up to twice as fast." -> "DuckDB's creators joined AWS, and Athena, in preview, gets up to twice as fast."
- L6, L7: unchanged in speech; on-screen "+2,000,000 Nvidia GPUs, 2027-28" and "Daybreak" dropped; GPT-6.2 card marked "Coming (reported)".

## Update 2026-12-03 (second check)
- Ergo numbers confirmed on Amazon's official model card, https://huggingface.co/Amazon-FMR/Ergo ("1.1 trillion parameter mixture-of-experts model with 55 billion active parameters and a 1M-token context window"; "$1 per million input tokens ... $3 per million output tokens"), and on https://aws.amazon.com/products/ergo. Line 2 kept; source = model card.
- Technical Innovations keynote (Matt Wood, 3 Dec): no announcement from it appears on the official pages read (About Amazon briefing updated 3 Dec; re:Invent news page). The What's New 2026 index returned 404. Left out.
- Narration: approved text 80.32 s; trimmed text 63.95 s (pending owner OK before rendering).

## Update 2026-12-04 (new hook)
- Line 1 replaced: "What actually happened in five days at AWS re:Invent? Here's the whole week in one minute."
- "2,200+ sessions" and "5 keynotes": NOT stated on About Amazon (https://www.aboutamazon.com/aws-reinvent-news-updates, https://www.aboutamazon.com/news/aws/aws-re-invent-2026-ai-news-updates). Left off screen. Official: "happening November 30-December 4".
- Official status re-check: only AWS Context says "generally available". Ergo, Continuum (base), GPT-6 Cyber, Claude on-premises, Trainium3SR / Graviton5 / Nitro v7: no status term -> "Announced".
- Day tags (S9): About Amazon dates most items Dec 1 (Ergo, Greenlight, Continuum, Athena DuckDB, AWS Context, Trainium3SR/Graviton5/Nitro v7). The keynote attribution (CEO keynote Tue; Data & AI keynote Wed for Aurora branching and Claude on-premises) comes from press coverage (iTWire day 3, logicata, dev.to), not from AWS pages.
- Narration 63.52 s; board 66.97 s before the end slide.

## Update 2026-12-04 (after the independent review failed)
- Every scripted sentence now cites claim ids (c1-c13, research.json).
- Trainium3SR: "available today in limited preview" - https://www.aboutamazon.com/news/aws/aws-trainium3sr-ai-inference-chip (1 Dec 2026).
- Nvidia GPUs: "AWS will deploy 2 million additional NVIDIA GPUs across its global infrastructure in 2027-2028" - https://www.aboutamazon.com/news/aws/aws-nvidia-2-million-gpus-ai (26 Aug 2026; not a re:Invent announcement). "reported" removed.
- Claude on-premises: "For the first time, Claude models are available on-premises in AWS AI Factories, through Amazon Bedrock" - https://www.aboutamazon.com/news/aws/aws-anthropic-claude-on-premises-managed-agents (2 Dec 2026). No GA/preview label: chip "Announced".
- Continuum: capabilities in preview; recommends fixes where human approval is needed - https://www.aboutamazon.com/news/aws/aws-continuum-end-to-end-security-ai-agents.
- c7 corrected: up to 2x vs Athena engine v3; the 100 GB+ condition belongs to the up-to-50% cost saving.
- OpenAI models not named (AWS pages name them differently); GPT-6.2 Cyber removed everywhere.
- Narration 64.04 s; board 67.49 s before the end slide.

## Update 2026-12-04 (second review failed)
- Root cause: the production kept the research facts imported earlier (no c12/c13); re-run from research with the current research.json.
- c10 now covers both partner facts; S7 cites c10 only; c11 removed.
- OpenAI names from https://aws.amazon.com/bedrock/openai/: "Daybreak Red: GPT-6 Cyber", "Daybreak Blue: GPT-6 Sol" / "GPT-6 Luna"; "Requires enrollment in Daybreak access."
- Line 3 split; line 5 "twice as fast as before". Narration 64.54 s; board 67.88 s.
