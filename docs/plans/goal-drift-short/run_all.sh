#!/bin/sh
# goal-drift-short, everything in one resumable run (in the container from /app):
#   3D shots -> sync -> audio -> end slides -> video -> both exports -> stills + safe area -> covers + posts -> QC
# Run the same command again after a stop: finished steps (markers) and finished 3D frames are skipped.
# DRY=1: every step on a few frames, into out/dry.
set -e
PY=/opt/venv/bin/python
D=docs/plans/goal-drift-short
O=$D/out; [ "$DRY" = 1 ] && O=$D/out/dry
EX=$D/export; [ "$DRY" = 1 ] && EX=$O/export
mkdir -p $O/plates $EX
T0=$(date +%s)
log() { echo "[$(date -u +%H:%M:%S) +$(( ($(date +%s)-T0)/60 ))m] $*"; }
# a marker is only good for the same code, narration and assets
SIG=$(cat $D/*.py $D/run_all.sh $D/audio/narration.json $D/audio/narration.wav $D/audio/part*.timing.json $D/assets/* | sha1sum | cut -c1-12)
done_() { [ "$(cat $O/.done_$1 2>/dev/null)" = "$SIG" ]; }
step() {   # step <name> <command...>
  n=$1; shift
  if done_ $n; then log "skip $n (done)"; return 0; fi
  log "start $n"; "$@"; echo $SIG > $O/.done_$n; log "done $n"
}

# ---- 3D shots: cached per frame; a time limit per shot; whatever rendered is used, else the 2D stand-in (= success)
BSIG=$(sha1sum < $D/blender_shots.py | cut -c1-12)
[ "$(cat $O/plates/.sig 2>/dev/null)" = "$BSIG" ] || { rm -rf $O/plates/*; echo $BSIG > $O/plates/.sig; }
S1=$($PY -c "import sys; sys.path.insert(0,'$D'); sys.path.insert(0,'.'); import cover, pathlib; print(*cover.screens(pathlib.Path('$O/plates')))")
shot() {   # shot <name> <frames> <width> <samples> <limit s> [screens]
  name=$1; frames=$2; width=$3; samples=$4; limit=$5; shift 5
  [ "$DRY" = 1 ] && { frames=2; [ $name = b3dark -o $name = cover ] && frames=1; width=180; samples=2; }
  have=$(ls $O/plates/$name/[0-9][0-9][0-9].png 2>/dev/null | wc -l)
  [ $have -ge $frames ] && { log "skip 3D $name ($have frames)"; return 0; }
  log "3D $name: $((frames-have)) frames to render (limit ${limit}s)"
  timeout $limit ${EXPOSIT_BLENDER:-/opt/blender/blender} -b --factory-startup -P $D/blender_shots.py -- $O/plates $width $samples $name $frames "$@" \
    > $O/plates/$name.log 2>&1 || true
  have=$(ls $O/plates/$name/[0-9][0-9][0-9].png 2>/dev/null | wc -l)
  if [ $have -ge $frames ]; then log "3D $name: ok"; else log "WARNING 3D $name: $have/$frames frames (see $O/plates/$name.log); using them, or the 2D stand-in"; fi
}
shot b1 30 540 24 2400
shot b2 20 540 24 1800
shot b3 24 540 24 2100
shot b3dark 1 540 24 300
shot cover 1 1080 64 1500 $S1
# the video depends on which 3D frames exist, so they are part of the signature
SIG=$SIG-$(ls $O/plates/*/[0-9]*.png 2>/dev/null | wc -l)

step sync   $PY -u $D/render.py sync
step audio  $PY -u $D/render.py audio
step ends   $PY -u $D/render.py ends
video() {
  i=$1
  if done_ video$i && [ -s $O/content$i.mp4 ]; then log "skip video part $i (done)"; return 0; fi
  $PY -u $D/render.py video $i/2 && echo $SIG > $O/.done_video$i
}
log "start video (two halves, one per CPU)"
video 1 & P1=$!
video 2 & P2=$!
wait $P1
wait $P2
log "done video"
step join   $PY -u $D/render.py join
step sheet  $PY -u $D/render.py sheet 0.5
step covers $PY -u $D/render.py covers
step posts  $PY -u $D/posts.py $EX
log "start qc"
$PY -u $D/render.py qc
log "ALL DONE: $EX/video-youtube-short.mp4, video-instagram.mp4, thumbnail-youtube.png, cover.png"
