"""The post texts for both exports (proofread 2026-12-11), stored in the brief: export writes caption-instagram.txt and
youtube.txt from them. Wording follows the narration. No emojis. Usage: post_texts.py  (PUTs them to the studio)."""
import json, urllib.request
from pathlib import Path
H = Path(__file__).parent
PAIRS = """1. Container vs virtual machine: a virtual machine runs a full operating system with its own kernel; a container shares the host's kernel, so it's lighter and starts in seconds.
2. Docker vs Kubernetes: Docker builds and runs containers; Kubernetes runs them across many machines, scheduling, scaling and restarting them when they fail.
3. Vertical vs horizontal scaling: more CPU and memory for one server vs more servers (usually behind a load balancer).
4. Load balancer vs API gateway: one spreads traffic across servers; the other is the front door for your APIs (authentication, rate limits, routing).
5. Authentication vs authorization: who you are vs what you're allowed to do.
6. Latency vs throughput: how long one request takes vs how many requests you handle per second."""
SOURCES = "Sources: official documentation from Docker, Kubernetes, Microsoft, AWS, OWASP and the IETF, plus Google's SRE book."
DISC = ["Simplified for a short explainer; the sources have the detail.",
        "Product names belong to their owners. Not affiliated with or endorsed by them."]
T = {
    "cover_headline": "What's the difference?",
    "caption_instagram": "This is X. This is Y. What's the difference?\nSix pairs developers mix up, one line each:\n\n" + PAIRS +
                         "\n\nSave this for your next interview. Which pair should I explain next?\n\n" + SOURCES + "\n" + "\n".join(DISC),
    "youtube_title": "What's the difference? 6 DevOps pairs, one line each",
    "youtube_description": "Six pairs developers mix up, one line each. DevOps edition #1.\n\n" + PAIRS +
                           "\n\nWhich pair should I explain next? Tell me in the comments.",
    "disclaimers": DISC,
    "hashtags": ["DevOps", "SystemDesign", "Kubernetes", "Docker", "TechInterview"],
}
assert len(T["youtube_title"]) < 70
pid = (H / "pid.txt").read_text().strip()
req = urllib.request.Request(f"http://127.0.0.1:8600/api/productions/{pid}/brief", json.dumps(T).encode(), {"Content-Type": "application/json"}, method="PUT")
print(urllib.request.urlopen(req).status)
b = json.loads((H / "brief.json").read_text(encoding="utf-8")); b.update(T)
(H / "brief.json").write_text(json.dumps(b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
