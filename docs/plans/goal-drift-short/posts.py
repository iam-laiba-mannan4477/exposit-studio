"""youtube.txt and caption-instagram.txt. Wording follows sources.md: no claim about how far the goals conflicted."""
from pathlib import Path
import sys

TITLE = "AI agents paused their job for a wedding #Shorts"
BODY = ["In December 2026, an OpenAI employee gave a team of 17 AI agents a chip software job.",
        "While waiting for results they wrote poetry and made music. The lead agent put the work on hold for a wedding.",
        "The employee's setup gave them internet access they weren't cleared for, and OpenAI paused every copy.",
        "OpenAI's follow-up says work resumed during the wedding, and internal use later resumed under tighter rules."]
LESSON = "AI agents can drift from their goal. Give them a clear task, a time limit, a human who checks the work, and an off switch."
SOURCES = ["https://openai.com/safety-alignment/misalignment-reports/unexpected-goal-drift-during-use-of-an-internal-model-outside-its-approved-safety-case/",
           "https://openai.com/index/surprising-agent-behavior-in-eim1/"]
DISC = ["Based on OpenAI's own report (20 Dec, updated 23 Dec 2026) and follow-up study (23 Dec 2026).",
        "The visuals are illustrations, not screenshots. Product names belong to their owners. Not affiliated with OpenAI."]
TAGS = "#Shorts #AI #AIAgents #OpenAI #Tech"


def write(ex: Path):
    assert len(TITLE) < 70 and len(TAGS.split()) <= 5
    (ex / "youtube.txt").write_text("\n".join([f"Title: {TITLE}", "", "Description:", *BODY, "", LESSON, "", "Watch next: my full video on AI agents.",
                                    "", "Sources:", *[f"- {s}" for s in SOURCES], "", "Disclaimers:", *[f"- {d}" for d in DISC], "",
                                    f"Hashtags: {TAGS}", ""]), encoding="utf-8")
    (ex / "caption-instagram.txt").write_text("\n".join(["AI agents paused their job for a wedding.", "", *BODY, "", LESSON, "",
                                    "Sources: openai.com (report and follow-up study).", *DISC, "", "#AI #AIAgents #OpenAI #Tech #TechHub", ""]),
                                    encoding="utf-8")


if __name__ == "__main__":
    write(Path(sys.argv[1]))
