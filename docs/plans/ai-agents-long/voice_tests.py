"""G1 voice tests: 3 lines, 3 Chatterbox takes each on the Shorts narrator (ref_voice.wav); voice_takes.pick keeps the
best and saves the scores. Out: voice-tests/g1_<n>.wav (+ .takes.json). Run in the container from /app."""
import sys
from pathlib import Path
P = Path(__file__).parent
R = P.parents[2]
sys.path.insert(0, str(R)); sys.path.insert(0, str(P))
from exposit import voice_takes as VT
import lines as LL

OUT = P / "voice-tests"
REF = str(R / "docs" / "plans" / "voice-samples" / "ref_voice.wav")
TESTS = [("confident", "That's not just an AI problem. It's an engineering problem.", dict(exaggeration=0.6, cfg_weight=0.4, temperature=0.8)),
         ("curious", "So why not just give it all your documents?", dict(exaggeration=0.7, cfg_weight=0.35, temperature=0.8)),
         ("mature", "Postgres holds orders and sessions. A cache like Redis keeps popular items close.", dict(exaggeration=0.4, cfg_weight=0.5, temperature=0.7))]

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    jobs = [dict(text=LL.tts_spoken(t), out=str(OUT / f"g1_{n}_{e}.wav"), ref=REF, **pr) for n, (e, t, pr) in enumerate(TESTS, 1)]
    takes = VT.make_takes(jobs, 3, OUT / "takes")
    for j, (e, t, _) in zip(jobs, TESTS):
        best = VT.pick(takes[j["out"]], t, e, out=Path(j["out"]), spoken=j["text"])
        print(f"{Path(j['out']).name}: score {best['score']:.2f} ok={best['ok']} rise={best.get('rise_st')} heard: {best['heard']}")
