# How companies build AI agents: sources

Checked 2026-12-16 against the pages below (snapshots cached by `review_tools.snapshot`). Quotes are verbatim.
OWASP: the current list found on genai.owasp.org on this date is the 2025 edition; prompt injection is LLM01.
NIST AI RMF is not cited: the script does not mention risk-management frameworks.

**c1. An agent uses a model and tools, in a loop, acting on the results.**
- Microsoft Agent Framework: "Individual agents that use LLMs to process inputs, call tools and MCP servers, and generate responses" https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview
- Anthropic engineering: "They are typically just LLMs using tools based on environmental feedback in a loop" https://www.anthropic.com/engineering/building-effective-agents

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

**c10. Embeddings are vectors; closeness tracks similarity of meaning.**
- Microsoft Foundry: "the distance between two embeddings in the vector space is correlated with semantic similarity" https://learn.microsoft.com/en-us/azure/ai-foundry/openai/concepts/understand-embeddings

**c11. Vector search returns the content whose vectors are most similar to the query's.**
- Microsoft Azure AI Search: "matching is based on vectors that are most similar to the query vector" https://learn.microsoft.com/en-us/azure/search/vector-search-overview

**c12. Reranking is a second pass that improves the order of results.**
- Microsoft Azure AI Search: "rerank search results" https://learn.microsoft.com/en-us/azure/search/semantic-search-overview
- Sentence Transformers docs: "can substantially improve the final results for the user" https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html

**c13. The context window is all the text the model can use for one response; history is sent in it.**
- Claude docs: "refers to all the text a language model can reference when generating a response" https://platform.claude.com/docs/en/build-with-claude/context-windows
- Microsoft Azure AI Search: "LLMs accept limited token inputs" https://learn.microsoft.com/en-us/azure/search/retrieval-augmented-generation-overview

**c14. With tool calling the model returns a structured request; the application runs it.**
- Microsoft Foundry: "it responds with a JSON object that includes the arguments for the function" https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/function-calling
- Claude docs: "It then returns a structured call that your application runs" https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview

**c15. Tool requests must be validated.**
- Microsoft Foundry: "Always verify the function calls generated by the model" https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/function-calling

**c16. MCP is an open standard for connecting AI applications to external systems.**
- MCP repository: "This repo contains the: MCP specification" https://github.com/modelcontextprotocol/modelcontextprotocol
- MCP documentation: "an open-source standard for connecting AI applications to external systems" https://modelcontextprotocol.io/docs/getting-started/intro

**c17. Give tools the fewest permissions needed.**
- OWASP LLM06:2025 Excessive Agency: "Limit the permissions that LLM extensions are granted to other systems to the minimum necessary" https://genai.owasp.org/llmrisk/llm062025-excessive-agency/

**c18. A human approves high-impact actions.**
- OWASP LLM06:2025 Excessive Agency: "require a human to approve high-impact actions before they are taken" https://genai.owasp.org/llmrisk/llm062025-excessive-agency/

**c19. Authorization is enforced by the downstream system, not the model.**
- OWASP LLM06:2025 Excessive Agency: "Implement authorization in downstream systems rather than relying on an LLM to decide if an action is allowed or not" https://genai.owasp.org/llmrisk/llm062025-excessive-agency/

**c20. Prompt injection, including indirect injection through external content, is risk LLM01.**
- OWASP LLM01:2025 Prompt Injection: "Indirect prompt injections occur when an LLM accepts input from external sources, such as websites or files" https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- OWASP Top 10 for LLM Applications: "LLM01:2025 Prompt Injection" https://genai.owasp.org/llm-top-10/

**c21. No fool-proof prevention of prompt injection is known.**
- OWASP LLM01:2025: "it is unclear if there are fool-proof methods of prevention for prompt injection" https://genai.owasp.org/llmrisk/llm01-prompt-injection/

**c22. Mark untrusted content; filter input and output.**
- OWASP LLM01:2025: "Separate and clearly denote untrusted content" https://genai.owasp.org/llmrisk/llm01-prompt-injection/
- OWASP LLM01:2025: "Implement input and output filtering" https://genai.owasp.org/llmrisk/llm01-prompt-injection/

**c23. Sensitive personal data should be kept out of logs, or masked.**
- OWASP Logging Cheat Sheet: "should usually not be recorded directly in the logs" https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html

**c24. A golden dataset is trusted input-output pairs used for testing.**
- Microsoft Well-Architected: "golden dataset consists of trusted input-output pairs, typically created or validated by humans" https://learn.microsoft.com/en-us/azure/well-architected/ai/test

**c25. Rule-based and model-as-judge evaluators exist; judges have biases.**
- Microsoft Foundry observability: "AI-assisted evaluators use a judge model to score responses" https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/observability
- Zheng et al., LLM-as-a-Judge: "including position, verbosity, and self-enhancement biases" https://arxiv.org/abs/2306.05685

**c26. Evals run as quality gates in CI/CD to stop regressions.**
- Microsoft Foundry observability: "integrate automated quality gates into CI/CD pipelines" https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/observability
- Microsoft Well-Architected: "prevents quality regressions" https://learn.microsoft.com/en-us/azure/well-architected/ai/test

**c27. Production monitoring continues after release.**
- Microsoft Foundry observability: "Production monitoring ensures your deployed AI applications maintain quality and performance in real-world conditions" https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/observability

**c28. Kubernetes can add copies when load rises.**
- Kubernetes docs: "Horizontal scaling means that the response to increased load is to deploy more Pods" https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/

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
- Microsoft Foundry observability: "You can trace, evaluate" https://learn.microsoft.com/en-us/azure/ai-foundry/concepts/observability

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

**c40. Rate-limit and log an agent's actions.**
- OWASP LLM06:2025 Excessive Agency: "Implement rate-limiting to reduce the number of undesirable actions that can take place within a given time period" https://genai.owasp.org/llmrisk/llm062025-excessive-agency/
- OWASP LLM06:2025 Excessive Agency: "Log and monitor the activity of LLM extensions and downstream systems" https://genai.owasp.org/llmrisk/llm062025-excessive-agency/

**c41. Before retrying, consider whether the operation is idempotent.**
- Microsoft Retry pattern: "Consider whether the operation is idempotent" https://learn.microsoft.com/en-us/azure/architecture/patterns/retry

**c42. Sandboxing is one of the controls for agents.**
- OWASP AI Agent Security Cheat Sheet: "least privilege, short-lived credentials, egress policy or sandboxing" https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html
