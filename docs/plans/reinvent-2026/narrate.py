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

# Approved text measured 80.32 s (over the 66 s limit); trimmed version below, approved 2026-12-03 with three tweaks (L3, L6, L7).
LINES_APPROVED = LINES
LINES = [
 ("s1", "Hook", ["AWS says AI agents now drive most internet traffic.", "So re:Invent rebuilt the cloud around them."]),
 ("s2", "Model", ["First, the model.", "Amazon Ergo: open weights, 1.1 trillion parameters, one dollar per million input tokens."]),
 ("s3", "Control", ["Second, control.", "IAM, in preview, gives each agent an identity.", "Greenlight enforces rules agents can't bypass.", "Bedrock Gateway caps spending."]),
 ("s4", "Security", ["Third, security.", "Continuum finds, validates and fixes risks on its own."]),
 ("s5", "Data", ["Fourth, data.", "DuckDB's creators joined AWS, and Athena runs up to twice as fast.", "Aurora branches a production database in about a minute."]),
 ("s6", "Compute", ["Fifth, compute.", "New Trainium, Graviton and Nitro, plus a reported two million more Nvidia GPUs."]),
 ("s7", "Partners", ["And partners: OpenAI's GPT-6 Cyber for security teams, and Claude running on-premises."]),
 ("s8", "Pattern", ["The pattern: AWS isn't betting that models will behave.", "It's building the guardrails around them."]),
 ("s9", "Summary", ["Here's all of re:Invent on one page.", "Save it."]),
]

if __name__ == "__main__":
    script = {"scenes": [{"id": i, "title": t, "sentences": [{"text": x, "claims": []} for x in s], "terms": []} for i, t, s in LINES]}
    (H / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=1), encoding="utf-8")
    A = H / "audio"; A.mkdir(exist_ok=True)
    total = 0.0
    for sid, _, sents in LINES:
        d = tts.narrate_scene(sents, A / f"{sid}.wav", "am_michael", 1.1).get("duration", 0)
        total += d; print(sid, round(d, 2), "s", flush=True)
    tts.unload()
    print("narration total", round(total, 2), "s")
