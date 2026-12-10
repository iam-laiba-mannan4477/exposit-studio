"""Answers this production's agent-bridge role tasks from the plan files (strategy.json, script.json, board.json),
one at a time, until the pipeline stops at a gate or a task is rejected. Prints each stage's state and, for a
rejected answer, the validation errors the studio appended. Usage: answer_bridge.py"""
import glob, json, sys, time
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import store

PID = (H / "pid.txt").read_text().strip()
FILES = {"researcher": "research.json", "creative_director": "strategy.json", "storyteller": "script.json", "visual_planner": "board.json"}
answered = {"t58b5ddeb98"}                    # a stale researcher task from 2026-12-09 (superseded by t15ffb34bd7)


def tasks():
    out = []
    for f in glob.glob(str(R / "data/bridge/tasks/*.json")):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        if d.get("production_id") == PID:
            out.append((Path(f).stem, d))
    return out


for _ in range(1800):                                # up to an hour
    st = {k: v["state"] for k, v in store.get_production(PID)["stages"].items()}
    if any(v in ("awaiting_approval", "needs_you", "failed") for v in st.values()):
        break
    for tid, d in tasks():
        if tid in answered:
            continue
        role = d.get("role")
        if role == "reviewer":                       # the independent review is not answered here
            print("REVIEWER TASK:", tid, flush=True)
            sys.exit(0)
        if role not in FILES:
            print("unknown role", role, tid)
            sys.exit(1)
        u = d.get("user")
        u = u if isinstance(u, str) else json.dumps(u)
        if "gate_failures" in u or "validation" in u.lower() and tid not in answered and any(r == role for r in []):
            pass
        if len([1 for t in answered if t.startswith(role + ":")]) >= 2:
            print("rejected twice for", role, "\n", u[-1500:])
            sys.exit(1)
        Path(d["result_path"]).write_text((H / FILES[role]).read_text(encoding="utf-8"), encoding="utf-8")
        answered.add(tid)
        answered.add(f"{role}:{tid}")
        print("answered", role, tid, flush=True)
    time.sleep(2)
p = store.get_production(PID)
print({k: (v["state"], v.get("error", "")[:200]) for k, v in p["stages"].items()})
for tid, d in tasks():
    u = d.get("user")
    print("open task:", tid, d.get("role"), (u if isinstance(u, str) else json.dumps(u))[-1200:])
