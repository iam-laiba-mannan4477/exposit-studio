# How companies build AI agents: sources

Checked 2026-12-16 against the pages below (snapshots cached by `review_tools.snapshot`). Quotes are verbatim.
OWASP: the Top 10 for LLM Applications 2026 edition (released 4 August 2026). LLM01:2026 Prompt Injection,
LLM03:2026 Excessive Agency. MCP: the latest specification revision on this date is 2026-07-28.
Microsoft pages that moved are cited at their current addresses; the '(classic)' embeddings page is replaced.
NIST is cited only for the definition of PII; no risk-management framework is mentioned.

**c1. An agent uses a model and tools, in a loop, acting on the results.**
- Microsoft Agent Framework: "Individual agents that use LLMs to process inputs, call tools and MCP servers, and generate responses" https://learn.microsoft.com/en-us/agent-framework/overview/
- Anthropic engineering: "They are typically just LLMs using tools based on environmental feedback in a loop" https://www.anthropic.com/research/building-effective-agents

**c2. The loop needs a limit.**
- Microsoft Architecture Center: "To guard against infinite tool-call loops, set iteration limits" https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns

**c3. Self-hosting keeps data in your own environment, unlike a hosted API.**
- Microsoft AKS: "ensures data stays within your organization's controlled environment, providing a secure, compliant alternative to cloud-hosted LLM APIs" https://learn.microsoft.com/en-us/azure/aks/ai-toolchain-operator

**c4. Self-hosting means running inference servers yourself, on GPUs.**
- vLLM project: "a fast and easy-to-use library for LLM inference and serving" https://github.com/vllm-project/vllm
- Microsoft AKS: "automatically provisions right-sized GPU nodes and sets up the associated inference server" https://learn.microsoft.com/en-us/azure/aks/concepts-ai-ml-language-models

**c5. A model gateway gives one endpoint, balances load, stops calling unhealthy backends, limits and tracks tokens.**
- Microsoft API Management: "It exposes multiple backends through a single OpenAI-compatible endpoint" https://learn.microsoft.com/en-us/azure/api-management/genai-gateway-capabilities
- Microsoft API Management: "stop forwarding requests to AI service backends if they're not responsive" https://learn.microsoft.com/en-us/azure/api-management/genai-gateway-capabilities
- Microsoft API Management: "Track token metrics per consumer" https://learn.microsoft.com/en-us/azure/api-management/genai-gateway-capabilities

**c6. RAG grounds a model's answers in your own content.**
- Microsoft Azure AI Search: "a pattern that extends LLM capabilities by grounding responses in your proprietary content" https://learn.microsoft.com/en-us/azure/search/retrieval-augmented-generation-overview

**c7. A model's built-in knowledge does not update by itself.**
- Lewis et al., RAG paper: "updating their world knowledge remain open research problems" https://arxiv.org/abs/2005.11401

**c8. A model accepts a limited amount of input.**
- Microsoft Azure AI Search: "LLMs accept limited token inputs" https://learn.microsoft.com/en-us/azure/search/retrieval-augmented-generation-overview

**c9. Large documents are split into chunks.**
- Microsoft Azure AI Search: "use chunking to subdivide large documents so that portions can be matched on independently" https://learn.microsoft.com/en-us/azure/search/retrieval-augmented-generation-overview

**c10. Embeddings are vectors; similar texts get vectors that are close together.**
- Microsoft Foundry: "Similar text produces vectors that are close together" https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/embeddings

**c11. Vector search returns the content whose vectors are most similar to the query's.**
- Microsoft Azure AI Search: "matching is based on vectors that are most similar to the query vector" https://learn.microsoft.com/en-us/azure/search/vector-search-overview

**c12. Reranking is a second pass that improves the order of results.**
- Microsoft Azure AI Search: "rerank search results" https://learn.microsoft.com/en-us/azure/search/semantic-search-overview
- Sentence Transformers docs: "can substantially improve the final results for the user" https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html

**c13. The context window is all the text the model can use for one response; the API keeps no history, so it is sent each time.**
- Claude docs: "refers to all the text a language model can reference when generating a response" https://platform.claude.com/docs/en/build-with-claude/context-windows
- Claude docs: "the Messages API is stateless, so you send the full conversation history with each request" https://platform.claude.com/docs/en/build-with-claude/working-with-messages
- Microsoft Azure AI Search: "LLMs accept limited token inputs" https://learn.microsoft.com/en-us/azure/search/retrieval-augmented-generation-overview

