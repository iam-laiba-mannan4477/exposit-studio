"""Writes script.json (the approved script, 9 lines) and narrates it locally with Kokoro (am_michael, speed 1.1) into
audio/<sid>.wav + .timing.json, exactly as the studio does. Usage: .venv\\Scripts\\python.exe docs\\plans\\superintelligence\\narrate.py"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import tts

S = lambda text, *claims: {"text": text, "claims": list(claims)}
LINES = [
 ("s1", "The post", [S("On November 22nd, Elon Musk posted: 'Unequivocal superintelligence has arrived. Welcome to the Singularity.'", "c1"),
                     S("So what made him say it?", "c1")]),
 ("s2", "The trigger", [S("Two days earlier, an Anthropic mathematician announced a proof of the Riemann hypothesis, found with Claude.", "c2"),
                        S("A 167-year-old problem.", "c7")]),
 ("s3", "17 million lines", [S("It's not a normal paper: seventeen million lines of Lean, where a computer checks every step.", "c2")]),
 ("s4", "Certified", [S("The next day, the Lean and Mathlib teams certified it.", "c3"),
                      S("Human review continues, and the prize isn't awarded yet.", "c5")]),
 ("s5", "Pushback", [S("That's where Musk's claim comes from.", "c1"),
                     S("But Yann LeCun replied: we have superintelligence, and still no level-five self-driving.", "c6")]),
 ("s6", "Both true", [S("Both can be true.", "c8"),
                      S("AI is now superhuman where a machine can check the answer, and still weak in the messy physical world.", "c8")]),
 ("s7", "Verification", [S("For engineers, the lesson is verification: value moves from writing the answer to proving it's right.", "c8")]),
 ("s8", "Producer to verifier", [S("Superintelligence or not, your job is shifting from producing work to checking it.", "c8")]),
 ("s9", "Summary", [S("Here's the whole story in one picture.", "c8"), S("Save it.", "c8")]),
]

if __name__ == "__main__":
    script = {"scenes": [{"id": i, "title": t, "sentences": s, "terms": []} for i, t, s in LINES]}
    (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
    A = H / "audio"
    A.mkdir(exist_ok=True)
    total = 0.0
    for sid, _, sents in LINES:
        info = tts.narrate_scene([x["text"] for x in sents], A / f"{sid}.wav", "am_michael", 1.1)
        total += info.get("duration", 0)
        print(sid, round(info.get("duration", 0), 2), "s")
    tts.unload()
    print("narration total", round(total, 2), "s")
