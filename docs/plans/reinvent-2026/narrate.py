r"""Writes script.json (approved script, 9 lines; L1/L3/L4/L5 changed after the claim check) and narrates it with Kokoro
(am_michael, speed 1.1) into audio/<sid>.wav + .timing.json, as the studio does.
Usage: .venv\Scripts\python.exe docs\plans\reinvent-2026\narrate.py"""
import json, sys
from pathlib import Path
H = Path(__file__).parent
R = H.parents[2]
sys.path.insert(0, str(R))
from exposit import tts

LINES = [
 ("s1", "Hook", ["AWS says AI agents now drive most internet traffic.", "So re:Invent 2026 rebuilt the cloud around them.", "Here's everything that matters."]),
 ("s2", "Model", ["First, the model.", "Amazon Ergo: open weights, 1.1 trillion parameters, a million-token context, and one dollar per million input tokens."]),
 ("s3", "Control", ["Second, control.", "IAM, in preview, gives every agent its own identity.", "Greenlight enforces rules an agent can't bypass.", "And Bedrock Gateway caps the spending."]),
 ("s4", "Security", ["Third, security.", "Continuum finds, validates and fixes security risks on its own."]),
 ("s5", "Data", ["Fourth, data.", "DuckDB's creators joined AWS, and Athena, in preview, gets up to twice as fast.", "Aurora can now branch a production database in about a minute, so agents can experiment safely."]),
 ("s6", "Compute", ["Fifth, compute.", "New Trainium, Graviton and Nitro, plus two million more Nvidia GPUs over two years."]),
 ("s7", "Partners", ["And the partners: OpenAI's GPT-6 Cyber for security teams, and Claude running on-premises, inside customers' own data centers, for the first time."]),
 ("s8", "Pattern", ["The pattern is clear.", "AWS isn't betting that AI models will behave.", "It's building the guardrails around them."]),
 ("s9", "Summary", ["Here's all of re:Invent on one page.", "Save it."]),
]

# Approved text measured 80.32 s (over the 66 s limit); trimmed 2026-12-03; revised 2026-12-04 after the independent
# review (claim ids on every sentence; statuses spoken; L6 GPU figure confirmed on About Amazon, 26 Aug 2026).
LINES_APPROVED = LINES
LINES = [
 ("s1", "Hook", [("What actually happened in five days at AWS re:Invent?", ["c1"]), ("Here's the whole week in one minute.", ["c1"])]),
 ("s2", "Model", [("First, the model.", ["c2"]), ("Amazon Ergo: open weights, 1.1 trillion parameters, one dollar per million input tokens.", ["c2"])]),
 ("s3", "Control", [("Second, control, all in preview.", ["c3", "c4", "c5"]),
                    ("IAM gives each agent an identity.", ["c3"]), ("Greenlight enforces rules agents can't bypass, and Bedrock Gateway caps spending.", ["c4", "c5"])]),
 ("s4", "Security", [("Third, security.", ["c6"]), ("New Continuum capabilities, in preview, find and validate risks, and recommend next steps.", ["c6"])]),
 ("s5", "Data", [("Fourth, data.", ["c7", "c8"]), ("DuckDB's creators joined AWS.", ["c7"]),
                 ("In preview, Athena runs up to twice as fast as before, and Aurora can branch a production database for safe testing.", ["c7", "c8"])]),
 ("s6", "Compute", [("Fifth, compute.", ["c9"]), ("New Trainium for faster AI inference, in limited preview, plus new Graviton instances and Nitro cards.", ["c9"])]),
 ("s7", "Partners", [("And partners: OpenAI's cyber security models, and Claude running on-premises.", ["c10"])]),
 ("s8", "Pattern", [("Our take: AWS isn't betting that models will behave.", ["c13"]), ("It's building the guardrails around them.", ["c13"])]),
 ("s9", "Summary", [("Here's all of re:Invent on one page.", ["c1"]), ("Save it.", ["c1"])]),
]

if __name__ == "__main__":
    script = {"scenes": [{"id": i, "title": t, "sentences": [{"text": x, "claims": cl} for x, cl in s], "terms": []} for i, t, s in LINES]}
    (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
    A = H / "audio"; A.mkdir(exist_ok=True)
    total = 0.0
    for sid, _, sents in LINES:
        d = tts.narrate_scene([x for x, _ in sents], A / f"{sid}.wav", "am_michael", 1.1).get("duration", 0)
        total += d; print(sid, round(d, 2), "s", flush=True)
    tts.unload()
    print("narration total", round(total, 2), "s")
