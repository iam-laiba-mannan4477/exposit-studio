"""Demo 6: code blocks. BEFORE: the Deployment YAML as a static image, then a hard cut to the new version.
AFTER: typed in (with caret), line focus on "replicas", then a diff morph to the scaled, rolling-update version."""
import sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H.parents[2])); sys.path.insert(0, str(H))
from exposit.render import codeblock as CB
import demo_tools as D

V1 = """apiVersion: apps/v1
kind: Deployment
spec:
  replicas: 1
  template:
    spec:
      containers:
        - image: web:1.0"""
V2 = """apiVersion: apps/v1
kind: Deployment
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
  template:
    spec:
      containers:
        - image: web:1.1"""
A, B = CB.Code(V1, "yaml", 90, 70, size=26), CB.Code(V2, "yaml", 90, 70, size=26)
M = CB.match(A, B)
TYPE_END = CB.typing_done(A, 0.3, 45)


def before(c, t):
    CB.draw(c, A if t < 5.5 else B)


def after(c, t):
    if t < 5.5:
        CB.draw(c, A, t, t0=0.3, cps=45, focus={4} if t > TYPE_END + 0.5 else None,
                focus_k=(t - TYPE_END - 0.5) / 0.4)
    else:
        CB.draw_morph(c, A, B, (t - 5.5) / 1.4, m=M)


D.frames_ab(before, after, 8.0, H / "06_code.mp4", "6. Code block: typing, focus, diff morph",
            ["Static YAML; hard cut to the new version"],
            ["Typed at 45 chars/s with a caret; focus on line 4;", "token diff morph: kept tokens move,", "removed fade out, new ones fade in"])
print(H / "06_code.mp4")
