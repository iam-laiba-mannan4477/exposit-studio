#!/bin/sh
# G3 preview render, in the container from /app (the owner or Claude runs it in tmux, with a log):
#   tmux new -s agents-g3 "docker exec -w /app exposit-studio-studio-1 sh docs/plans/ai-agents-long/render_g3.sh 2>&1 | tee docs/plans/ai-agents-long/logs/render_g3.log; exec bash"
# Two Skia processes (one per CPU) draw the two halves of the frames; then audio, sync check and the mux.
set -e
PY=/opt/venv/bin/python
D=docs/plans/ai-agents-long
mkdir -p $D/out
$PY $D/sync_check.py
$PY $D/audio_mix.py
$PY $D/render_preview.py --video --part 1/2 &
$PY $D/render_preview.py --video --part 2/2 &
wait
printf "file 'preview_silent_1of2.mp4'\nfile 'preview_silent_2of2.mp4'\n" > $D/out/parts.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $D/out/parts.txt -i $D/out/preview_audio.wav -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest $D/preview-g3.mp4
ls -l $D/preview-g3.mp4
