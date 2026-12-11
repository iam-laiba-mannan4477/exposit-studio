# What's the difference? DevOps & system design, part 1: sources

Checked 2026-12-08 against official documentation. Quotes are verbatim and short. Claim ids match `lines.py`.

## Script changes (fewest words)

| Scene | As written | Now | Why |
|---|---|---|---|
| s6 | "Horizontal needs a load balancer." | "Horizontal **usually** needs a load balancer." | Azure's Well-Architected guide says scaling out VMs "requires a separate load balancer", but load balancing is not the only way to spread work (queues and client-side routing are others). |
| s10 | "Login first, permissions second." | "One checks identity. The other checks permissions." (2026-12-11) | The independent review: no source states an order (OWASP: "an unauthenticated user may be authorized to access certain public resources"). The new lines restate c11 and c12 only. |
| s2 | "...a full operating system on virtual hardware." | "...a full operating system, with its own kernel." (2026-12-11) | The review: "virtual hardware" is not in the sources; "its own kernel" is Microsoft's wording (c1). |
| s12 | "One is trip time, the other is cars per hour." | "One is trip time. The other is how many cars get through." (2026-12-11) | Owner's wording; the analogy for c13. |
| s13 | "Six differences interviewers love to ask." | "From containers to latency: six differences worth knowing for your next interview." (2026-12-11) | The review: the old line was an unsourced claim. Now framing; it names the first and last pairs (c1, c13) and echoes the opening. |

Kept as written, noted for the reviewer:
- "starts in seconds": Docker says "a container starts in about a second", so "in seconds" holds.

## Claims

**c1. A VM runs a full OS (with its own kernel); containers share the host's kernel.**
- Docker, What is a container?: "Every VM boots its own complete operating system"; "every container on a machine shares that machine's kernel". https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/
- Microsoft, Containers vs. virtual machines: "VMs run a complete operating system–including its own kernel". https://learn.microsoft.com/en-us/virtualization/windowscontainers/about/containers-vs-vm

**c2. Containers are lighter and start fast.**
- Docker (same page): "so each one is smaller and starts faster"; "a container starts in about a second".
- Microsoft (same page): containers run "the user mode portion of an operating system ... using fewer system resources".

**c3. Docker builds and runs containers.**
- Docker (same page): "You build your own images from a recipe called a Dockerfile." The page also explains running containers from images.

**c4. Kubernetes runs containers across many machines, schedules them, scales them and restarts them when they fail.**
- Kubernetes, Overview: "Kubernetes restarts containers that fail, replaces containers, kills containers that don't respond to your user-defined health check". https://kubernetes.io/docs/concepts/overview/
- kube-scheduler: "Kube-scheduler selects an optimal node to run newly created or not yet scheduled (unscheduled) pods". https://kubernetes.io/docs/concepts/scheduling-eviction/kube-scheduler/
- Autoscaling workloads: "horizontal scaling" adds replicas; "vertical scaling" adjusts a workload's resources. https://kubernetes.io/docs/concepts/workloads/autoscaling/

**c5. When a node becomes unavailable, Kubernetes moves the work to another node.** This backs the P2 visual: a node fails and its pod lands on another node.
- Kubernetes, Kubernetes self-healing: "It automatically replaces failed containers, reschedules workloads when nodes become unavailable"; "If a container inside a Pod fails, Kubernetes restarts it based on the restartPolicy". https://kubernetes.io/docs/concepts/architecture/self-healing/

**c6. Vertical scaling adds capacity to one resource; horizontal scaling adds instances.**
- Microsoft Azure Well-Architected, Scale and partition: "Using vertical scaling, you can increase the capacity of a single resource"; "Using horizontal scaling, you can add more instances or resources to distribute the workload". https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/scale-partition

**c7. Vertical scaling hits a ceiling; scaling out usually needs a load balancer.**
- Same page: "Every resource has an upper scale limit."; "scaling out virtual machines requires a separate load balancer".

**c8. A load balancer spreads traffic across servers.**
- AWS, What is load balancing?: "distributing network traffic equally across a pool of resources". https://aws.amazon.com/what-is/load-balancing/

**c9. An API gateway is the front door for APIs.**
- AWS, What is Amazon API Gateway?: 'API Gateway acts as a "front door" for applications to access data, business logic, or functionality'; its tasks include "traffic management, authorization and access control". https://docs.aws.amazon.com/apigateway/latest/developerguide/welcome.html

**c10. A gateway handles authentication, rate limits and routing to the right service; a rate-limited request gets HTTP 429.**
- Azure Architecture Center, API gateways: "It acts as a reverse proxy and routes clients requests to the appropriate services"; "authentication, SSL termination, mutual TLS, and rate limiting". https://learn.microsoft.com/en-us/azure/architecture/microservices/design/gateway
- IETF RFC 6585, section 4: "The 429 status code indicates that the user has sent too many requests in a given amount of time". https://www.rfc-editor.org/rfc/rfc6585#section-4

**c11. Authentication verifies who you are.**
- OWASP Authentication Cheat Sheet: "the process of verifying that an individual, entity, or website is who or what it claims to be". https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html

**c12. Authorization decides what you may do, and is distinct from authentication.**
- OWASP Authorization Cheat Sheet: "Authorization is distinct from authentication which is the process of verifying an entity's identity"; NIST's definition, as quoted there: "the process of verifying that a requested action or service is approved for a specific entity"; and "an unauthenticated user may be authorized to access certain public resources" (so the script states no order). https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html

**c13. Latency is how long one request takes; throughput is requests handled per second.**
- Google SRE book, Service Level Objectives: "request latency—how long it takes to return a response to a request"; "system throughput, typically measured in requests per second". https://sre.google/sre-book/service-level-objectives/
- AWS, Throughput vs. latency: "they are not the same". AWS defines throughput as data volume, so the script follows the SRE definition. https://aws.amazon.com/compare/the-difference-between-throughput-and-latency/
- "Trip time / how many cars get through" is our own analogy and no source states it. It matches the distinction above: in P6, adding a lane raises throughput without shortening any single trip.

## Visuals

- No logos, stock photos or copyrighted images: no Docker whale, no Kubernetes wheel, no AWS marks. Product names appear as plain text.
- Icons are our own vector drawings in the Lucide manner (ISC licence) or simple shapes drawn in code.
- Stick, the presenter, is an original character drawn in code.
