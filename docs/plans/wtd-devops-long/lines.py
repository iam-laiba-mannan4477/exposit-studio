"""The script: "6 DevOps & System Design Differences Every Engineer Must Know" (YouTube long-form, 16:9).
Written from the owner's outline (2026-12-11). Each line: (speaker, emotion, text, claim ids, on-screen note).
  speaker: T = the teacher (Stick), B = the student (Byte)
  emotion: sheepish (a little embarrassed), curious (questions, rising), mature (explanations), confident (key insights, with an emphasis pause
           before the word marked with |), warm (jokes and light moments)
A "|" in a line marks the emphasis pause; it is not spoken or shown. Claims: sources.md. Lines with no claim are
framing, questions or our own analogies (listed in sources.md)."""

Q = "What's the difference?"          # ONE best take by Byte, reused in every chapter

CHAPTERS = [
 ("cold", "Cold open", 30, [
  ("B", "sheepish", "My interviewer asked me the difference between a container and a virtual machine... and I froze.", [], ""),
  ("T", "warm", "Happens to everyone. Today we fix that. Six times.", [], "on screen: SIX TIMES"),
  ("B", "curious", Q, [], "montage: the six pairs flash past",
   {"waive": {"hook": "owner accepted 2026-12-12: the story hook '...and I froze' (0-4 s) is the hook; the first question follows it"}}),
  ("T", "mature", "Containers and virtual machines. Docker and Kubernetes. Scaling up and scaling out.", [], "montage"),
  ("T", "mature", "Load balancers and API gateways. Who you are, and what you can do. How fast, and how much.", [], "montage"),
  ("T", "confident", "By the end, you'll explain all six | like a senior engineer.", [], ""),
  ("T", "warm", "Coming up first: containers and virtual machines.", [], "chapter card 1 slides in"),
 ]),
 ("ch1", "Containers vs Virtual Machines", 80, [
  ("B", "curious", Q, [], "chapter card 1"),
  ("T", "mature", "Picture a street of separate houses. Each has its own foundation, its own kernel, and its own plumbing.", [], "analogy: houses (2.5D parallax)",
   {"waive": {"jargon": "owner 2026-12-12: Stick names the word first so Byte can ask 'what's a kernel?'; defined two lines later"}}),
  ("B", "curious", "Wait, what's a kernel?", [], "kernel label on the foundation"),
  ("T", "mature", "The kernel is the core of an operating system. Think of it as the foundation: every program stands on it.", ["c29"], "foundation glows"),
  ("T", "mature", "That's a virtual machine. Each one runs a full operating system, with its own kernel.", ["c1"], ""),
  ("T", "mature", "Now picture an apartment building. Every apartment shares one foundation.", [], "analogy: apartments"),
  ("T", "mature", "That's a container. Containers share the host's kernel, so each one is lighter.", ["c1", "c2"], "houses and apartments morph into the stacks; 3D: VM/container stack orbit"),
  ("B", "curious", "So a container is just a tiny virtual machine?", [], "myth card"),
  ("T", "mature", "Not quite. A container doesn't carry its own kernel. It borrows the host's. That's why it's so small.", ["c1", "c2"], "myth vs fact stamp"),
  ("B", "curious", "So how much faster is it, really?", [], ""),
  ("T", "mature", "Say you run three web apps. On virtual machines, each one boots a whole operating system first. That can be slow.", ["c15"], "example: three web apps"),
  ("T", "mature", "A container has no operating system to boot. It starts in about a second.", ["c15"], "stopwatch race"),
  ("B", "curious", "Then why would anyone still use a virtual machine?", [], ""),
  ("T", "mature", "Two good reasons. A virtual machine can run just about any operating system, like Windows on a Linux server.", ["c16"], ""),
  ("T", "mature", "And it isolates your apps more strongly than a container.", ["c16"], ""),
  ("T", "confident", "Here's your interview answer. A virtual machine fakes a whole computer. A container | shares the host's kernel.", ["c14"], "Interview answer card"),
  ("T", "warm", "Quick favour: if that clicked, subscribe. Five more pairs to go.", [], "soft subscribe chip (after the first payoff)"),
  ("T", "warm", "Containers are tiny and fast. But what about thousands of them?", [], "open loop"),
 ]),
 ("ch2", "Docker vs Kubernetes", 90, [
  ("B", "curious", Q, [], "chapter card 2"),
  ("T", "mature", "Think of a shipping container and one crane. Docker builds the container and runs it.", ["c3"], "analogy: crane"),
  ("T", "mature", "Now think of a whole port, with thousands of containers across many docks. The port authority decides where every container goes.", [], "analogy: port authority"),
  ("T", "mature", "That's Kubernetes. It runs containers across many machines, and schedules, scales and restarts them.", ["c4"], ""),
  ("B", "curious", "So they're competitors?", [], "myth card"),
  ("T", "warm", "No. They work together.", [], "myth vs fact stamp"),
  ("T", "mature", "You build an image with Docker, and Kubernetes runs it. Kubernetes uses runtimes like containerd under the hood, but images built with Docker still work.", ["c3", "c20"], "fact card: dockershim removed in v1.24"),
  ("T", "mature", "Say it's sale day at an online shop. You tell Kubernetes: I want five copies of the checkout service.", ["c18"], "desired: 5"),
  ("T", "confident", "That's the desired state. Kubernetes keeps comparing it with the actual state, | and closes the gap.", ["c17"], "desired vs actual counter"),
  ("T", "mature", "A copy crashes? Kubernetes restarts it. A whole machine goes down? The work moves to a healthy machine.", ["c4", "c5"], "3D: node fails, pod moves"),
  ("T", "warm", "Nobody wakes up at night to restart it. People call that self-healing.", ["c5"], ""),
  ("T", "mature", "Ship a new version? A rolling update swaps the copies a few at a time, so the shop stays up.", ["c19"], "3D: v1 to v2, a few pods at a time"),
  ("B", "warm", "Ohh! So Docker packs the box, and Kubernetes runs the port.", [], "lightbulb"),
  ("T", "confident", "Exactly. Interview answer: Docker builds and runs containers. Kubernetes runs them | across many machines.", ["c3", "c4"], "Interview answer card"),
  ("T", "warm", "Five copies sounds great. But what if one bigger server would do? There's a catch.", [], "open loop"),
 ]),
 ("ch3", "Vertical vs Horizontal Scaling", 80, [
  ("B", "curious", Q, [], "chapter card 3"),
  ("T", "mature", "Your delivery company is busy. You can buy a bigger truck, or you can add more trucks.", [], "analogy: trucks"),
  ("T", "mature", "A bigger truck is vertical scaling. You give one server more CPU and more memory.", ["c6"], "server grows"),
  ("T", "mature", "It's simple. But every server has an upper limit. Sooner or later, you hit the ceiling.", ["c7"], "ceiling line"),
  ("B", "curious", "And when you hit it?", [], ""),
  ("T", "warm", "Then you've bought the biggest truck there is. Time to add more trucks.", [], "truck at the ceiling"),
  ("T", "mature", "More trucks is horizontal scaling. You add more servers, usually behind a load balancer.", ["c6", "c7"], "servers multiply"),
  ("B", "curious", "So I can just add servers forever?", [], "comment bubble (illustrative)"),
  ("T", "mature", "It works best when your servers are stateless. If a user's session lives on one server, the next request might land on another. Server two has never heard of you.", ["c21"], "Byte shrugs"),
  ("T", "confident", "So you move state out, | into a shared store, like a cache.", ["c21"], "session icon moves to cache"),
  ("T", "mature", "Databases are harder to clone. One path: a bigger server first, then read replicas, then shards.", ["c22", "c23"], "replicas, shards"),
  ("T", "confident", "Here's your interview answer. Vertical means one bigger server. Horizontal | means more servers.", ["c6"], "Interview answer card"),
  ("T", "warm", "Now you've got lots of servers. Who decides which one gets the next request?", [], "open loop"),
 ]),
 ("ch4", "Load Balancer vs API Gateway", 80, [
  ("B", "curious", Q, [], "chapter card 4"),
  ("T", "mature", "A load balancer is like a restaurant host. Guests come in, and the host seats them evenly across the tables.", ["c8"], "analogy: host; round-robin dots"),
  ("T", "mature", "An API gateway is more like a hotel front desk. It checks your ID, applies the rules, and sends you to the right department.", ["c9", "c10"], "analogy: front desk"),
  ("B", "curious", "Isn't a gateway just a fancy load balancer?", [], "comment bubble (illustrative)"),
  ("T", "mature", "A load balancer cares about spreading the load. A gateway cares about the rules: who's calling, how often, and where the request should go.", ["c8", "c10"], ""),
  ("T", "mature", "Say your app has two services: users and orders. Every request hits the gateway first.", [], "example: /users, /orders"),
  ("T", "mature", "The gateway checks who's calling, applies rate limits, and routes each request to the right service.", ["c10"], "key, speedometer, signs"),
  ("T", "mature", "Too many requests too fast? The gateway answers with a 429.", ["c10"], "429 card"),
  ("B", "curious", "So which one do I need?", [], ""),
  ("T", "confident", "Often, | both. The gateway at the front door, and load balancers behind it, spreading traffic across each service's servers.", ["c24", "c8"], "combined diagram builds"),
  ("T", "confident", "Interview answer: a load balancer spreads traffic. A gateway | decides who gets in and where they go.", ["c8", "c10"], "Interview answer card"),
  ("T", "warm", "Speaking of who gets in, that's the next pair. And people mix these two up all the time.", [], "open loop"),
 ]),
 ("ch5", "Authentication vs Authorization", 70, [
  ("B", "curious", Q, [], "chapter card 5"),
  ("T", "mature", "Think of an airport. At passport control, they check who you are. That's authentication.", ["c11"], "passport scanner"),
  ("T", "mature", "Your boarding pass decides what you're allowed to do: which plane, which seat, whether the lounge door opens. That's authorization.", ["c12"], "gate, lounge door opens or stays locked; optional 3D: airport gate"),
  ("T", "mature", "On the web, you'll see this in two status codes.", [], ""),
  ("T", "mature", "A 401, Unauthorized, means the request lacks valid credentials. The server doesn't know who you are.", ["c25"], "401 card"),
  ("T", "warm", "Yes, it's named Unauthorized, but it really means unauthenticated. Interviewers love that one.", ["c25"], "stamp: Unauthorized = unauthenticated"),
  ("T", "mature", "A 403, Forbidden, means the server understood the request, and refuses it. Usually it knows who you are, and you're just not allowed.", ["c25"], "403 card"),
  ("B", "curious", "Wait. So once I'm logged in, I can do anything?", [], "myth card"),
  ("T", "mature", "Nope. Logging in proves who you are. It doesn't give you every permission.", ["c12"], "myth vs fact stamp"),
  ("B", "warm", "Ohh! 401 is the passport desk. 403 is the lounge door!", [], "lightbulb"),
  ("T", "mature", "You'll also hear two standards. OAuth 2.0 grants limited access. OpenID Connect adds identity on top of it.", ["c26"], ""),
  ("T", "confident", "Interview answer: authentication checks who you are. Authorization checks | what you're allowed to do.", ["c11", "c12"], "Interview answer card"),
  ("T", "warm", "Next up, the last pair: the one that decides whether your app feels fast.", [], "open loop"),
 ]),
 ("ch6", "Latency vs Throughput", 70, [
  ("B", "curious", Q, [], "chapter card 6"),
  ("T", "mature", "Picture a highway. Latency is how long one car takes to make the trip.", ["c13"], "3D: highway with cars; stopwatch"),
  ("T", "mature", "Throughput is how many cars get through per hour.", ["c13"], "cars-per-hour meter"),
  ("T", "confident", "Add more lanes, and more cars get through. But each trip | isn't any shorter.", [], "lanes added"),
  ("B", "curious", "So more lanes won't make my app feel faster?", [], ""),
  ("T", "mature", "Not for one user. If every request is slow, fix the trip itself. So ask: slow for one request, or slow because too many arrive at once?", ["c13"], "pause and think card"),
  ("T", "mature", "Example numbers for an API: 120 milliseconds per request is latency. 2,000 requests per second is throughput.", ["c13"], "labelled: example numbers"),
  ("B", "curious", "And what's p99?", [], "comment bubble (illustrative)"),
  ("T", "mature", "Averages hide slow requests. p99 means 99 out of 100 requests are faster than this. It's the slow tail your users actually feel.", ["c27"], "p99 bar"),
  ("T", "mature", "One trade-off to remember: batching. Grouping work into fewer requests helps throughput, but each item may wait a little longer.", ["c28"], "batching truck"),
  ("T", "confident", "Interview answer: latency is time per request. Throughput is | requests per second.", ["c13"], "Interview answer card"),
  ("T", "warm", "Next, let's put all six together, with a quick quiz.", [], "cheat sheet slides in"),
 ]),
 ("recap", "Recap and quiz", 45, [
  ("T", "mature", "Let's lock it in.", [], "cheat sheet builds"),
  ("T", "mature", "VMs virtualize hardware; containers share the kernel. Docker builds; Kubernetes runs at scale. Bigger server or more servers.", ["c14", "c3", "c4", "c6"], "grid row 1-3"),
  ("T", "mature", "Load balancers spread traffic; gateways guard the door. Who you are, then what you may do. Trip time and cars per hour.", ["c8", "c10", "c11", "c12", "c13"], "grid row 4-6"),
  ("T", "warm", "Quick quiz. Your app gets slow at peak hours. Which two ideas do you check first? Pause and think.", [], "pause and think card"),
  ("B", "confident", "Latency and throughput!", [], "Byte raises hand"),
  ("T", "confident", "Right. If it's only slow at peak, you've probably hit a throughput limit. Find the bottleneck. If it's your app servers, scale | horizontally: add more.", ["c13", "c6"], "answer card"),
  ("T", "warm", "But before we wrap up, Byte has one last thing to say.", [], "Byte steps in"),
 ]),
 ("outro", "Outro", 20, [
  ("B", "warm", "Okay... I'm ready for that interview.", [], ""),
  ("T", "warm", "Comment which pair confused you most, and I'll make the next video on it.", [], "end-screen safe"),
  ("T", "warm", "If you want tech to make sense to you, | Like. | Share. | And subscribe to Tech with Laiba.", [], "end-screen safe"),
  ("B", "warm", "And wish me luck!", [], "thumbs-up"),
 ]),
]

