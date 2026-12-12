#!/usr/bin/env bash
# Takes the README's four pictures on the Vita, laid out as the Infinite World repository's, with Goku flying in
# Dragon Universe's overworld in place of a second fight:
#     bash "/path/to/b3-results/b3shots.sh"
# Into b3-results/publish/screenshots: title.jpg, overworld.jpg, fight.jpg, controls.jpg (what b3publish.sh uses),
# and beside each two more taken 2 s apart (<name>-1.jpg, -2.jpg, -3.jpg): copy another over <name>.jpg to use it.
# The installed build (b3copy.sh put it there), the Wi-Fi link (serve) as b3test.sh uses it, and three starts of the
# game, each from its start with a test memory card of its own (ux0:data/b3: your own saves are not touched):
#   1. the title screen, then Settings > Controls
#   2. Dueling, COM vs COM: the fight
#   3. Dragon Universe: Goku in the air over the overworld
# Each scene is reached by the game's own button script (IW_PAD_SEQ, as the test rounds), and taken when the game's
# log shows the script's hold there began. About 10 minutes. The Vita on, awake and on Wi-Fi; the game closed.
set -u
R="${B3_RESULTS:-$(cd "$(dirname "$0")" && pwd)}"   # (the folder this script is in)
OUT="$R/publish/screenshots"
TID=DBZB00003
mkdir -p "$OUT"
cd ~/vita-agent-use || { echo "no ~/vita-agent-use"; exit 1; }
VA="python3 client/vita_agent.py"
step() { echo; echo "== $*"; }
up() {   # (a small file to the Vita, with its own transfer state, as b3test.sh)
  local st="/tmp/b3st-$$-$RANDOM.json"
  rm -f "$st"
  $VA fs upload --overwrite --yes --transfer-state "$st" "$1" "$2" > /tmp/b3shots-up.txt 2>&1
  rm -f "$st"
  grep -Eq '"status": *"ok"|"complete": *true' /tmp/b3shots-up.txt
}

if ! pgrep -f "vita_agent.py serve" > /dev/null; then
  echo "starting serve (Wi-Fi, for the commands) in the background"
  setsid nohup $VA serve > /tmp/b3shots-serve.log 2>&1 < /dev/null &
fi
for i in $(seq 1 60); do $VA server status 2>/dev/null | grep -q '"connected": *true' && break; [ "$i" = 1 ] && echo "waiting for the Vita to be connected"; sleep 5; done
$VA session recover > /dev/null 2>&1

# (the routes, checked on the PC: each item's index is what the log names; the holds are long enough for the log to
#  be fetched, seen and the pictures taken)
START='?2eb7c0,+60,start/267d90'
CARD='start/2c8400,+120,cross/2911e0,+240,cross,+240,up,cross,?26af00,+300'
A="$START,+240,+1200,$CARD,down*5,cross,+300,down*2,cross,+240,+1800"                       # title: item 4, Controls: item 21
B="$START,+120,$CARD,down,cross,?26c560,+300,down*3,cross,?284990,+300,cross,?287360,+300,down,cross,+360,cross/1b1f20,+3600"   # the fight: item 29
C="$START,+120,$CARD,cross,?2a3130,+240,start,+240,cross,?285d30,+400,cross,?2ad000,+400,cross/2bb340,+300,cross,+120,cross,+120,cross,+120,cross,+120,triangle/2a08e0,+3000"   # flying: item 36

# round <label> <script> <item:seconds after:name> ...
round() {
  local label=$1 seq=$2
  shift 2
  step "$label"
  $VA app close $TID > /dev/null 2>&1
  printf 'IW_MC=shots%s\nIW_MC_FRESH=1\nIW_PAD_SEQ=%s\n' "$label" "$seq" > /tmp/b3shots-env.txt
  local sent=0
  for try in 1 2 3; do up /tmp/b3shots-env.txt ux0:data/b3/env.txt && { sent=1; break; }; sleep 5; $VA session recover > /dev/null 2>&1; done
  [ "$sent" = 1 ] || { echo "  the game's settings did not go to the Vita (Wi-Fi?): this round left out"; return; }
  $VA session recover > /dev/null 2>&1
  $VA app launch $TID | tail -1 | cut -c1-120
  local t0 spec it rest dl name got k
  t0=$(date +%s)
  for spec in "$@"; do
    it=${spec%%:*}; rest=${spec#*:}; dl=${rest%%:*}; name=${rest#*:}
    got=0
    while [ $(( $(date +%s) - t0 )) -lt 600 ]; do
      rm -f /tmp/b3shots-log.txt
      $VA fs download ux0:data/b3/log.txt /tmp/b3shots-log.txt > /dev/null 2>&1
      if grep -aq "pad seq: item $it (" /tmp/b3shots-log.txt 2>/dev/null; then got=1; break; fi
      sleep 4
    done
    if [ "$got" != 1 ]; then
      echo "  $name: the game did not get there in 10 minutes (its log: /tmp/b3shots-log.txt); left out"
      cp -f /tmp/b3shots-log.txt "$OUT/log-$label.txt" 2>/dev/null
      continue
    fi
    sleep "$dl"
    for k in 1 2 3; do
      rm -f "$OUT/$name-$k.jpg"
      $VA screen capture --output "$OUT/$name-$k.jpg" > /dev/null 2>&1 || { $VA session recover > /dev/null 2>&1; $VA screen capture --output "$OUT/$name-$k.jpg" > /dev/null 2>&1; }
      sleep 2
    done
    if [ -s "$OUT/$name-1.jpg" ]; then
      cp -f "$OUT/$name-1.jpg" "$OUT/$name.jpg"
      echo "  $name.jpg (and $name-2.jpg, $name-3.jpg)"
    else
      echo "  $name: the captures did not come back (Wi-Fi?)"
    fi
  done
  $VA app close $TID | tail -1 | cut -c1-120
  sleep 3
}

round 1 "$A" 4:1:title 21:3:controls
round 2 "$B" 29:20:fight
round 3 "$C" 36:10:overworld

step "the game's settings emptied (no button script at your next start)"
echo "# no settings" > /tmp/b3-env-empty.txt
up /tmp/b3-env-empty.txt ux0:data/b3/env.txt && echo "  done" || echo "  NOT emptied: run b3copy.sh once before playing (it empties them)"

step "done: $OUT"
ls -la "$OUT" | grep -E 'title|overworld|fight|controls' | awk '{print "  " $NF}'
echo "Look at them; to use another of a scene's three, copy it over <name>.jpg. Then: bash \"$R/b3publish.sh\""
