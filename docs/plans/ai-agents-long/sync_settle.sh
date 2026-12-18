#!/bin/sh
# Sync gate that fits itself: check every word cue (calibrate.py), and while a cue is outside the -0.10..+0.05 s rule, fit
# (calibrate.py --fit) and check again. Fails only if a cue is STILL outside after MAX fits. AGENTS_FULL=1 -> the full video.
PY=/opt/venv/bin/python
D=docs/plans/ai-agents-long
MAX=${SYNC_MAX_FITS:-4}
if [ "$AGENTS_FULL" = 1 ]; then T=$D/out/sync-table-full.md; else T=$D/out/sync-table.md; fi
i=0
while :; do
  if $PY $D/calibrate.py; then echo "SYNC OK after $i fit(s)"; exit 0; fi
  if [ $i -ge $MAX ]; then
    echo "SYNC FAILED: still outside the rule after $i fits:"; grep FAIL "$T"; exit 1
  fi
  i=$((i + 1)); echo "SYNC: cue(s) outside the rule, fit $i/$MAX:"; grep FAIL "$T"
  $PY $D/calibrate.py --fit || exit 1
done
