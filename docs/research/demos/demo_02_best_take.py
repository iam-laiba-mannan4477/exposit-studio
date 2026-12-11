"""Demo 2: automatic best-take selection on the 15 real "What's the difference?" takes of wtd-devops-1.
BEFORE: the first take as generated. AFTER: the take voice_takes.pick() chooses (curious: needs a rise)."""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(H))
from exposit import voice_takes as VT
import demo_tools as D

CB = R / "docs" / "plans" / "wtd-devops-1" / "audio" / "cb"
takes = sorted(CB.glob("q_take*.wav")) + sorted(CB.glob("s1_2_take*.wav")) + sorted((CB / "orig").glob("s*_2.wav"))
best = VT.pick(takes, "What's the difference?", "curious", out=H / "02_best_take.wav")
scores = json.loads((H / "02_best_take.takes.json").read_text())["takes"]
for s in scores:
    print(f"{Path(s['wav']).parent.name}/{Path(s['wav']).name:18} score {s['score']:6.2f}  words {s['words']:.2f}  tail {s['tail']:.2f}  rise {s['rise_st']}  range {s['range_st']}  heard: {s['heard']}")
first = next(s for s in scores if s["wav"].endswith("q_take0.wav"))
D.audio_ab(takes[0], H / "02_best_take.wav", H / "02_best_take.mp4", "2. Automatic best-take selection",
           [f"First take as generated: {Path(first['wav']).name}", f"score {first['score']}, rise {first['rise_st']} st (falls)"],
           [f"Picked from {len(takes)} takes: {Path(best['wav']).name}", f"score {best['score']}, rise {best['rise_st']} st, range {best['range_st']} st",
            "scored on word errors, tail artefacts, clipping,", "gaps, length and (curious lines) the pitch rise"])
print(H / "02_best_take.mp4")