# production pronunciation (added to tts.PRONUNCIATION, which already has API -> "eh P I", VM, Laiba -> "Lye-bah");
# owner's list 2026-12-12. Applied with tts.spoken(text, PRON) before synthesis only; never shown.
PRON = {"VMs": "V Ms", "p99": "P ninety-nine", "429": "four twenty-nine", "401": "four oh one", "403": "four oh three",
        "OAuth": "Oh-auth", "2.0": "two point oh", "containerd": "container-dee",
        "99": "ninety-nine", "100": "one hundred", "120": "one hundred twenty", "2,000": "two thousand"}
def tts_spoken(text):
    """What the voice is asked to say: tts.PRONUNCIATION plus this production's PRON."""
    from exposit import tts
    return tts.spoken(text, PRON)


END_PAUSE = 0.55    # the outro's "|" pauses follow the YouTube end-slide rule (0.55 s), not the emphasis pause

WPS = 2.6           # words per second, measured on the Chatterbox narration of wtd-devops-1 (2.94 incl. 0.12 s gaps),
                    # slowed for long-form (speaker changes, emphasis pauses)
EXTRA = {"cold": 4.0, "recap": 3.0}     # seconds with no voice: the montage, the quiz pause
CARD = 2.5                               # each chapter card + sting


def spoken(text):
    return text.replace("|", "").replace("  ", " ").strip()


def words(text):
    return len(spoken(text).split())


if __name__ == "__main__":
    tot_w = tot_s = 0
    for cid, title, target, ls in CHAPTERS:
        w = sum(words(l[2]) for l in ls)
        s = w / WPS + EXTRA.get(cid, 0) + (CARD if cid.startswith("ch") else 0)
        tot_w += w; tot_s += s
        print(f"{cid:6} {title:34} {w:4} words  ~{s:5.0f} s  (target {target} s)")
    print(f"total  {tot_w} words  ~{tot_s:.0f} s = {tot_s / 60:.1f} min")
