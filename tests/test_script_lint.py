"""Pro upgrade 9: the script linter gate (exposit/script_lint.py)."""
from exposit import script_lint as SL

GOOD = [
    {"text": "What's the difference between a VM and a container?", "note": "split screen"},
    {"text": "By the end, you'll know which one to pick."},
    {"text": "A container is a process that shares the host's kernel.", "kind": "payoff"},
    {"text": "That's why it starts in seconds.", "note": "timer"},
    {"text": "But what happens when you need a different OS?", "chapter": 1},
    {"text": "Please subscribe if this helped you.", "kind": "cta"},
]


def rules(r, kind="errors"):
    return {x["rule"] for x in r[kind]}


def test_good_script_passes():
    r = SL.lint(GOOD, {"container": "process"}, long_form=False)
    assert r["ok"], r["errors"]


def test_late_hook_and_no_promise_fail():
    lines = [{"text": "Today we are going to talk about many interesting topics in the cloud world."}] * 3 + GOOD[2:]
    r = SL.lint(lines, long_form=False)
    assert {"hook", "promise"} <= rules(r)


def test_jargon_before_definition_fails():
    lines = [GOOD[0], GOOD[1], {"text": "Kubernetes restarts it for you."}, {"text": "Kubernetes is an orchestrator."}]
    assert "jargon" in rules(SL.lint(lines, {"Kubernetes": "orchestrator"}, long_form=False))


def test_early_cta_fails():
    lines = [GOOD[0], {"text": "Subscribe now, by the end you'll know."}] + GOOD[2:5]
    assert "cta" in rules(SL.lint(lines, long_form=False))


def test_warnings_passive_long_grade_and_you():
    lines = [GOOD[0], GOOD[1],
             {"text": "The request is processed by the load balancer before it is forwarded."},
             {"text": " ".join(["word"] * 24) + "."},
             {"text": "Heterogeneous infrastructure orchestration necessitates comprehensive observability instrumentation."}]
    w = rules(SL.lint(lines, long_form=False), "warnings")
    assert {"passive", "long", "grade"} <= w


def test_interrupt_gap_in_long_form():
    lines = [{"text": "What is it? By the end you'll know.", "note": "x"}] + [{"text": " ".join(["talk"] * 26) + "."}] * 4
    assert "interrupts" in rules(SL.lint(lines), "warnings")


def test_open_loop_warning_and_report():
    lines = GOOD[:4] + [{"text": "That is the whole story.", "chapter": 1}, {"text": "Next one.", "chapter": 2}]
    r = SL.lint(lines, long_form=False)
    assert "open_loop" in rules(r, "warnings")
    assert "Script lint" in SL.report_md(r)


def test_story_hook_and_waivers_are_visible():
    lines = [{"text": "My interviewer asked me one question and I froze.", "kind": "hook"},
             {"text": "By the end, you'll know the answer."},
             {"text": "Latency, throughput, scaling.", "waive": {"jargon": "montage list: named, explained in chapter 6"}},
             {"text": "Latency is the time one request takes."}]
    r = SL.lint(lines, {"latency": ""}, long_form=False)
    assert r["ok"] and "hook" not in rules(r)
    assert r["waived"][0]["rule"] == "jargon" and "montage" in SL.report_md(r)
