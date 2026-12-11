# 6 DevOps & System Design Differences Every Engineer Must Know: script (G1, pending review)

Speakers: **T** = the teacher (Stick), **B** = the student (Byte). Emotion per line. `|` = the emphasis pause (not spoken). Claims: `sources.md`.
Revision 2026-12-12 (2): the owner's G1 review (kernel named before Byte asks; stateless logic; Byte answers the quiz; 401 Unauthorized = unauthenticated; OAuth before OIDC; machine, not node; p99 in plain words; sheepish cold open; pronunciation table PRON in lines.py; outro on the end-slide rule with 0.55 s pauses).
Length: 1359 spoken words; estimated total ~545 s = 9.1 min (hard range 7-10 min).
## Chapters (estimated)

- 0:00 Intro
- 0:33 Containers vs Virtual Machines
- 2:03 Docker vs Kubernetes
- 3:28 Vertical vs Horizontal Scaling
- 4:38 Load Balancer vs API Gateway
- 5:50 Authentication vs Authorization
- 7:01 Latency vs Throughput
- 8:06 Recap and quiz
- 8:48 Outro

Revision 2026-12-12: linter fixes (kernel explained by Byte's question and Stick's analogy before first use; a forward pointer at the end of the cold open, ch5, ch6 and the recap; three lines rewritten below grade 10; the cold-open hook kept, its lint finding waived on the owner's word).

## Cold open  (~33 s, target 30 s, 76 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | sheepish | My interviewer asked me the difference between a container and a virtual machine... and I froze. | - | - | - |
| 2 | T | warm | Happens to everyone. Today we fix that. Six times. | - | on screen: SIX TIMES | - |
| 3 | B | curious | What's the difference? | - | montage: the six pairs flash past | waived: hook |
| 4 | T | mature | Containers and virtual machines. Docker and Kubernetes. Scaling up and scaling out. | - | montage | - |
| 5 | T | mature | Load balancers and API gateways. Who you are, and what you can do. How fast, and how much. | - | montage | - |
| 6 | T | confident | By the end, you'll explain all six | like a senior engineer. | - | - | - |
| 7 | T | warm | Coming up first: containers and virtual machines. | - | chapter card 1 slides in | - |

## Containers vs Virtual Machines  (~91 s, target 80 s, 229 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 1 | - |
| 2 | T | mature | Picture a street of separate houses. Each has its own foundation, its own kernel, and its own plumbing. | - | analogy: houses (2.5D parallax) | waived: jargon |
| 3 | B | curious | Wait, what's a kernel? | - | kernel label on the foundation | - |
| 4 | T | mature | The kernel is the core of an operating system. Think of it as the foundation: every program stands on it. | c29 | foundation glows | - |
| 5 | T | mature | That's a virtual machine. Each one runs a full operating system, with its own kernel. | c1 | - | - |
| 6 | T | mature | Now picture an apartment building. Every apartment shares one foundation. | - | analogy: apartments | - |
| 7 | T | mature | That's a container. Containers share the host's kernel, so each one is lighter. | c1, c2 | houses and apartments morph into the stacks; 3D: VM/container stack orbit | - |
| 8 | B | curious | So a container is just a tiny virtual machine? | - | myth card | - |
| 9 | T | mature | Not quite. A container doesn't carry its own kernel. It borrows the host's. That's why it's so small. | c1, c2 | myth vs fact stamp | - |
| 10 | B | curious | So how much faster is it, really? | - | - | - |
| 11 | T | mature | Say you run three web apps. On virtual machines, each one boots a whole operating system first. That can be slow. | c15 | example: three web apps | - |
| 12 | T | mature | A container has no operating system to boot. It starts in about a second. | c15 | stopwatch race | - |
| 13 | B | curious | Then why would anyone still use a virtual machine? | - | - | - |
| 14 | T | mature | Two good reasons. A virtual machine can run just about any operating system, like Windows on a Linux server. | c16 | - | - |
| 15 | T | mature | And it isolates your apps more strongly than a container. | c16 | - | - |
| 16 | T | confident | Here's your interview answer. A virtual machine fakes a whole computer. A container | shares the host's kernel. | c14 | Interview answer card | - |
| 17 | T | warm | Quick favour: if that clicked, subscribe. Five more pairs to go. | - | soft subscribe chip (after the first payoff) | - |
| 18 | T | warm | Containers are tiny and fast. But what about thousands of them? | - | open loop | - |

## Docker vs Kubernetes  (~84 s, target 90 s, 213 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 2 | - |
| 2 | T | mature | Think of a shipping container and one crane. Docker builds the container and runs it. | c3 | analogy: crane | - |
| 3 | T | mature | Now think of a whole port, with thousands of containers across many docks. The port authority decides where every container goes. | - | analogy: port authority | - |
| 4 | T | mature | That's Kubernetes. It runs containers across many machines, and schedules, scales and restarts them. | c4 | - | - |
| 5 | B | curious | So they're competitors? | - | myth card | - |
| 6 | T | warm | No. They work together. | - | myth vs fact stamp | - |
| 7 | T | mature | You build an image with Docker, and Kubernetes runs it. Kubernetes uses runtimes like containerd under the hood, but images built with Docker still work. | c3, c20 | fact card: dockershim removed in v1.24 | - |
| 8 | T | mature | Say it's sale day at an online shop. You tell Kubernetes: I want five copies of the checkout service. | c18 | desired: 5 | - |
| 9 | T | confident | That's the desired state. Kubernetes keeps comparing it with the actual state, | and closes the gap. | c17 | desired vs actual counter | - |
| 10 | T | mature | A copy crashes? Kubernetes restarts it. A whole machine goes down? The work moves to a healthy machine. | c4, c5 | 3D: node fails, pod moves | - |
| 11 | T | warm | Nobody wakes up at night to restart it. People call that self-healing. | c5 | - | - |
| 12 | T | mature | And when you ship a new version, a rolling update swaps the copies a few at a time, so the shop stays up. | c19 | 3D: v1 to v2, a few pods at a time | - |
| 13 | B | warm | Ohh! So Docker packs the box, and Kubernetes runs the port. | - | lightbulb | - |
| 14 | T | confident | Exactly. Interview answer: Docker builds and runs containers. Kubernetes runs them | across many machines. | c3, c4 | Interview answer card | - |
| 15 | T | warm | Five copies sounds great. But what if one bigger server would do? There's a catch. | - | open loop | - |

## Vertical vs Horizontal Scaling  (~70 s, target 80 s, 176 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 3 | - |
| 2 | T | mature | Your delivery company is busy. You can buy a bigger truck, or you can add more trucks. | - | analogy: trucks | - |
| 3 | T | mature | A bigger truck is vertical scaling. You give one server more CPU and more memory. | c6 | server grows | - |
| 4 | T | mature | It's simple. But every server has an upper limit. Sooner or later, you hit the ceiling. | c7 | ceiling line | - |
| 5 | B | curious | And when you hit it? | - | - | - |
| 6 | T | warm | Then you've bought the biggest truck there is. Time to add more trucks. | - | truck at the ceiling | - |
| 7 | T | mature | More trucks is horizontal scaling. You add more servers, usually behind a load balancer. | c6, c7 | servers multiply | - |
| 8 | B | curious | So I can just add servers forever? | - | comment bubble (illustrative) | - |
| 9 | T | mature | It works best when your servers are stateless. If a user's session lives on one server, the next request might land on another, and server two has never heard of you. | c21 | Byte shrugs | - |
| 10 | T | confident | So you move state out, | into a shared store, like a cache. | c21 | session icon moves to cache | - |
| 11 | T | mature | Databases are harder to clone. One path: a bigger server first, then read replicas, then shards. | c22, c23 | replicas, shards | - |
| 12 | T | confident | Here's your interview answer. Vertical means one bigger server. Horizontal | means more servers. | c6 | Interview answer card | - |
| 13 | T | warm | Now you've got lots of servers. Who decides which one gets the next request? | - | open loop | - |

## Load Balancer vs API Gateway  (~72 s, target 80 s, 181 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 4 | - |
| 2 | T | mature | A load balancer is like a restaurant host. Guests come in, and the host seats them evenly across the tables. | c8 | analogy: host; round-robin dots | - |
| 3 | T | mature | An API gateway is more like a hotel front desk. It checks your ID, applies the rules, and sends you to the right department. | c9, c10 | analogy: front desk | - |
| 4 | B | curious | Isn't a gateway just a fancy load balancer? | - | comment bubble (illustrative) | - |
| 5 | T | mature | A load balancer cares about spreading the load. A gateway cares about the rules: who's calling, how often, and where the request should go. | c8, c10 | - | - |
| 6 | T | mature | Say your app has two services: users and orders. Every request hits the gateway first. | - | example: /users, /orders | - |
| 7 | T | mature | The gateway checks who's calling, applies rate limits, and routes each request to the right service. | c10 | key, speedometer, signs | - |
| 8 | T | mature | Too many requests too fast? The gateway answers with a 429. | c10 | 429 card | - |
| 9 | B | curious | So which one do I need? | - | - | - |
| 10 | T | confident | Often, | both. The gateway at the front door, and load balancers behind it, spreading traffic across each service's servers. | c24, c8 | combined diagram builds | - |
| 11 | T | confident | Interview answer: a load balancer spreads traffic. A gateway | decides who gets in and where they go. | c8, c10 | Interview answer card | - |
| 12 | T | warm | Speaking of who gets in, that's the next pair. And people mix these two up all the time. | - | open loop | - |

## Authentication vs Authorization  (~71 s, target 70 s, 179 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 5 | - |
| 2 | T | mature | Think of an airport. At passport control, they check who you are. That's authentication. | c11 | passport scanner | - |
| 3 | T | mature | Your boarding pass decides what you're allowed to do: which plane, which seat, whether the lounge door opens. That's authorization. | c12 | gate, lounge door opens or stays locked; optional 3D: airport gate | - |
| 4 | T | mature | On the web, you'll see this in two status codes. | - | - | - |
| 5 | T | mature | A 401, Unauthorized, means the request lacks valid credentials. The server doesn't know who you are. | c25 | 401 card | - |
| 6 | T | warm | Yes, it's named Unauthorized, but it really means unauthenticated. Interviewers love that one. | c25 | stamp: Unauthorized = unauthenticated | - |
| 7 | T | mature | A 403, Forbidden, means the server understood the request, and refuses it. Usually it knows who you are, and you're just not allowed. | c25 | 403 card | - |
| 8 | B | curious | Wait. So once I'm logged in, I can do anything? | - | myth card | - |
| 9 | T | mature | Nope. Logging in proves who you are. It doesn't give you every permission. | c12 | myth vs fact stamp | - |
| 10 | B | warm | Ohh! 401 is the passport desk. 403 is the lounge door! | - | lightbulb | - |
| 11 | T | mature | You'll also hear two standards. OAuth 2.0 grants limited access. OpenID Connect adds identity on top of it. | c26 | - | - |
| 12 | T | confident | Interview answer: authentication checks who you are. Authorization checks | what you're allowed to do. | c11, c12 | Interview answer card | - |
| 13 | T | warm | Next up, the last pair: the one that decides whether your app feels fast. | - | open loop | - |

## Latency vs Throughput  (~64 s, target 70 s, 161 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | curious | What's the difference? | - | chapter card 6 | - |
| 2 | T | mature | Picture a highway. Latency is how long one car takes to make the trip. | c13 | 3D: highway with cars; stopwatch | - |
| 3 | T | mature | Throughput is how many cars get through per hour. | c13 | cars-per-hour meter | - |
| 4 | T | confident | Add more lanes, and more cars get through. But each trip | isn't any shorter. | - | lanes added | - |
| 5 | B | curious | So more lanes won't make my app feel faster? | - | - | - |
| 6 | T | mature | Not for one user. If every request is slow, fix the trip itself. So ask: slow for one request, or slow because too many arrive at once? | c13 | pause and think card | - |
| 7 | T | mature | Example numbers for an API: 120 milliseconds per request is latency. 2,000 requests per second is throughput. | c13 | labelled: example numbers | - |
| 8 | B | curious | And what's p99? | - | comment bubble (illustrative) | - |
| 9 | T | mature | Averages hide slow requests. p99 means 99 out of 100 requests are faster than this. It's the slow tail your users actually feel. | c27 | p99 bar | - |
| 10 | T | mature | One trade-off to remember: batching. Grouping work into fewer requests helps throughput, but each item may wait a little longer. | c28 | batching truck | - |
| 11 | T | confident | Interview answer: latency is time per request. Throughput is | requests per second. | c13 | Interview answer card | - |
| 12 | T | warm | Next, let's put all six together, with a quick quiz. | - | cheat sheet slides in | - |

## Recap and quiz  (~43 s, target 45 s, 103 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | T | mature | Let's lock it in. | - | cheat sheet builds | - |
| 2 | T | mature | VMs virtualize hardware; containers share the kernel. Docker builds; Kubernetes runs at scale. Bigger server or more servers. | c14, c3, c4, c6 | grid row 1-3 | - |
| 3 | T | mature | Load balancers spread traffic; gateways guard the door. Who you are, then what you may do. Trip time and cars per hour. | c8, c10, c11, c12, c13 | grid row 4-6 | - |
| 4 | T | warm | Quick quiz. Your app gets slow at peak hours. Which two ideas do you check first? Pause and think. | - | pause and think card | - |
| 5 | B | confident | Latency and throughput! | - | Byte raises hand | - |
| 6 | T | confident | Right. If it's only slow at peak, you've probably hit a throughput limit. Find the bottleneck. If it's your app servers, scale | horizontally: add more. | c13, c6 | answer card | - |
| 7 | T | warm | But before we wrap up, Byte has one last thing to say. | - | Byte steps in | - |

## Outro  (~16 s, target 20 s, 41 words)

| # | who | emotion | line | claims | on screen | lint note (never spoken or shown) |
|---|---|---|---|---|---|---|
| 1 | B | warm | Okay... I'm ready for that interview. | - | - | - |
| 2 | T | warm | Comment which pair confused you most, and I'll make the next video on it. | - | end-screen safe | - |
| 3 | T | warm | If you want tech to make sense to you, | Like. | Share. | And subscribe to Tech with Laiba. | - | end-screen safe | - |
| 4 | B | warm | And wish me luck! | - | thumbs-up | - |

# Script lint

## Script lint: PASS

101 lines, 1359 words, ~552.7 s; mean grade 4.5; 'you' in 35% of lines.

**Warnings**

| Rule | Line | t (s) | Issue |
|---|---|---|---|
| long | 37 | 185.8 | 23 words in one sentence |
| long | 49 | 248.2 | 23 words in one sentence |

**Waived (with reasons; the reviewer checks them)**

| Rule | Line | Issue | Reason |
|---|---|---|---|
| hook | 3 | no question or promise in the first 5 s (first at 10.2 s) | owner accepted 2026-12-12: the story hook '...and I froze' (0-4 s) is the hook; the first question follows it |
| jargon | 9 | 'kernel' is used before it is defined | owner 2026-12-12: Stick names the word first so Byte can ask 'what's a kernel?'; defined two lines later |

