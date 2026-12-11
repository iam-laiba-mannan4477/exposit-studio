"""Known-script forced alignment worker (pro upgrade 8). Runs in .venv-tts (torch / torchaudio 2.6, CPU).

Input: a JSON file [{"wav": path, "words": [str, ...], "spans": [[s, e], ...] or null}]; "spans" are the sentence
windows (seconds) to align each group of words in (None = the whole file, one group). Output (stdout): JSON
[{"words": [{"s", "e", "score"}]}] in the same order.

Method (as WhisperX and stable-ts do it): wav2vec2 ASR base 960h (MIT weights, torchaudio WAV2VEC2_ASR_BASE_960H)
gives per-frame character log-probabilities (20 ms frames); torchaudio.functional.forced_align finds the best path
that spells OUR script's characters in order (CTC Viterbi), so no word can be misheard or skipped. A word starts at
its first character's first frame and ends at its last character's last frame.
"""
import json, re, sys
import torch, torchaudio

NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
       "8": "eight", "9": "nine"}


def spell(w: str) -> str:
    w = w.replace("’", "'").replace("-", " ")
    if re.fullmatch(r"\d+", w.strip(".,!?;:\"'")):
        w = " ".join(NUM[d] for d in w.strip(".,!?;:\"'"))
    return re.sub(r"[^A-Z' ]", "", w.upper()).strip()


def main():
    jobs = json.load(open(sys.argv[1], encoding="utf-8"))
    torch.set_num_threads(max(1, (torch.get_num_threads() or 4) - 1))
    b = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    model = b.get_model().eval()
    labels = b.get_labels()                                  # ('-', '|', 'E', 'T', ...): '-' is the CTC blank
    ix = {c: i for i, c in enumerate(labels)}
    out = []
    for j in jobs:
        wav, sr = torchaudio.load(j["wav"])
        wav = wav.mean(0, keepdim=True)
        if sr != b.sample_rate:
            wav = torchaudio.functional.resample(wav, sr, b.sample_rate)
        words = j["words"]
        spans = j.get("spans") or [[0.0, wav.shape[1] / b.sample_rate, 0, len(words)]]
        res = [None] * len(words)
        for s0, s1, w0, w1 in spans:
            a, z = int(max(0.0, s0) * b.sample_rate), int(s1 * b.sample_rate)
            seg = wav[:, a:z]
            if seg.shape[1] < 800:
                continue
            with torch.inference_mode():
                em, _ = model(seg)
                em = torch.log_softmax(em, dim=-1)
            frame = seg.shape[1] / em.shape[1] / b.sample_rate
            toks, owner = [], []
            for k in range(w0, w1):
                sp = spell(words[k])
                for part_i, part in enumerate(sp.split()):
                    if toks or part_i:
                        toks.append(ix["|"]); owner.append(None)
                    for ch in part:
                        if ch in ix:
                            toks.append(ix[ch]); owner.append(k)
            if not toks or len(toks) > em.shape[1]:
                continue
            ali, sc = torchaudio.functional.forced_align(em, torch.tensor([toks], dtype=torch.int32), blank=0)
            ali, sc = ali[0].tolist(), sc[0].exp().tolist()
            # walk the path: each non-blank run after a change is the next token
            ti, prev = -1, 0
            first, last, prob = {}, {}, {}
            for f, lab in enumerate(ali):
                if lab != 0 and (lab != prev or f == 0):
                    ti += 1
                if lab != 0 and 0 <= ti < len(owner) and owner[ti] is not None:
                    k = owner[ti]
                    first.setdefault(k, f); last[k] = f
                    prob.setdefault(k, []).append(sc[f])
                prev = lab
            for k in first:
                res[k] = {"s": round(s0 + first[k] * frame, 3), "e": round(s0 + (last[k] + 1) * frame, 3),
                          "score": round(sum(prob[k]) / len(prob[k]), 3)}
        out.append({"words": res})
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
