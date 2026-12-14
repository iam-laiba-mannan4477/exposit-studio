#!/usr/bin/env bash
# Smoke test, inside the container:  docker compose exec studio bash scripts/docker-smoke.sh
# Health, Kokoro, Chatterbox (CPU), faster-whisper, Blender (1 frame), FFmpeg. Prints seconds and peak RAM of each step.
set -uo pipefail
cd /app || exit 1
PY="${EXPOSIT_PY:-python}"; TTS="${EXPOSIT_TTS_PY:-python}"
T="$(mktemp -d)"; FAIL=0
step() {  # step "name" cmd...
  local n="$1"; shift
  local s=$SECONDS
  /usr/bin/time -f "%M" -o "$T/mem" "$@" >"$T/out" 2>&1; local rc=$?
  local mb=$(( $(tail -1 "$T/mem" 2>/dev/null || echo 0) / 1024 ))
  if [ $rc = 0 ]; then echo "PASS  $n  $((SECONDS - s)) s  peak ${mb} MB"; else echo "FAIL  $n  rc=$rc"; tail -5 "$T/out"; FAIL=1; fi
}
step "health route" curl -fsS "http://127.0.0.1:${EXPOSIT_PORT:-8600}/api/health"
step "Kokoro: one short line" "$PY" -c "
from exposit import tts; a=tts.synth_sentence('Hello from the studio.','am_michael',1.0); assert len(a)>1000; print(len(a))"
cat > "$T/job.json" <<J
[{"text":"Hello from the studio.","out":"$T/c.wav","ref":"/app/docs/plans/voice-samples/ref_voice.wav","exaggeration":0.5,"cfg_weight":0.5,"temperature":0.7}]
J
step "Chatterbox: one short line (CPU)" "$TTS" /app/exposit/tts_chatterbox_worker.py "$T/job.json"
step "faster-whisper on that line" "$PY" -c "
from exposit import align; import soundfile as sf
a,sr=sf.read('$T/c.wav',dtype='float32'); print(align.recognise(a,'Hello from the studio.'))"
step "Blender: 1 frame 320x180 (EEVEE llvmpipe, else Cycles CPU)" "$PY" -c "
from exposit.render import blender3d as b; from pathlib import Path
import tempfile,logging
msgs=[]; d=b.render_shot({'shot':'test','frames':1,'palette':{'bg':'#101010','base':'#334455','accent':'#D97757','glow':'#FFD37A','rim':'#8899AA','text':'#FFFFFF'}},Path('$T/b'),320,180,30,msgs.append)
print(msgs); assert d is not None"
step "FFmpeg: 2 s test export" "${EXPOSIT_FFMPEG:-ffmpeg}" -y -loglevel error -threads 2 -f lavfi -i testsrc=duration=2:size=640x360:rate=30 -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "$T/t.mp4"
echo; if [ $FAIL = 0 ]; then echo "SMOKE TEST PASSED"; else echo "SMOKE TEST FAILED"; exit 1; fi
