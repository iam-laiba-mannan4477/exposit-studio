# 6 DevOps & System Design Differences Every Engineer Must Know (YouTube long-form): sources

c1-c13 are carried over from wtd-devops-1 (checked 2026-12-08; see `sources_base.md` for their quotes and URLs).
c14-c28 were checked 2026-12-11 (c29 on 2026-12-12) against the official pages below. Quotes are verbatim and short. Claim ids match `lines.py`.

## Carried over (c1-c13)

| id | claim | source |
|---|---|---|
| c1 | A VM runs a full OS (with its own kernel); containers share the host's kernel. | Docker docs; Microsoft Learn |
| c2 | Containers are lighter and start fast ("a container starts in about a second"). | Docker docs |
| c3 | Docker builds and runs containers. | Docker docs |
| c4 | Kubernetes runs containers across many machines, schedules them, scales them and restarts them when they fail. | kubernetes.io |
| c5 | When a node becomes unavailable, Kubernetes moves the work to another node. | kubernetes.io (self-healing) |
| c6 | Vertical scaling adds capacity to one resource; horizontal scaling adds instances. | Azure Well-Architected |
| c7 | Vertical scaling hits a ceiling; scaling out usually needs a load balancer. | Azure Well-Architected |
| c8 | A load balancer spreads traffic across servers. | AWS |
| c9 | An API gateway is the front door for APIs. | AWS API Gateway docs |
| c10 | A gateway handles authentication, rate limits and routing; a rate-limited request gets HTTP 429. | Azure Architecture Center; RFC 6585 |
| c11 | Authentication verifies who you are. | OWASP |
| c12 | Authorization decides what you may do, and is distinct from authentication; a logged-in user is often not allowed everything. | OWASP: "Authorization is distinct from authentication"; an authenticated user "is often not authorized to access every resource and perform every action" |
| c13 | Latency is how long one request takes; throughput is requests handled per second. | Google SRE book |

## New claims (c14-c28)

**c14. A VM virtualizes hardware; a container virtualizes the operating system.**
- Docker, What is a container?: "containers virtualize the operating system instead of hardware"; "Virtual machines (VMs) are an abstraction of physical hardware turning one server into many servers." https://www.docker.com/resources/what-container/

**c15. VMs can be slow to boot; a container starts in about a second.**
- Docker (same page): "VMs can also be slow to boot."
- Docker docs: "There is no operating system to boot, which is why a container starts in about a second". https://docs.docker.com/get-started/docker-concepts/the-basics/what-is-a-container/
- No source gives a VM boot time, so the script says "slow to boot", not "minutes".

**c16. A VM can run just about any operating system and gives stronger isolation than a container.**
- Microsoft Learn, Containers vs. virtual machines: "Runs just about any operating system inside the virtual machine."; "Provides complete isolation from the host operating system and other VMs."; a container "doesn't provide as strong a security boundary as a VM." https://learn.microsoft.com/en-us/virtualization/windowscontainers/about/containers-vs-vm

**c17. Kubernetes keeps moving the current state toward the desired state you declare.**
- Kubernetes, Controllers: "controllers are control loops that watch the state of your cluster, then make or request changes where needed"; "bring the current state closer to the desired state". https://kubernetes.io/docs/concepts/architecture/controller/

**c18. Kubernetes keeps a set number of copies (replicas) running.**
- Kubernetes, ReplicaSet: "A ReplicaSet's purpose is to maintain a stable set of replica Pods running at any given time." https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/

**c19. A rolling update incrementally replaces pods, so the app stays up (the script says "a few at a time", not "one by one": the Deployment default replaces up to 25% at once; reviewer 2026-12-12).**
- Kubernetes, Performing a rolling update: "A rolling update allows a Deployment update to take place with zero downtime"; "by incrementally replacing the current Pods with new ones". https://kubernetes.io/docs/tutorials/kubernetes-basics/update/update-intro/

**c20. Kubernetes runs images built with Docker, but through runtimes like containerd or CRI-O; dockershim was removed in v1.24.**
- Kubernetes, Dockershim removal FAQ: "The Kubernetes v1.24 release actually removed the dockershim from Kubernetes."; "the images produced from `docker build` will work with all CRI implementations"; containerd and CRI-O are named as runtimes. https://kubernetes.io/blog/2022/02/17/dockershim-faq/