**c14. With tool calling the model returns a structured request; the application runs it.**
- Microsoft Foundry: "it responds with a JSON object that includes the arguments for the function" https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/function-calling
- Claude docs: "It then returns a structured call that your application runs" https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview

**c15. Tool requests must be validated.**
- Microsoft Foundry: "Always verify the function calls generated by the model" https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/function-calling

**c16. MCP is an open standard for connecting AI applications to external systems.**
- MCP repository: "This repo contains the: MCP specification" https://github.com/modelcontextprotocol/modelcontextprotocol
- MCP documentation: "an open-source standard for connecting AI applications to external systems" https://modelcontextprotocol.io/docs/2026-07-28/getting-started/intro

**c17. Give tools the fewest permissions needed.**
- OWASP LLM03:2026 Excessive Agency: "Limit the permissions that LLM tools are granted to other systems to the minimum necessary" https://genai.owasp.org/llm2026/llm032026-excessive-agency/

**c18. A human approves high-impact actions.**
- OWASP LLM03:2026 Excessive Agency: "require a human to approve high-impact actions before they are taken" https://genai.owasp.org/llm2026/llm032026-excessive-agency/

**c19. Authorization is enforced in logic, not by the model.**
- OWASP LLM03:2026 Excessive Agency: "Implement authorization in logic rather than relying on an LLM to decide if an action is allowed or not" https://genai.owasp.org/llm2026/llm032026-excessive-agency/

**c20. Prompt injection, including indirect injection through external content, is LLM01:2026.**
- OWASP LLM01:2026 Prompt Injection: "The model ingests content from an external source (a web page, a document, an email" https://genai.owasp.org/llm2026/llm012026-prompt-injection/
- OWASP Top 10 for LLM Applications 2026: "LLM01:2026 Prompt Injection" https://genai.owasp.org/top-10-for-llm-applications-2026/

**c21. No reliable prevention of prompt injection is known.**
- OWASP LLM01:2026 Prompt Injection: "no reliable prevention mechanism exists today" https://genai.owasp.org/llm2026/llm012026-prompt-injection/

**c22. Label external content and filter it; labelling alone can be beaten.**
- OWASP LLM01:2026 Prompt Injection: "Pass external content through a structurally separate, provenance-labeled channel" https://genai.owasp.org/llm2026/llm012026-prompt-injection/
- OWASP LLM01:2026 Prompt Injection: "Filter at every modality boundary" https://genai.owasp.org/llm2026/llm012026-prompt-injection/
- OWASP LLM01:2026 Prompt Injection: "This reduces attack success in non-adaptive tests only" https://genai.owasp.org/llm2026/llm012026-prompt-injection/

**c23. PII is information that can identify a person; collect only what you need and keep it out of logs.**
- NIST glossary: "Information that can be used to distinguish or trace an individual's identity, either alone or when combined with other information" https://csrc.nist.gov/glossary/term/PII
- Microsoft GDPR guidance: "Minimize the collection and storage of personal data to only what's adequate and relevant for the intended purpose" https://learn.microsoft.com/en-us/compliance/regulatory/gdpr
- OWASP Logging Cheat Sheet: "should usually not be recorded directly in the logs" https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html

**c24. A golden dataset is trusted input-output pairs used for testing.**
- Microsoft Well-Architected: "golden dataset consists of trusted input-output pairs, typically created or validated by humans" https://learn.microsoft.com/en-us/azure/well-architected/ai/test

**c25. Rule-based and model-as-judge evaluators exist; judges have biases.**
- Microsoft Foundry observability: "AI-assisted evaluators use a judge model to score responses" https://learn.microsoft.com/en-us/azure/foundry/concepts/observability
- Zheng et al., LLM-as-a-Judge: "including position, verbosity, and self-enhancement biases" https://arxiv.org/abs/2306.05685

