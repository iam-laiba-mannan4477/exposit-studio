"""Pro upgrade 8: is the known-script CTC aligner clearly better than faster-whisper? Two ground truths:

A. 20 spliced lines: each word synthesised alone (Kokoro am_michael), trimmed, joined with random 20-100 ms gaps,
   so every word's true start is known to the sample (the first sample above -40 dBFS in its chunk).
B. Real Chatterbox narration (wtd-devops-1, 13 scenes): the first word of each sentence follows a pause, so its true
   start is the energy onset (first 5 ms frame above -40 dBFS after the sentence's start - 0.05 s).

Error = measured start - true start (s). Reports mean |error|, median, 90th percentile, share within 50 ms and
within 100 ms (the land-time rule's window is -0.10..+0.05 s). Writes docs/research/aligner-bench.md.
Usage: python docs/research/aligner_bench.py   (one heavy step at a time: whisper, then wav2vec2)"""
import json, random, sys, tempfile
from pathlib import Path
import numpy as np, soundfile as sf
R = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(R))
from exposit import tts, align, align_ctc

SR = tts.SR
LINES = [
    "A virtual machine runs a full operating system.", "A container shares the host's kernel.",
    "Containers start in seconds.", "Kubernetes keeps the desired state.", "Vertical scaling adds more memory.",
    "Horizontal scaling adds more servers.", "A load balancer spreads the traffic.", "Authentication checks who you are.",
    "Authorization checks what you can do.", "The database keeps one source of truth.", "Latency is how long one request takes.",
    "Throughput is how many requests finish per second.", "A read replica takes the read traffic.",
    "Stateless services scale out easily.", "The token expires after one hour.", "Every pod gets its own address.",
    "The cache answers before the database.", "A rolling update replaces pods one by one.",
    "Monitoring tells you something broke.", "Observability tells you why it broke.",
]


def onset(a, i0, thr_db=-40.0, hop=120):
    for i in range(max(0, i0), len(a) - hop, hop):
        if 20 * np.log10(np.sqrt(np.mean(a[i:i + hop] ** 2)) + 1e-9) > thr_db:
            return i / SR
    return None


def spliced(d: Path):
    rng = random.Random(7)
    items = []
    for li, line in enumerate(LINES):
        ws = line.split()
        chunks, truth, t = [np.zeros(int(0.25 * SR), np.float32)], [], 0.25
        for w in ws:
            a = tts._trim(tts.synth_sentence(w.strip(".,"), "am_michael", 1.0))
            truth.append(t + (onset(a, 0) or 0.0))
            chunks.append(a); t += len(a) / SR
            g = rng.uniform(0.02, 0.10)
            chunks.append(np.zeros(int(g * SR), np.float32)); t += g
        audio = np.concatenate(chunks + [np.zeros(int(0.25 * SR), np.float32)])
        wav = d / f"line{li}.wav"
        sf.write(str(wav), audio, SR)
        dur = len(audio) / SR
        timing = {"duration": dur, "sentences": [{"text": line, "s": 0.0, "e": dur}],
                  "words": [{"w": w, "s": 0.0, "e": 0.1, "si": 0} for w in ws]}
        items.append((wav, timing, list(range(len(ws))), truth))
    return items


def real():
    items = []
    A = R / "docs" / "plans" / "wtd-devops-1" / "audio"
    for tj in sorted(A.glob("s*.timing.json")):
        wav = tj.with_name(tj.name.replace(".timing.json", ".wav"))
        if not wav.exists():
            continue
        t = json.loads(tj.read_text())
        a, _ = sf.read(str(wav), dtype="float32")
        a = a if a.ndim == 1 else a.mean(axis=1)
        idx, truth = [], []
        for si, sen in enumerate(t["sentences"]):
            first = next((i for i, w in enumerate(t["words"]) if w.get("si", 0) == si), None)
            o = onset(a, int((sen["s"] - 0.05) * SR))
            if first is not None and o is not None and o < sen["e"]:
                idx.append(first); truth.append(o)
        words = [dict(w, s=0.0, e=0.1) for w in t["words"]]       # the aligners must not see the old answer
        items.append((wav, dict(t, words=words), idx, truth))
    return items


def stats(errs):
    e = np.array(errs)
    a = np.abs(e)
    return dict(n=len(e), mean_abs_ms=round(1000 * a.mean(), 1), median_ms=round(1000 * float(np.median(e)), 1),
                p90_abs_ms=round(1000 * np.percentile(a, 90), 1), within_50=round(float((a <= 0.05).mean()), 3),
                within_100=round(float((a <= 0.10).mean()), 3), worst_ms=round(1000 * a.max(), 1))


def run():
    with tempfile.TemporaryDirectory() as d:
        sets = {"A. spliced (every word)": spliced(Path(d)), "B. real narration (sentence-first words)": real()}
        rows = {}
        for name, items in sets.items():
            fw = [align.measure(str(w), t) for w, t, _, _ in items]
            ctc = align_ctc.measure_many([(w, t) for w, t, _, _ in items])
            for eng, res in (("faster-whisper base.en", fw), ("wav2vec2 CTC (known script)", ctc)):
                errs = []
                for (w, t, idx, truth), r in zip(items, res):
                    for i, tr in zip(idx, truth):
                        errs.append(r["words"][i]["s"] - tr)
                rows[(name, eng)] = stats(errs)
    md = ["# Aligner benchmark (pro upgrade 8)", "", "Error = measured word start - true start. Built by "
          "`docs/research/aligner_bench.py`.", "",
          "| Set | Engine | n | mean abs (ms) | median (ms) | p90 abs (ms) | within 50 ms | within 100 ms | worst (ms) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for (s, e), r in rows.items():
        md.append(f"| {s} | {e} | {r['n']} | {r['mean_abs_ms']} | {r['median_ms']} | {r['p90_abs_ms']} | "
                  f"{r['within_50']:.0%} | {r['within_100']:.0%} | {r['worst_ms']} |")
    out = R / "docs" / "research" / "aligner-bench.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return rows


if __name__ == "__main__":
    run()
