#!/bin/bash
# Pull what the Colab run has produced, every two minutes, so a reclaimed VM costs nothing.
# The packing is scripts/colab_snapshot.py in the repo, uploaded to the VM; this is only the timer and the pull.
DEST="$HOME/projects/tcell-sim/data/vecoli-colab"
SCRATCH="/tmp/claude-1000/s/341761764585/scratchpad"
mkdir -p "$DEST"
while true; do
  ts=$(date +%Y%m%dT%H%M%S)
  if timeout 240 colab exec -s vecoli -f "$SCRATCH/drive_snap.py" >> "$DEST/saver.log" 2>&1 \
  && timeout 240 colab download /content/snapshot.tar.gz "$DEST/.incoming.tar.gz" >> "$DEST/saver.log" 2>&1 \
  && [ -s "$DEST/.incoming.tar.gz" ]; then
      mv "$DEST/.incoming.tar.gz" "$DEST/snapshot-$ts.tar.gz"
      ln -sfn "snapshot-$ts.tar.gz" "$DEST/latest.tar.gz"
      echo "$(date -Is) OK snapshot-$ts.tar.gz $(stat -c%s "$DEST/snapshot-$ts.tar.gz") byte" >> "$DEST/saver.log"
      # small now, so keep an hour of them: thirty snapshots two minutes apart
      ls -1t "$DEST"/snapshot-*.tar.gz 2>/dev/null | tail -n +31 | xargs -r rm -f
  else
      echo "$(date -Is) FALLITO: lo snapshot precedente resta quello buono" >> "$DEST/saver.log"
      rm -f "$DEST/.incoming.tar.gz"
  fi
  sleep 120
done
