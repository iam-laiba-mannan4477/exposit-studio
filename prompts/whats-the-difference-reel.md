Make a new production (via the API at http://127.0.0.1:8600):
"What's the difference? DevOps & system design, part 1".
9:16, both exports (Instagram Reel with the TechHub ending + YouTube Short with the Tech with Laiba ending).
Target 75-85 s of content.

STANDING RULES (all apply): the studio runs in MY terminal (never start or stop it; tell me when to restart);
commit and push after every change ("approved" / "pending review"); exports under 80 MB; gate approvals are
mine; the script goes to an INDEPENDENT reviewer session (give me the reviewer task ID and stop);
Blender shots: give me the render commands for MY terminal; no burned-in subtitles; senior-engineer accuracy,
friendly delivery; no emojis in captions.

0. FORMAT (the trending "This is X. This is Y. What's the difference?" style), but ORIGINAL
- Layout per pair:
  - top: two side-by-side panels, each with a bold label (X left, Y right) and an animated diagram;
  - middle: big kinetic text synced to the voice ("THIS IS X" -> "THIS IS Y" -> "WHAT'S THE DIFFERENCE?");
  - bottom: the presenter.
- PRESENTER: an ORIGINAL stick figure ("Stick"), drawn in code (skia vector), clean thick ink lines, with a
  round head and simple expressive eyes. Do NOT copy any existing creator's character, outfit or art style
  (no graduation gown).
  - Poses, with smooth tweening between them (no hard swaps):
    - point-left, point-right (while "This is X/Y");
    - think (hand on chin with a "?" popping in, on "What's the difference?");
    - explain (open palm toward the diagram);
    - "aha" (finger up with a small sparkle);
    - shrug;
    - thumbs-up (at the end).
  - Secondary motion: idle bob, blinks, a slight head tilt, the arms overshooting and settling, a squash on
    landing poses.
  - Stick can walk or hop between panels, and points EXACTLY at the element being explained (use anchor
    positions).
- No stock photos and no copyrighted images or logos (no Docker whale, no Kubernetes wheel, no AWS logos).
  Every visual is our own diagram or icon (Lucide, ISC licence).
- Template: new "paper-explainer". Warm off-white paper texture (procedural grain, a subtle crumple
  shading), ink-black lines, labels in a heavy rounded sans; accent red #E5484D for the left label and blue
  #2F6FEB for the right; yellow highlight #FFD43B on the key word in the kinetic text. Labels at least 30 px,
  safe zones for both platforms.

1. SCRIPT (voice am_michael, speed 1.1). Verify each technical statement against authoritative docs
   (kubernetes.io, docker docs, AWS/Azure/GCP architecture docs, RFC/OWASP for auth). Cite them in sources.md.
   Change the fewest words if needed and tell me.
 HOOK "This is a container. This is a virtual machine. What's the difference?"
 1 "A virtual machine runs a full operating system on virtual hardware. A container shares the host's kernel,
    so it's lighter and starts in seconds."
 2 "This is Docker. This is Kubernetes. Docker builds and runs containers. Kubernetes runs them across many
    machines: scheduling, scaling and restarting them when they fail."
 3 "This is vertical scaling. This is horizontal scaling. Vertical gives one server more CPU and memory.
    Horizontal adds more servers. Vertical hits a ceiling. Horizontal needs a load balancer."
 4 "This is a load balancer. This is an API gateway. A load balancer spreads traffic across servers.
    A gateway is the front door for your APIs: authentication, rate limits, and routing to the right service."
 5 "This is authentication. This is authorization. Authentication asks who you are. Authorization asks what
    you're allowed to do. Login first, permissions second."
 6 "This is latency. This is throughput. Latency is how long one request takes. Throughput is how many
    requests you handle per second. One is trip time, the other is cars per hour."
 CLOSE "Six differences interviewers love to ask. Save this, and tell me which pair to explain next."
Pronunciations: "Kubernetes" = "koo-ber-NET-eez", "API" = "A P I", "CPU" = "C P U", "VM" = "V M".
Play them back and list how each is spoken. Measure the length; if over 85 s, show me trimmed lines BEFORE
rendering.

2. VISUALS PER PAIR (the left/right panels animate on their own lines; then the explanation takes over the
   frame with Stick pointing)
 P1 Container vs VM (BLENDER hero shot 1):
   - A 3D layered stack with an orbiting camera (about 40 degrees).
   - Left stack: Hardware -> Hypervisor -> [Guest OS + App] x3.
   - Right stack: Hardware -> Host OS + Kernel -> Container runtime -> [App] x3.
   - On "shares the host's kernel", the guest-OS slabs dissolve and one shared kernel slab glows.
   - On "starts in seconds", a stopwatch race: the container finishes first.
   - Labels in skia.
 P2 Docker vs Kubernetes (BLENDER hero shot 2):
   - A single box (one machine) with containers popping in on "builds and runs".
   - The camera pulls back and orbits to reveal a cluster of 5 nodes; pods get scheduled onto nodes.
   - One pod turns red and fails, and Kubernetes restarts it on another node (a restart arc).
   - A replica counter goes 3 -> 5 on "scaling".
 P3 Vertical vs Horizontal (2D):
   - Left: one server grows taller as CPU and RAM bars fill, then bumps into a red "ceiling" line.
   - Right: identical servers multiply side by side, and a load balancer pops in front of them on its line.
 P4 Load balancer vs API gateway (2D):
   - Left: requests fan out evenly to 3 servers (round-robin dots).
   - Right: a gateway "front door" checks each request: a key icon (auth), a speedometer (rate limit), then
     routes by path (/users -> Users service, /orders -> Orders service).
   - One blocked request bounces off with a 429 tag.
 P5 Authentication vs Authorization (2D):
   - Left: an ID card scanned at the door ("Who are you?").
   - Right: inside, doors with permission badges ("What can you do?"): one opens and one stays locked.
   - A tiny timeline "Login -> Permissions".
 P6 Latency vs Throughput (2D):
   - A highway: one car's stopwatch shows latency (trip time).
   - A lane counter and a cars-per-hour meter show throughput.
   - Add a lane: throughput rises while trip time stays the same, which makes the point that they're
     different things.
 CLOSE: all 6 pairs fly in as a 2x3 "cheat sheet" grid (save-worthy, held about 2 s). Stick gives a
   thumbs-up. Then the end slides.

3. PRO EDITING (every pair)
- Rhythm, the same beat structure per pair so it feels like a series:
  label slam left -> label slam right -> Stick "think" -> a whoosh transition into the explanation ->
  the "aha" pose on the key line.
- Kinetic text: "THIS IS X" pops on the word, with the key word in a yellow highlight box (like a marker).
  Max 4 words on screen.
- A top progress HUD: "1/6 ... 6/6" chips that fill as pairs complete.
- Camera: a push-in when the explanation starts, a pull-back at the pair end. The Blender shots orbit.
  2.5D parallax in the 2D scenes. Speed ramps on fast moves.
- Transitions: a different one per pair:
  - paper-tear wipe;
  - page flip;
  - zoom-through into the panel;
  - whip pan;
  - ink-splat mask reveal;
  - match cut (P3's load balancer becomes P4's load balancer).
- Micro-motion: arrows draw in, dots flow along lines, icons bob slightly; nothing static for over 1 s.
- Sound (generated, at least 18 dB under the voice):
  - a pen-scribble when labels write in;
  - a pop for kinetic text;
  - a soft "hmm" whoosh on "What's the difference?";
  - a ding on the "aha" line;
  - a paper-tear for transitions.
  Music: a light, upbeat lo-fi bed (generated, "uplifting" mood but soft), at least 28 dB under the voice.
- Cover / thumbnail: "WHAT'S THE DIFFERENCE?" with Stick thinking, the two P1 labels (Container | VM), and the
  series tag "DevOps edition #1".

4. GATE
- Show me first:
  - a 4-second Stick test (all poses and tweening);
  - stills of every pair;
  - a 540x960 preview of the HOOK + P1 + P2;
  - the measured length;
  - the Blender commands.
- Commit and push, then WAIT for my OK.
- Then run to the independent reviewer task and give me its ID.
- After the review passes and I approve the storyboard: 1080p, both exports, all final checks, covers,
  captions (Instagram + YouTube with title, description, tags and #Shorts), commit and push.