**c26. Evals run as quality gates in CI/CD to stop regressions.**
- Microsoft Foundry observability: "integrate automated quality gates into CI/CD pipelines" https://learn.microsoft.com/en-us/azure/foundry/concepts/observability
- Microsoft Well-Architected: "prevents quality regressions" https://learn.microsoft.com/en-us/azure/well-architected/ai/test

**c27. Production monitoring continues after release.**
- Microsoft Foundry observability: "Production monitoring ensures your deployed AI applications maintain quality and performance in real-world conditions" https://learn.microsoft.com/en-us/azure/foundry/concepts/observability

**c28. Kubernetes can add copies when load rises.**
- Kubernetes docs: "Horizontal scaling means that the response to increased load is to deploy more Pods" https://kubernetes.io/docs/concepts/workloads/autoscaling/horizontal-pod-autoscale/

**c29. A queue lets workers handle tasks asynchronously.**
- Microsoft Competing Consumers: "pass requests through a messaging system to a consumer service that handles them asynchronously" https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers

**c30. A cache speeds up repeated access; Redis is an in-memory data store.**
- Microsoft Cache-Aside: "Applications use a cache to improve performance for repeated access to information in a data store" https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside
- Redis docs: "in-memory data structure store" https://redis.io/docs/latest/develop/get-started/

**c31. PostgreSQL is an open-source relational database.**
- PostgreSQL: "a powerful, open source object-relational database system" https://www.postgresql.org/about/

**c32. Object storage holds large amounts of unstructured data.**
- Microsoft Blob Storage: "optimized for storing massive amounts of unstructured data" https://learn.microsoft.com/en-us/azure/storage/blobs/storage-blobs-overview

**c33. Traces show what happens to one request, step by step.**
- OpenTelemetry docs: "Traces give us the big picture of what happens when a request is made to an application" https://opentelemetry.io/docs/concepts/signals/traces/
- Microsoft Foundry observability: "You can trace, evaluate" https://learn.microsoft.com/en-us/azure/foundry/concepts/observability

**c34. p99 latency is the value 99% of requests come in under.**
- Google SRE book: "a high-order percentile, such as the 99th or 99.9th, shows you a plausible worst-case value" https://sre.google/sre-book/service-level-objectives/

**c35. Retry transient faults after a delay.**
- Microsoft Retry pattern: "repeated after a suitable delay it's likely to be successful" https://learn.microsoft.com/en-us/azure/architecture/patterns/retry

**c36. A server can stream output to the front end as it happens.**
- MDN, Using server-sent events: "a bit of code on the server to stream events to the front-end" https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events

**c37. Shadow testing sends a copy of live requests to a new version without affecting users.**
- AWS SageMaker shadow tests: "routes a copy of the inference requests to it in real time" https://docs.aws.amazon.com/sagemaker/latest/dg/shadow-tests.html
- AWS SageMaker shadow tests: "without any end user impact" https://docs.aws.amazon.com/sagemaker/latest/dg/shadow-tests.html

**c38. A canary is a partial, time-limited release that is evaluated.**
- Google SRE workbook: "a partial and time-limited deployment of a change in a service and its evaluation" https://sre.google/workbook/canarying-releases/

**c39. A gateway can centralise authentication for services.**
- Microsoft Gateway Offloading: "When multiple services share responsibilities such as authentication, monitoring, or protocol translation" https://learn.microsoft.com/en-us/azure/architecture/patterns/gateway-offloading

**c40. Rate-limit and log an agent's tool use.**
- OWASP LLM03:2026 Excessive Agency: "halt, rate-limit or escalate for human review" https://genai.owasp.org/llm2026/llm032026-excessive-agency/
- OWASP LLM03:2026 Excessive Agency: "Log and monitor the activity of LLM tools and downstream systems" https://genai.owasp.org/llm2026/llm032026-excessive-agency/

**c41. Before retrying, consider whether the operation is idempotent.**
- Microsoft Retry pattern: "Consider whether the operation is idempotent" https://learn.microsoft.com/en-us/azure/architecture/patterns/retry

**c42. Sandboxing is one of the controls for agents.**
- OWASP AI Agent Security Cheat Sheet: "least privilege, short-lived credentials, egress policy or sandboxing" https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html

**c43. A model router can pick a faster or a stronger model per request.**
- Microsoft Foundry model router: "a fast model for a quick classification or edit, and a reasoning model for planning" https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/model-router
