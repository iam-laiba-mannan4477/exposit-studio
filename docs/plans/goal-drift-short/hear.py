"""Free wav2vec2 decode (no script, no language model): what the letters sound like. Run with config.tts_python().
Input: a JSON list of wav paths. Output (stdout): JSON list of decoded strings, in the same order."""
import json, sys
import soundfile as sf
import torch, torchaudio

b = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
model, labels = b.get_model().eval(), b.get_labels()
torch.set_num_threads(max(1, (torch.get_num_threads() or 4) - 1))
out = []
for path in json.load(open(sys.argv[1], encoding="utf-8")):
    a, sr = sf.read(path, dtype="float32", always_2d=True)
    w = torchaudio.functional.resample(torch.from_numpy(a.mean(1)), sr, b.sample_rate)
    with torch.inference_mode():
        em, _ = model(w[None])
    ids = torch.unique_consecutive(em[0].argmax(-1)).tolist()
    out.append("".join(labels[i] for i in ids if i).replace("|", " ").strip())
sys.stdout.write(json.dumps(out))
