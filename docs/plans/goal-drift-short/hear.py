"""wav2vec2 checks (no language model). Run with config.tts_python(). Input: a JSON list; output (stdout): a JSON list.
  item = wav path            -> free decode string: what the letters sound like;
  item = {"wav", "words"}    -> one [extra, best wrong reading, missing] per "AI" in words: how much better the audio
                                fits an extra or wrong letter sound (extra) or a dropped letter (missing) than a clean
                                "A I" (CTC log-likelihood of the whole line with only that "AI" changed). Measured on
                                2026-12-31 takes, extra: clean -7.5 or lower, doubled or "II" -1.4 to +10 ("II agents"
                                in the final video -0.5). missing: correct takes reach -3.3."""
import json, re, sys
import soundfile as sf
import torch, torchaudio

b = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
model, labels = b.get_model().eval(), b.get_labels()
torch.set_num_threads(max(1, (torch.get_num_threads() or 4) - 1))
ix = {c: i for i, c in enumerate(labels)}
GOOD = ("A I", "AY EYE", "AYE EYE", "A EYE", "AI")
BAD = ("A I I", "A EYE EYE", "A AYE EYE", "A A I", "I A I", "A I HI", "I I", "EYE EYE", "AY AY")
SHORT = ("A", "I")


def fit(em, words):
    t = torch.tensor([ix[c] for c in re.sub(r"[^A-Z'|]", "", " ".join(words).upper().replace(" ", "|"))])
    return -torch.nn.functional.ctc_loss(em[:, None], t[None], torch.tensor([len(em)]), torch.tensor([len(t)]),
                                         blank=0, reduction="sum").item()


def doubled(em, words):
    res = []
    for k in (i for i, w in enumerate(words) if w == "AI"):
        f = {v: fit(em, [v if i == k else "A I" if w == "AI" else w for i, w in enumerate(words)]) for v in GOOD + BAD + SHORT}
        bad = max(BAD, key=f.get)
        best = max(f[v] for v in GOOD)
        res.append([round(f[bad] - best, 2), bad, round(max(f[v] for v in SHORT) - best, 2)])
    return res


out = []
for item in json.load(open(sys.argv[1], encoding="utf-8")):
    path = item["wav"] if isinstance(item, dict) else item
    a, sr = sf.read(path, dtype="float32", always_2d=True)
    w = torchaudio.functional.resample(torch.from_numpy(a.mean(1)), sr, b.sample_rate)
    with torch.inference_mode():
        em, _ = model(w[None])
    if isinstance(item, dict):
        out.append(doubled(torch.log_softmax(em[0], -1), item["words"]))
        continue
    ids = torch.unique_consecutive(em[0].argmax(-1)).tolist()
    out.append("".join(labels[i] for i in ids if i).replace("|", " ").strip())
sys.stdout.write(json.dumps(out))
