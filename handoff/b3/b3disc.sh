#!/usr/bin/env bash
# Puts Budokai 3's disc on the Vita, once (needs `python3 client/vita_agent.py serve` in another tab):
#     bash b3disc.sh
# The DVD image is 4.7 GB, but its files take 2.4 GB (the first half of the disc is empty): tools/discpack.py makes
# a packed copy without the empty part in WSL first (a few minutes), and that goes to ux0:data/b3/disc.pak, which
# the game reads like the disc. If the transfer stops, run the same command again: it resumes.
WIN_HOME="${WIN_HOME:-/mnt/c/Users/$USER}"   # (your Windows home folder, as WSL sees it)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
exec > >(tee "$HERE/b3disc-log.txt") 2>&1   # (everything it prints also goes to b3disc-log.txt)
ISO="${1:-${WIN_HOME}/Desktop/Dragon Ball Z - Budokai 3 (USA) (Greatest Hits)/Dragon Ball Z - Budokai 3 (USA) (Greatest Hits).iso}"
[ -f "$ISO" ] || { echo "no disc image at $ISO (give its path: bash b3disc.sh \"/mnt/c/.../your Budokai 3.iso\")"; exit 1; }
SIZE=$(stat -c %s "$ISO")
LOCAL=~/b3-disc-$SIZE.pak
if [ ! -s "$LOCAL" ]; then
  echo "packing the image into WSL ($((SIZE / 1048576)) MB read, about 2.4 GB written)"
  python3 "$HERE/tools/discpack.py" "$ISO" "$LOCAL.part" && mv -f "$LOCAL.part" "$LOCAL" || { echo "packing failed (space in WSL?)"; exit 1; }
fi
cd ~/vita-agent-use || { echo "no ~/vita-agent-use"; exit 1; }
VA="python3 client/vita_agent.py"
STATE=~/b3disc-$SIZE-local.state   # one resume record per disc image
$VA fs mkdir --yes ux0:data/b3 >/dev/null 2>&1
for try in 1 2 3 4 5 6; do
  $VA fs upload --overwrite --yes --transfer-state "$STATE" "$LOCAL" ux0:data/b3/disc.pak > /tmp/b3disc.json 2>&1
  tail -1 /tmp/b3disc.json
  # done: a plain upload ends with "status": "ok", a resumed one with "complete": true
  if grep -Eq '"status": *"ok"|"complete": *true' /tmp/b3disc.json; then
    echo "disc image is on the Vita (ux0:data/b3/disc.pak)"
    rm -f "$STATE"
    exit 0
  fi
  if grep -q 'pairing credentials' /tmp/b3disc.json; then
    echo "(the resume record belongs to an earlier pairing: starting over)"
    rm -f "$STATE"
  else
    echo "transfer interrupted, resuming"
  fi
  $VA session recover >/dev/null 2>&1
done
echo "the transfer did not finish; run the same command again to resume"
if grep -q 'pairing credentials' /tmp/b3disc.json; then
  echo "(if it keeps saying 'pairing credentials': stop serve in its tab with Ctrl+C, start it again, rerun this)"
fi
