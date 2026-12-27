#!/bin/sh
# ai-agents-long: the WHOLE production, end to end, in the container from /app. Resumable: a finished step leaves a marker in
# out/run_all/ and is skipped on the next run (delete the marker to redo a step). One heavy job at a time, 2 CPUs, no GPU.
# Start (host):
#   tmux new -s agents-all "docker exec -w /app exposit-studio-studio-1 sh docs/plans/ai-agents-long/run_all.sh 2>&1 | tee -a ~/run_all.log; exec bash"
# Progress lines ("STEP 4/10 ...") go to stdout (-> ~/run_all.log); each step's own output goes to logs/run_all/<step>.log.
D=docs/plans/ai-agents-long
PY=/opt/venv/bin/python
M=$D/out/run_all
LOGD=$D/logs/run_all
mkdir -p $M $LOGD $D/export
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 EXPOSIT_THREADS=2 EXPOSIT_BLENDER_MEM_GB=4 \
       EXPOSIT_BLENDER_CYCLES_FALLBACK=1 EXPOSIT_HEAVY_LOCK=1 CUDA_VISIBLE_DEVICES=""
N=10
T0=$(date +%s)
say() { echo "$(date '+%F %T') $*"; }
fail() { say "STOPPED at $1: $2"; say "Log: $LOGD/$3.log (last lines below). Fix it and run the same command again: finished steps are skipped."; tail -n 15 "$LOGD/$3.log" 2>/dev/null; exit 1; }

# run <step number> <step name> <marker> <command...>  (a sub-task of a step: skipped when its marker exists)
run() {
  n=$1; name=$2; mk=$3; shift 3
  if [ -f "$M/$mk.done" ]; then say "STEP $n/$N $name ... already done, skipped"; return 0; fi
  say "STEP $n/$N $name ... started"
  s=$(date +%s)
  "$@" > "$LOGD/$mk.log" 2>&1 || fail "STEP $n/$N $name" "the command failed (exit $?)" "$mk"
  m=$(( ($(date +%s) - s + 30) / 60 ))
  touch "$M/$mk.done"
  say "STEP $n/$N $name ... done in $m min"
}

say "run_all start. Total so far: 0 min. $(nproc) CPUs, $(free -g | awk '/Mem/{print $2}') GB RAM"
export AGENTS_FULL=

# 1 measure word times (skips lines that are up to date), BEFORE the preflight: check-early needs the .timing.json files
run 1 "measure word times" 01_measure $PY $D/measure.py
run 0 "preflight (audio, Blender)" 00_preflight $PY $D/full.py check-early

# 2 G3 preview: calibrate (verify), mix, render in two halves, mux -> preview-g3.mp4
run 2 "sync fit for the preview (cold_03 was re-recorded)" 02_prefit sh $D/sync_settle.sh
run 2 "G3 preview" 02_preview sh $D/render_g3.sh
[ -f "$M/02_preview.done" ] && say "G3 PREVIEW READY: /home/ubuntu/exposit-studio/$D/preview-g3.mp4  (check it now; the rest continues)"

# 3 Blender shots, one at a time
for k in 1 2 3 4 5; do run 3 "Blender shot $k/5" 03_blender_$k $PY $D/blender_shots.py $k; done

grep -h "used 2D fallback" $LOGD/03_blender_*.log 2>/dev/null

export AGENTS_FULL=1
# 4 full render. The scenes of every chapter must exist (fail HERE, before hours of rendering): audio, sync fit (cues of the new chapters), then one chunk per chapter, each in two halves (2 CPUs)
[ -f "$M/04_gate.done" ] || { $PY $D/full.py check > $LOGD/04_gate.log 2>&1 || fail "STEP 4/$N scene check" "scenes.Full is missing or incomplete" 04_gate; touch "$M/04_gate.done"; }
run 4 "full audio mix" 04_audio $PY $D/audio_mix.py
run 4 "sync fit (word cues -> pixels, fits until every cue is inside the rule)" 04_fit sh $D/sync_settle.sh
for c in $($PY $D/full.py chunks); do
  run 4 "render chapter $c" 04_render_$c sh -c "$PY $D/full.py render $c 1/2 & p1=\$!; $PY $D/full.py render $c 2/2 & p2=\$!; wait \$p1 && wait \$p2"
done

# 5 join   6 full sync check (pixel-based, every word cue)   7 QA stills
run 5 "join chunks + audio" 05_join $PY $D/full.py join
run 6 "full sync check" 06_sync sh $D/sync_settle.sh
run 7 "QA stills" 07_stills $PY $D/full.py stills

# 9 export (1080p, CRF 23), captions, thumbnails, YouTube text; 8 QC runs on the export and the thumbnails
run 9 "export video-youtube-long.mp4 (1080p, CRF 23)" 09_export $PY $D/full.py export
run 9 "subtitles.srt" 09_srt $PY $D/full.py srt
run 10 "thumbnail-a.png + thumbnail-b.png" 10_thumbs $PY $D/full.py thumbs
run 10 "youtube-long.txt (real chapter times)" 10_meta $PY $D/full.py meta
run 8 "full QC suite (loudness, banding, VMAF, safe zones, thumbnails)" 08_qc $PY $D/full.py qc

say "ALL DONE in $(( ($(date +%s) - T0) / 60 )) min. Output: $D/export/ (video-youtube-long.mp4, subtitles.srt, thumbnail-a.png, thumbnail-b.png, youtube-long.txt), QC: $D/out/qc-report-full.md"