**c21. Scaling out works best with stateless servers ("works best", not "must": sticky sessions exist; reviewer 2026-12-12); keep state (like sessions) in an external store.**
- Azure Well-Architected, Scale and partition: "stateless components that can be easily distributed across multiple instances"; "For stateful applications, you should use a state store that's external to your server." https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/scale-partition

**c22. Read replicas let a database scale reads beyond one instance.**
- AWS, Amazon RDS read replicas: "elastically scale out beyond the capacity constraints of a single DB instance for read-heavy database workloads." https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_ReadRepl.html

**c23. Sharding splits a data store into horizontal partitions.**
- Azure Architecture Center, Sharding pattern: "Divide a data store into a set of horizontal partitions or shards." https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding

**c24. A gateway and load balancers are often used together.**
- Azure Architecture Center, API gateways: "API Management doesn't perform any load balancing, so you should use it with a load balancer". https://learn.microsoft.com/en-us/azure/architecture/microservices/design/gateway
- The script says "often you use both", not "always".

**c25. 401 means the request lacks valid authentication; 403 means the server understood it and refuses (usually the server knows who you are; RFC 9110 says a request might be forbidden for reasons unrelated to credentials; reviewer 2026-12-12).**
- IETF RFC 9110, section 15.5.2: "The 401 (Unauthorized) status code indicates that the request has not been applied because it lacks valid authentication credentials for the target resource."
- Section 15.5.4: "The 403 (Forbidden) status code indicates that the server understood the request but refuses to fulfill it."; "If authentication credentials were provided in the request, the server considers them insufficient to grant access." https://www.rfc-editor.org/rfc/rfc9110

**c26. OpenID Connect adds identity on top of OAuth 2.0; OAuth 2.0 grants limited (delegated) access.**
- OpenID Connect Core 1.0: "OpenID Connect 1.0 is a simple identity layer on top of the OAuth 2.0 protocol." https://openid.net/specs/openid-connect-core-1_0.html
- IETF RFC 6749: "The OAuth 2.0 authorization framework enables a third-party application to obtain limited access to an HTTP service". https://www.rfc-editor.org/rfc/rfc6749

**c27. High percentiles (like p99) show the slow tail that an average hides.**
- Google SRE book, Service Level Objectives: "Using percentiles for indicators allows you to consider the shape of the distribution"; "a high-order percentile, such as the 99th or 99.9th, shows you a plausible worst-case value". https://sre.google/sre-book/service-level-objectives/

**c28. Batching groups work into fewer requests, which helps throughput, but each item can wait a little longer.**
- Apache Kafka, producer configuration (the official documentation text, from ProducerConfig.java): batch.size "will attempt to batch records together into fewer requests ... This helps performance on both the client and the server."; linger.ms batches "by adding a small amount of artificial delay". https://kafka.apache.org/documentation/#producerconfigs and https://github.com/apache/kafka/blob/trunk/clients/src/main/java/org/apache/kafka/clients/producer/ProducerConfig.java
- Google's SRE chapters on overload say queued requests "increase latency", but they do not state the batching trade-off. Kafka is the source here.

**c29. The kernel is the core of an operating system.** (added 2026-12-12 for the "what's a kernel?" line)
- Microsoft Learn, User mode and kernel mode: "Core operating system components function in kernel mode."; "If a kernel-mode driver crashes, it causes the entire operating system to crash." https://learn.microsoft.com/en-us/windows-hardware/drivers/gettingstarted/user-mode-and-kernel-mode
- The foundation analogy ("every program stands on it") is ours; it extends the houses vs apartments analogy of c1.

## Not sourced, so not in the script
- "VM boot in minutes": no source gives a figure. The script says "slow to boot".
- "Vertical scaling may need a restart": not in the Azure guide. Dropped.
- "Databases often scale up first": no source gives how often. The script says "one path for databases".

## Our own analogies and illustrative numbers (no source needed; labelled where shown)
- Houses vs apartments (c1); shipping container and crane vs port authority (c3, c4); bigger truck vs more trucks (c6);
  restaurant host vs hotel front desk (c8, c9); airport passport check vs boarding pass and lounge (c11, c12);
  highway trip time vs cars per hour (c13).
- "120 milliseconds" and "2,000 requests per second" are example numbers, labelled "example" on screen.
- The comment bubbles are illustrative viewer questions, with no usernames, labelled on screen and in the description.

## Visuals
- No logos (Docker, Kubernetes, AWS, ...), no stock photos. Product names appear as plain text only.
- Stick (teacher) and Byte (student) are original characters drawn in code.
