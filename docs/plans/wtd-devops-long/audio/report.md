# wtd-devops-long: narration report (D)

One take per line, tail-trimmed; retakes only for failures (max 1). `kept` = out of retakes, best take kept (check it).

| unit | status | takes | score | rise st | heard after trimming | why it was retaken / flagged |
|---|---|---|---|---|---|---|
| cold_01 | open | 3 | 26.134 | None | My interviewer asked me the difference between a container and a virtual machine... and I froze. of | 1 extra word(s) after the cut (heard 'My interviewer asked me the difference between a container and a virtual machine... and I froze. of') |
| cold_02 | done | 1 | 0.105 | None | Happens to everyone. Today we fix that. Six times. |  |
| Q | done | 3 | 0.959 | None | What's the difference? |  |
| cold_04 | done | 1 | 0.563 | None | Containers and virtual machines. Docker and Kubernetes. Scaling up and scaling out. |  |
| cold_05 | done | 1 | 0.223 | None | Load balancers and API gateways. Who you are, and what you can do. How fast, and how much. |  |
| cold_06 | open | 3 | 25.939 | None | by the end, you'll explain all six like a senior engineer. near. | 1 extra word(s) after the cut (heard "by the end, you'll explain all six like a senior engineer. near.") |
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
| ch1_17 | open | 3 | 26.228 | None | Quick favour, if that clicked, subscribe. Five more pairs to go. So, | 1 extra word(s) after the cut (heard 'Quick favour, if that clicked, subscribe. Five more pairs to go. So,') |
| ch1_18 | done | 2 | 0.367 | None | Containers are tiny and fast. But what about thousands of them? |  |
| ch2_02 | done | 1 | 0.412 | None | Think of a shipping container and one crane. Docker builds the container and runs it. |  |
| ch2_03 | done | 1 | 0.17 | None | Now think of a whole port, with thousands of containers across many docks. The port authority decides where every container goes. |  |
| ch2_04 | done | 1 | 0.371 | None | That's Kubernetes. It runs containers across many machines and schedules, scales, and restarts them. |  |
| ch2_05 | done | 1 | 1.393 | 6.49 | So they're competitors? |  |
| ch2_06 | open | 3 | 27.704 | None | No. They work together. again. | 1 extra word(s) after the cut (heard 'No. They work together. again.') |
| ch2_07 | done | 1 | 0.419 | None | You build an image with Docker, and Kubernetes runs it. Kubernetes uses runtimes like containerd under the hood, but images built with Docker still work. |  |
| ch2_08 | open | 3 | 25.806 | None | Say it's sale day at an online shop. You tell Kubernetes I want five copies of the checkout service. service. | 1 extra word(s) after the cut (heard "Say it's sale day at an online shop. You tell Kubernetes I want five copies of the checkout service. service.") |
| ch2_09 | done | 1 | 0.076 | None | That's the desired state. Kubernetes keeps comparing it with the actual state, and closes the gap. |  |
| ch2_10 | done | 1 | 0.092 | None | A copy crashes? Kubernetes restarts it. A whole machine goes down? The work moves to a healthy machine. |  |
| ch2_11 | done | 1 | 0.294 | None | Nobody wakes up at night to restart it. People call that self -healing. |  |
| ch2_12 | open | 1 | 153.62 | None | Ship a new version? A rolling update swaps the copies a few at a time, so the shop stays up. I love you. I love you. | 6 extra word(s) after the cut (heard 'Ship a new version? A rolling update swaps the copies a few at a time, so the shop stays up. I love you. I love you.') |
| ch2_13 | done | 1 | 0.125 | None | Ohh! So Docker packs the box, and Kubernetes runs the port. |  |
| ch2_14 | done | 1 | 1.979 | None | Exactly. Interview answer. Docker builds and runs containers. Kubernetes runs them across many machines. |  |
| ch2_15 | done | 3 | 0.468 | None | // five copies sounds great, but what if one bigger server would do? There's a catch. |  |
| ch3_02 | done | 1 | 0.511 | None | Your delivery company is busy. You can buy a bigger truck, or you can add more trucks. |  |
| ch3_03 | done | 1 | 0.558 | None | A bigger truck is vertical scaling. You give one server more CPU and more memory. |  |
| ch3_04 | done | 1 | 0.404 | None | It's simple. But every server has an upper limit. Sooner or later, you hit the ceiling. |  |
| ch3_05 | done | 1 | 1.931 | None | // And when you hit it? |  |
| ch3_06 | done | 1 | 0.654 | None | // Then you've bought the biggest truck there is. Time to add more trucks. |  |
| ch3_07 | open | 3 | 25.834 | None | More trucks is horizontal scaling. You add more servers, usually behind a load balancer. Sir. | 1 extra word(s) after the cut (heard 'More trucks is horizontal scaling. You add more servers, usually behind a load balancer. Sir.') |
| ch3_08 | done | 2 | 0.88 | 5.09 | So I can just add servers forever? |  |
| ch3_09 | done | 1 | 0.491 | None | It works best when your servers are stateless. If a user's session lives on one server, the next request might land on another. Server two has never heard of you. |  |
| ch3_10 | open | 3 | 26.326 | None | So you move state out, into a shared store, like a cache. Yeah. | 1 extra word(s) after the cut (heard 'So you move state out, into a shared store, like a cache. Yeah.') |
| ch3_11 | done | 1 | 0.961 | None | Databases are harder to clone. One path, a bigger server first, then read replicas, then shards. |  |
| ch3_12 | done | 2 | 0.496 | None | Here's your interview answer. Vertical means one bigger server. Horizontal means more servers. . . . |  |
| ch3_13 | open | 3 | 26.327 | None | Now you've got lots of servers. Who decides which one gets the next request? request. | 1 extra word(s) after the cut (heard "Now you've got lots of servers. Who decides which one gets the next request? request.") |
| ch4_02 | done | 1 | 0.306 | None | A load balancer is like a restaurant host. Guests come in, and the host seats them evenly across the tables. |  |
| ch4_03 | done | 1 | 0.385 | None | An API gateway is more like a hotel front desk. It checks your ID, applies the rules, and sends you to the right department. |  |
| ch4_04 | open | 2 | 2.028 | 0.03 | Isn't a gateway just a fancy load balancer? | question does not rise (rise 0.03 st) |
| ch4_05 | open | 2 | 26.179 | None | A load balancer cares about spreading the load. A gateway cares about the rules, who's calling, how often, and where the request should go. No. | 1 extra word(s) after the cut (heard "A load balancer cares about spreading the load. A gateway cares about the rules, who's calling, how often, and where the request should go. No.") |
| ch4_06 | open | 2 | 25.734 | None | Say your app has two services, users and orders. Every request hits the gateway first. first. | 1 extra word(s) after the cut (heard 'Say your app has two services, users and orders. Every request hits the gateway first. first.') |
| ch4_07 | open | 2 | 51.47 | None | The gateway checks who's calling, applies rate limits, and routes each request to the right service. Service 8 | 2 extra word(s) after the cut (heard "The gateway checks who's calling, applies rate limits, and routes each request to the right service. Service 8") |
| ch4_08 | open | 1 | 78.711 | None | Too many requests too fast? The gateway answers with a 429. 3 5 9 | 3 extra word(s) after the cut (heard 'Too many requests too fast? The gateway answers with a 429. 3 5 9') |
| ch4_09 | done | 1 | 1.504 | None | So which one do I need? |  |
| ch4_10 | done | 1 | 0.743 | None | Often, both. The gateway at the front door, and load balancers behind it, spreading traffic across each service's servers. |  |
| ch4_11 | done | 1 | 0.255 | None | Interview answer, a load balancer spreads traffic. A gateway decides who gets in and where they go. |  |
| ch4_12 | done | 1 | 0.678 | None | Speaking of who gets in, that's the next pair. And people mix these two up all the time. |  |
| ch5_02 | not recorded | | | | | |
| ch5_03 | not recorded | | | | | |
| ch5_04 | not recorded | | | | | |
| ch5_05 | not recorded | | | | | |
| ch5_06 | not recorded | | | | | |
| ch5_07 | not recorded | | | | | |
| ch5_08 | not recorded | | | | | |
| ch5_09 | not recorded | | | | | |
| ch5_10 | not recorded | | | | | |
| ch5_11 | not recorded | | | | | |
| ch5_12 | not recorded | | | | | |
| ch5_13 | not recorded | | | | | |
| ch6_02 | not recorded | | | | | |
| ch6_03 | not recorded | | | | | |
| ch6_04 | not recorded | | | | | |
| ch6_05 | not recorded | | | | | |
| ch6_06 | not recorded | | | | | |
| ch6_07 | not recorded | | | | | |
| ch6_08 | not recorded | | | | | |
| ch6_09 | not recorded | | | | | |
| ch6_10 | not recorded | | | | | |
| ch6_11 | not recorded | | | | | |
| ch6_12 | not recorded | | | | | |
| recap_01 | not recorded | | | | | |
| recap_02 | not recorded | | | | | |
| recap_03 | not recorded | | | | | |
| recap_04 | not recorded | | | | | |
| recap_05 | not recorded | | | | | |
| recap_06 | not recorded | | | | | |
| recap_07 | not recorded | | | | | |
| outro_01 | not recorded | | | | | |
| outro_02 | not recorded | | | | | |
| outro_03_p1 | not recorded | | | | | |
| outro_03_p2 | not recorded | | | | | |
| outro_03_p3 | not recorded | | | | | |
| outro_03_p4 | not recorded | | | | | |
| outro_04 | not recorded | | | | | |

61 units recorded, 22 needed a retake, 14 flagged: cold_01, cold_06, ch1_17, ch2_06, ch2_08, ch2_12, ch3_07, ch3_10, ch3_13, ch4_04, ch4_05, ch4_06, ch4_07, ch4_08.
