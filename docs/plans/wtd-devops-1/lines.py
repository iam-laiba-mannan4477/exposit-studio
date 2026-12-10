"""The owner's script (prompts/whats-the-difference-reel.md, 2026-12-08), split into one intro and one explanation
scene per pair, with claim ids (sources.md). Changed only where an official source did not support the wording:
  s6 "Horizontal needs a load balancer."  -> "Horizontal usually needs a load balancer."   (Azure WAF: only scaling out
      VMs "requires a separate load balancer"; other ways to spread work exist)
  s10 "Login first, permissions second."   -> "Usually, login first, permissions second."  (OWASP: "an unauthenticated user
      may be authorized to access certain public resources")
Everything else is as written.
2026-12-11, after the independent review (owner's wording): s2 "on virtual hardware" -> "with its own kernel";
s10 "Usually, login first, permissions second." -> "One checks identity. The other checks permissions.";
s12 -> "One is trip time. The other is how many cars get through."; s13 opening line -> "From containers to latency:
six differences worth knowing for your next interview." (c1; echoes the opening)."""
LINES_AS_WRITTEN = None  # identical to LINES except the two lines above

LINES = [
 ("s1", "P1 intro: container vs VM", [("This is a container.", ["c1"]), ("This is a virtual machine.", ["c1"]), ("What's the difference?", [])]),
 ("s2", "P1 explained", [("A virtual machine runs a full operating system, with its own kernel.", ["c1"]),
                          ("A container shares the host's kernel, so it's lighter and starts in seconds.", ["c1", "c2"])]),
 ("s3", "P2 intro: Docker vs Kubernetes", [("This is Docker.", ["c3"]), ("This is Kubernetes.", ["c4"]), ("What's the difference?", [])]),
 ("s4", "P2 explained", [("Docker builds and runs containers.", ["c3"]),
                          ("Kubernetes runs them across many machines: scheduling, scaling and restarting them when they fail.", ["c4", "c5"])]),
 ("s5", "P3 intro: vertical vs horizontal", [("This is vertical scaling.", ["c6"]), ("This is horizontal scaling.", ["c6"]), ("What's the difference?", [])]),
 ("s6", "P3 explained", [("Vertical gives one server more CPU and memory.", ["c6"]), ("Horizontal adds more servers.", ["c6"]),
                          ("Vertical hits a ceiling.", ["c7"]), ("Horizontal usually needs a load balancer.", ["c7"])]),
 ("s7", "P4 intro: load balancer vs API gateway", [("This is a load balancer.", ["c8"]), ("This is an API gateway.", ["c9"]), ("What's the difference?", [])]),
 ("s8", "P4 explained", [("A load balancer spreads traffic across servers.", ["c8"]),
                          ("A gateway is the front door for your APIs: authentication, rate limits, and routing to the right service.", ["c9", "c10"])]),
 ("s9", "P5 intro: authentication vs authorization", [("This is authentication.", ["c11"]), ("This is authorization.", ["c12"]), ("What's the difference?", [])]),
 ("s10", "P5 explained", [("Authentication asks who you are.", ["c11"]), ("Authorization asks what you're allowed to do.", ["c12"]),
                           ("One checks identity.", ["c11"]), ("The other checks permissions.", ["c12"])]),
 ("s11", "P6 intro: latency vs throughput", [("This is latency.", ["c13"]), ("This is throughput.", ["c13"]), ("What's the difference?", [])]),
 ("s12", "P6 explained", [("Latency is how long one request takes.", ["c13"]), ("Throughput is how many requests you handle per second.", ["c13"]),
                           ("One is trip time.", ["c13"]), ("The other is how many cars get through.", ["c13"])]),
 ("s13", "Close", [("From containers to latency: six differences worth knowing for your next interview.", ["c1"]), ("Save this, and tell me which pair to explain next.", [])]),
]
