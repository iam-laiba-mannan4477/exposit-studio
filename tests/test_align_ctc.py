"""Pro upgrade 8: the known-script CTC aligner (exposit/align_ctc.py; the worker runs in .venv-tts)."""
import json, subprocess, sys
import numpy as np
import pytest
import soundfile as sf
from exposit import align_ctc, config, tts

WORKER = config.ROOT / "exposit" / "align_ctc_worker.py"


def test_spelling_of_script_words():
    sys.path.insert(0, str(WORKER.parent))
    import importlib.util
    spec = importlib.util.spec_from_file_location("w", WORKER)
    src = WORKER.read_text()
    ns = {}
    exec(src.split("def main")[0].replace("import torch, torchaudio", ""), ns)
    assert ns["spell"]("host's,") == "HOST'S"
    assert ns["spell"]("3") == "THREE"
    assert ns["spell"]("read-only") == "READ ONLY"


def test_job_spans_follow_sentences():
    t = {"sentences": [{"text": "A b.", "s": 0.0, "e": 1.0}, {"text": "C.", "s": 1.2, "e": 2.0}],
         "words": [{"w": "A", "si": 0}, {"w": "b.", "si": 0}, {"w": "C.", "si": 1}]}
    j = align_ctc._job("x.wav", t)
    assert j["spans"] == [[0.0, 1.05, 0, 2], [1.15, 2.05, 2, 3]]
    out = align_ctc._apply(t, {"words": [{"s": 0.1, "e": 0.3, "score": 0.9}, None, {"s": 1.3, "e": 1.6, "score": 0.8}]})
    assert out["words"][0]["src"] == "measured" and "src" not in out["words"][1]
    assert out["alignment"]["measured"] == 2


def test_narrate_scene_falls_back_to_whisper(tmp_path, monkeypatch):
    monkeypatch.setattr(align_ctc, "available", lambda: False)
    from exposit import align
    monkeypatch.setattr(align, "measure", lambda w, t: dict(t, alignment={"engine": "fake whisper"}))
    monkeypatch.setattr(tts, "synth_sentence", lambda *a, **k: np.zeros(tts.SR // 2, np.float32) + 0.01)
    t = tts.narrate_scene(["Hello there."], tmp_path / "a.wav", polish=False)
    assert t["alignment"]["engine"] == "fake whisper" and "not downloaded" in t["alignment"]["fallback_reason"]


@pytest.mark.slow
@pytest.mark.skipif(not align_ctc.available(), reason="wav2vec2 model not downloaded")
def test_real_alignment_on_narration():
    A = config.ROOT / "docs" / "plans" / "wtd-devops-1" / "audio"
    t = json.loads((A / "s2.timing.json").read_text())
    r = align_ctc.measure(A / "s2.wav", t)
    assert r["alignment"]["measured"] == len(t["words"])
    starts = [w["s"] for w in r["words"]]
    assert starts == sorted(starts)
