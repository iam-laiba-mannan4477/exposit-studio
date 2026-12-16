# wtd-devops-long: narration report (D)

One take per line, tail-trimmed; retakes only for failures (max 1). `kept` = out of retakes, best take kept (check it).

| unit | status | takes | score | rise st | heard after trimming | why it was retaken / flagged |
|---|---|---|---|---|---|---|
| cold_01 | done | 3 | 0.625 | None | My interviewer asked me the difference between a container and a virtual machine... and I froze. |  |
| cold_02 | done | 1 | 0.105 | None | Happens to everyone. Today we fix that. Six times. |  |
| Q | done | 3 | 0.959 | None | What's the difference? |  |
| cold_04 | done | 1 | 0.563 | None | Containers and virtual machines. Docker and Kubernetes. Scaling up and scaling out. |  |
| cold_05 | done | 1 | 0.223 | None | Load balancers and API gateways. Who you are, and what you can do. How fast, and how much. |  |
| cold_06 | done | 3 | 0.046 | None | By the end, you'll explain all six like a senior engineer. |  |
| cold_07 | done | 1 | 0.791 | None | Coming up first, containers and virtual machines. |  |
| ch1_02 | done | 1 | 0.138 | None | Picture a street of separate houses. Each has its own foundation, its own kernel, and its own plumbing. |  |
| ch1_03 | done | 3 | 0.432 | None | Wait, what's a kernel? |  |
| ch1_04 | done | 1 | 0.563 | None | The kernel is the core of an operating system. Think of it as the foundation. Every program stands on it. |  |
| ch1_05 | done | 1 | 0.22 | None | That's a virtual machine. Each one runs a full operating system, with its own kernel. |  |
| ch1_06 | done | 1 | 1.17 | None | Now picture an apartment building. Every apartment shares one foundation. |  |
| ch1_07 | done | 1 | 0.359 | None | That's a container. Containers share the host's kernel, so each one is lighter. |  |
| ch1_08 | done | 1 | 0.661 | 3.57 | So a container is just a tiny virtual machine? |  |
| ch1_09 | done | 1 | 0.165 | None | Not quite. A container doesn't carry its own kernel. It borrows the host's. That's why it's so small. |  |
| ch1_10 | done | 3 | 0.559 | None | So how much faster is it, really? |  |
| ch1_11 | done | 3 | 0.244 | None | Say you run three web apps. On virtual machines, each one boots a whole operating system first. That can be slow. |  |
| ch1_12 | done | 1 | 0.397 | None | A container has no operating system to boot. It starts in about a second. |  |
| ch1_13 | done | 3 | 0.767 | None | Then why would anyone still use a virtual machine? |  |
| ch1_14 | done | 1 | 0.161 | None | Two good reasons. A virtual machine can run just about any operating system, like Windows on a Linux server. |  |
| ch1_15 | done | 1 | 0.635 | None | And it isolates your apps more strongly than a container. |  |
| ch1_16 | done | 3 | 0.329 | None | Here's your interview answer. A virtual machine fakes a whole computer. A container shares the host's kernel. |  |
| ch1_17 | done | 3 | 0.337 | None | Quick favour. If that clicked, subscribe. Five more pairs to go. . . |  |
| ch1_18 | done | 2 | 0.367 | None | Containers are tiny and fast. But what about thousands of them? |  |
| ch2_02 | done | 1 | 0.412 | None | Think of a shipping container and one crane. Docker builds the container and runs it. |  |
| ch2_03 | done | 1 | 0.17 | None | Now think of a whole port, with thousands of containers across many docks. The port authority decides where every container goes. |  |
| ch2_04 | done | 1 | 0.371 | None | That's Kubernetes. It runs containers across many machines and schedules, scales, and restarts them. |  |
| ch2_05 | done | 1 | 1.393 | 6.49 | So they're competitors? |  |
| ch2_06 | done | 3 | 0.251 | None | No. They work together. |  |
| ch2_07 | done | 1 | 0.419 | None | You build an image with Docker, and Kubernetes runs it. Kubernetes uses runtimes like containerd under the hood, but images built with Docker still work. |  |
| ch2_08 | done | 3 | 0.083 | None | Say it's sale day at an online shop. You tell Kubernetes I want five copies of the checkout service. |  |
| ch2_09 | done | 1 | 0.076 | None | That's the desired state. Kubernetes keeps comparing it with the actual state, and closes the gap. |  |
| ch2_10 | done | 1 | 0.092 | None | A copy crashes? Kubernetes restarts it. A whole machine goes down? The work moves to a healthy machine. |  |
| ch2_11 | done | 1 | 0.294 | None | Nobody wakes up at night to restart it. People call that self -healing. |  |
| ch2_12 | done | 1 | 0.62 | None | Ship a new version. A rolling update swaps the copies a few at a time, so the shop stays up. |  |
| ch2_13 | done | 1 | 0.125 | None | Ohh! So Docker packs the box, and Kubernetes runs the port. |  |
| ch2_14 | done | 1 | 1.979 | None | Exactly. Interview answer. Docker builds and runs containers. Kubernetes runs them across many machines. |  |
| ch2_15 | done | 3 | 0.468 | None | // five copies sounds great, but what if one bigger server would do? There's a catch. |  |
| ch3_02 | done | 1 | 0.511 | None | Your delivery company is busy. You can buy a bigger truck, or you can add more trucks. |  |
| ch3_03 | done | 1 | 0.558 | None | A bigger truck is vertical scaling. You give one server more CPU and more memory. |  |
| ch3_04 | done | 1 | 0.404 | None | It's simple. But every server has an upper limit. Sooner or later, you hit the ceiling. |  |
| ch3_05 | done | 1 | 1.931 | None | // And when you hit it? |  |
| ch3_06 | done | 1 | 0.654 | None | // Then you've bought the biggest truck there is. Time to add more trucks. |  |
| ch3_07 | done | 3 | 0.12 | None | More trucks is horizontal scaling. You add more servers, usually behind a load balancer. |  |
| ch3_08 | done | 2 | 0.88 | 5.09 | So I can just add servers forever? |  |
| ch3_09 | done | 1 | 0.491 | None | It works best when your servers are stateless. If a user's session lives on one server, the next request might land on another. Server two has never heard of you. |  |
| ch3_10 | done | 3 | 0.535 | None | So you move state out, into a shared store, like a cache. |  |
| ch3_11 | done | 1 | 0.961 | None | Databases are harder to clone. One path, a bigger server first, then read replicas, then shards. |  |
| ch3_12 | done | 2 | 0.496 | None | Here's your interview answer. Vertical means one bigger server. Horizontal means more servers. . . . |  |
| ch3_13 | done | 3 | 0.795 | None | Now you've got lots of servers. Who decides which one gets the next request? |  |
| ch4_02 | done | 1 | 0.306 | None | A load balancer is like a restaurant host. Guests come in, and the host seats them evenly across the tables. |  |
| ch4_03 | done | 1 | 0.385 | None | An API gateway is more like a hotel front desk. It checks your ID, applies the rules, and sends you to the right department. |  |
| ch4_04 | kept | 2 | 2.028 | 0.03 | Isn't a gateway just a fancy load balancer? | question does not rise (rise 0.03 st) |
| ch4_05 | done | 2 | 0.233 | None | A load balancer cares about spreading the load. A gateway cares about the rules, who's calling, how often, and where the request should go. |  |
| ch4_06 | done | 2 | 0.056 | None | Say your app has two services, users and orders. Every request hits the gateway first. . . . |  |
| ch4_07 | done | 2 | 0.247 | None | The gateway checks who's calling, applies rate limits, and routes each request to the right service. |  |
| ch4_08 | done | 1 | 1.153 | None | Too many requests, too fast? The gateway answers with a 429. |  |
| ch4_09 | done | 1 | 1.504 | None | So which one do I need? |  |
| ch4_10 | done | 1 | 0.743 | None | Often, both. The gateway at the front door, and load balancers behind it, spreading traffic across each service's servers. |  |
| ch4_11 | done | 1 | 0.255 | None | Interview answer, a load balancer spreads traffic. A gateway decides who gets in and where they go. |  |
| ch4_12 | done | 1 | 0.678 | None | Speaking of who gets in, that's the next pair. And people mix these two up all the time. |  |
| ch5_02 | done | 1 | 0.464 | None | Think of an airport. At Passport Control, they check who you are. That's authentication. |  |
| ch5_03 | done | 1 | 1.414 | None | Your boarding pass decides what you're allowed to do. Which plane, which seat, whether the lounge door opens. That's authorization. |  |
| ch5_04 | done | 1 | 0.729 | None | On the web, you'll see this in two status codes. |  |
| ch5_05 | done | 1 | 0.22 | None | A 401 unauthorized means the request lacks valid credentials. The server doesn't know who you are. |  |
| ch5_06 | done | 1 | 0.227 | None | Yes, it's named unauthorized, but it really means unauthenticated. Interviewers love that one. |  |
| ch5_07 | done | 1 | 0.247 | None | A 403 forbidden means the server understood the request and refuses it. Usually it knows who you are and you're just not allowed. |  |
| ch5_08 | kept | 2 | 1.819 | 1.41 | Wait, so once I'm logged in, I can do anything? | question does not rise (rise 1.41 st) |
| ch5_09 | done | 1 | 0.149 | None | Nope. Logging in proves who you are. It doesn't give you every permission. |  |
| ch5_10 | done | 1 | 0.067 | None | Oh, 401 is the passport desk, 403 is the lounge door. |  |
| ch5_11 | done | 1 | 0.741 | None | You'll also hear two standards. OAuth 2 .0 grants limited access. OpenID, Connect adds identity on top of it. |  |
| ch5_12 | done | 1 | 1.117 | None | interview answer, authentication checks, who you are, authorization checks, what you're allowed to do. |  |
| ch5_13 | done | 1 | 0.742 | None | Next up, the last pair, the one that decides whether your app feels fast. |  |
| ch6_02 | done | 1 | 0.481 | None | Picture a highway. Latency is how long one car takes to make the trip. |  |
| ch6_03 | done | 1 | 0.929 | None | Throughput is how many cars get through per hour. |  |
| ch6_04 | done | 1 | 0.48 | None | Add more lanes and more cars get through, but each trip isn't any shorter. |  |
| ch6_05 | kept | 2 | 3.528 | -2.18 | So more lanes won't make my app feel faster. | question does not rise (rise -2.18 st) |
| ch6_06 | done | 1 | 0.455 | None | Not for one user. If every request is slow, fix the trip itself. So ask, slow for one request, or slow because too many arrive at once. |  |
| ch6_07 | done | 1 | 0.545 | None | Example numbers for an API, 120 milliseconds per request is latency, 2 ,000 requests per second is through |  |
| ch6_08 | done | 1 | 0.992 | None | And what's P99? |  |
| ch6_09 | kept | 2 | 125.923 | None | Averages hide slow requests. P99 means 99 out of 100 requests are faster than this. It's the slow tale your users actually feel. | scripted word wrong or missing (heard "Averages hide slow requests. P99 means 99 out of 100 requests are faster than this. It's the slow tale your users actually feel.") |
| ch6_10 | done | 2 | 0.829 | None | One trade -off to remember, batching. Grouping work into fewer requests helps throughput, but each item may wait a little longer. |  |
| ch6_11 | done | 2 | 0.588 | None | Interview answer, latency is time per request, throughput is, requests per second. |  |
| ch6_12 | done | 1 | 0.417 | None | Next, let's put all six together with a quick quiz. |  |
| recap_01 | done | 1 | 1.343 | None | Let's lock it in. |  |
| recap_02 | done | 2 | 0.82 | None | VIMI's virtualized hardware, containers share the kernel, Docker builds, Kubernetes runs at scale, bigger server or more server. |  |
| recap_03 | done | 1 | 0.365 | None | Load balancers spread traffic gateways guard the door who you are then what you may do trip time and cars per hour |  |
| recap_04 | done | 2 | 0.413 | None | Quick quiz. Your app gets slow at peak hours. Which two ideas do you check first? Pause and think. |  |
| recap_05 | done | 1 | 0.003 | None | latency and throughput. |  |
| recap_06 | done | 1 | 0.275 | None | Right? If it's only slow at peak, you've probably hit a throughput limit. Find the bottleneck. If it's your app servers, scale. Horizontally, add more. |  |
| recap_07 | kept | 2 | 127.245 | None | But before we wrap up, bite has one last thing to say. | scripted word wrong or missing (heard 'But before we wrap up, bite has one last thing to say.') |
| outro_01 | done | 1 | 0.866 | None | Okay, I'm ready for that interview. |  |
| outro_02 | done | 1 | 0.849 | None | Comment which pair confused you most, and I'll make the next video on it. |  |
| outro_03_p1 | done | 1 | 1.193 | None | If you want tech to make sense to you. |  |
| outro_03_p2 | kept | 2 | 110.051 | None |  | scripted word wrong or missing (heard '') |
| outro_03_p3 | kept | 2 | 110.103 | None |  | scripted word wrong or missing (heard '') |
| outro_03_p4 | done | 1 | 0.572 | None | and subscribe to Tech with Libah. |  |
| outro_04 | done | 1 | 1.606 | None | and wish me luck. |  |

98 units recorded, 32 needed a retake, 7 flagged: ch4_04, ch5_08, ch6_05, ch6_09, recap_07, outro_03_p2, outro_03_p3.
