#!/usr/bin/env bash
# Everything Budokai 3 needs on the Vita, over USB, in one go:
#     bash b3copy.sh [build number, default the newest b3-vita-<N>.vpk in this folder]
#   1. the disc: packed in WSL once (tools/discpack.py: the ISO's 4.4 GB without its empty half, 2.3 GB), then sent
#      in 512 MB parts, ux0:data/b3/disc.pak.000, .001, ... (the game, from build 11, reads them as one disc). A part
#      already on the Vita whole is not sent again, so if anything stops, run the same command again
#   2. the movies (from build 12): the MP4 copies in this folder's movies (the opening, the ending, the first logo,
#      the stage previews; made from the disc's SFD files: the Vita's video hardware plays them, where decoding the
#      PS2's MPEG in software stuttered) to ux0:data/b3/movies, those not there already at their size
#   3. the build: sent to ux0:data/b3-<N>.vpk and installed (not again when that same package is installed already:
#      the record b3test.sh keeps too, queue/installed.md5)
#   4. ux0:data/b3/env.txt emptied, so no test round's settings (an auto-played fight, say) are left behind
# The files go over the USB cable, as iw-usb.sh sends Infinite World's builds: the profiler's USB link (Grarak's
# psp2-tooling: deci4p_host.py serves host0:), retail-cp copying each file from host0: onto the memory card. Only
# short commands go over Wi-Fi (serve, started here in the background if it isn't running): making the folder,
# looking at what is there, and the install.
# Needs:
#   - the Vita on its USB cable, attached to WSL. In PowerShell as administrator (leave that window open):
#         usbipd list                                         (the Vita's line has 054c:04cd: note its BUSID)
#         usbipd attach --wsl --auto-attach --busid BUSID
#   - VitaShell's USB mode off (it turns the cable into a memory-card drive instead)
#   - the Vita on, awake, on Wi-Fi (for the install)
# It asks for your Ubuntu password once (to start the USB link). What it prints also goes to b3copy-log.txt.
WIN_HOME="${WIN_HOME:-/mnt/c/Users/$USER}"   # (your Windows home folder, as WSL sees it)
set -u
R="$(cd "$(dirname "$0")" && pwd)"
N="${1:-$(ls "$R"/b3-vita-*.vpk 2>/dev/null | sed -n 's/.*b3-vita-\([0-9]*\)\.vpk$/\1/p' | sort -n | tail -1)}"
VPK="$R/b3-vita-$N.vpk"
[ -n "$N" ] && [ -f "$VPK" ] || { echo "no b3-vita-<N>.vpk in $R"; exit 1; }
[ "$N" -ge 11 ] 2>/dev/null || echo "(build $N reads the disc in one file only: the parts need build 11 or later)"
ISO="${WIN_HOME}/Desktop/Dragon Ball Z - Budokai 3 (USA) (Greatest Hits)/Dragon Ball Z - Budokai 3 (USA) (Greatest Hits).iso"
PART=$((512 * 1048576))
TID=DBZB00003
T=""
for t in "${IW_USB_TOOLS:-}" ${WIN_HOME}/Documents/vita-agent-use/bt3-prof/psp2-tooling \
         ${WIN_HOME}/OneDrive/Documents/vita-agent-use/bt3-prof/psp2-tooling; do
  [ -n "$t" ] && [ -f "$t/devkit/deci4p_host.py" ] && { T="$t"; break; }
done
[ -n "$T" ] || { echo "psp2-tooling not found (Documents\\vita-agent-use\\bt3-prof\\psp2-tooling)"; exit 1; }
WORK=$HOME/.bt3prof   # (the profiler's: its link is reused when it is up, and left up for the next run)
HOST0=$WORK/host0
SOCK=$WORK/deci4p.sock
STAGE=$HOST0/b3vita
VA="python3 client/vita_agent.py"
mkdir -p "$R/queue"
cd ~/vita-agent-use || { echo "~/vita-agent-use not found"; exit 1; }
mkdir -p "$HOST0" 2>/dev/null
exec > >(tee "$R/b3copy-log.txt") 2>&1
step() { echo; echo "== $*"; }
mb() { awk -v b="$1" 'BEGIN { printf "%.1f", b / 1048576 }'; }

step "checking"
lsusb -d 054c:04cd > /dev/null 2>&1 || {
  echo "The Vita's USB (054c:04cd) is not in WSL. With its USB cable in (and VitaShell's USB mode off), in PowerShell"
  echo "as administrator run:"
  echo "  usbipd list                       (the Vita's line: 054c:04cd; note its BUSID, e.g. 4-3)"
  echo "  usbipd attach --wsl --auto-attach --busid BUSID"
  echo "leave that window open, and run this again."
  exit 1; }
SIZE=$(stat -c %s "$ISO" 2>/dev/null) || { echo "no disc image at $ISO"; exit 1; }
LOCAL=~/b3-disc-$SIZE.pak   # (the same packed copy b3disc.sh makes)
if ! pgrep -f "vita_agent.py serve" > /dev/null; then
  # (serve, the Wi-Fi link for the short commands, started in the background: it finds the Vita while the disc is
  #  packed and copied, and stays up for the next time; its output: ~/.bt3prof/serve.log)
  echo "starting serve (Wi-Fi, for the commands) in the background"
  setsid nohup $VA serve > "$WORK/serve.log" 2>&1 < /dev/null &
fi
sudo -v || exit 1

if [ ! -s "$LOCAL" ]; then
  step "packing the disc image in WSL (a few minutes, once: $((SIZE / 1048576)) MB read, about 2.3 GB written)"
  python3 "$R/tools/discpack.py" "$ISO" "$LOCAL.part" && mv -f "$LOCAL.part" "$LOCAL" ||
    { echo "packing failed (space in WSL?)"; rm -f "$LOCAL.part"; exit 1; }
fi
TOTAL=$(stat -c %s "$LOCAL")
NPARTS=$(( (TOTAL + PART - 1) / PART ))

step "the USB link (deci4p_host.py)"
sudo -v || exit 1
up() { [ -S "$SOCK" ] && grep -aq 'protocol 0x11100' "$WORK/deci4p.log" 2>/dev/null && grep -aq 'protocol 0x80030007' "$WORK/deci4p.log" 2>/dev/null; }
if ! { up && pgrep -f "deci4p_host.py --usb --host0 $HOST0 " > /dev/null; }; then
  sudo pkill -f "deci4p_host.py --usb --host0 $HOST0 " 2>/dev/null
  sudo rm -f "$SOCK" "$WORK/deci4p.log" "$WORK/tty.log"
  sudo python3 -u "$T/devkit/deci4p_host.py" --usb --host0 "$HOST0" --control "$SOCK" --log-dir "$WORK" \
    > "$WORK/deci4p.out" 2>&1 &
  for i in $(seq 1 600); do up && break; sleep 0.2; done
  up || { echo "no USB link (is retail-cp loaded? a Vita restart loads it again):"; tail -3 "$WORK/deci4p.out"; exit 1; }
fi
sudo chmod 666 "$SOCK"
echo "link up"
mkdir -p "$STAGE" 2>/dev/null || { sudo mkdir -p "$STAGE" && sudo chown "$(id -u):$(id -g)" "$STAGE"; } || exit 1

step "waiting for serve to find the Vita over Wi-Fi (for the commands; the Vita on, awake, on Wi-Fi)"
for i in $(seq 1 60); do $VA server status 2>/dev/null | grep -q '"connected": *true' && break; sleep 2; done
if ! $VA server status 2>/dev/null | grep -q '"connected": *true'; then
  echo "serve did not find the Vita (its log: ~/.bt3prof/serve.log; the last lines:)"
  tail -5 "$WORK/serve.log" 2>/dev/null
  echo "Wake the Vita (Wi-Fi on) and run this again."
  exit 1
fi
$VA session recover > /dev/null 2>&1
$VA app close $TID > /dev/null 2>&1
$VA fs mkdir --yes ux0:data/b3 > /dev/null 2>&1
echo "found"

# what ux0:data/b3 holds: "name bytes" lines (from fs list's JSON)
vita_files() {
  $VA fs list "${1:-ux0:data/b3}" 2>/dev/null | python3 -c '
import json, sys
for line in sys.stdin.read().splitlines()[::-1]:
    if line.startswith("{"):
        try:
            for e in json.loads(line)["result"]["entries"]:
                print(e["name"], e["bytes"])
        except Exception:
            pass
        break'
}
vsize() { awk -v n="$1" '$1 == n { print $2; f = 1 } END { if (!f) print 0 }' "${2:-$WORK/b3files.txt}"; }
# one file from WSL to the Vita over USB: copy <file in $STAGE> <destination>
copy() {
  local name="$1" dest="$2" size line ck before start now limit
  size=$(stat -c %s "$STAGE/$name")
  ck="[retail-cp] copy host0:/b3vita/$name $dest:"
  before=$(grep -acF "$ck" "$WORK/tty.log" 2>/dev/null)
  python3 "$T/devkit/psp2_input.py" "$SOCK" power copy "host0:/b3vita/$name" "$dest" > /dev/null
  start=$(date +%s); limit=$((size / 200000 + 120))
  while :; do
    if [ "$(grep -acF "$ck" "$WORK/tty.log" 2>/dev/null)" -gt "${before:-0}" ]; then
      line=$(grep -aF "$ck" "$WORK/tty.log" | tail -1 | tr -d '\0')
      case $line in *": 0x00000000 "*) ;; *) echo "  the Vita says: ${line#*\[retail-cp\] }"; return 1 ;; esac
      now=$(date +%s); [ $((now - start)) -gt 0 ] || now=$((start + 1))
      echo "  $name: $(mb "$size") MB in $((now - start)) s ($(awk -v b="$size" -v s=$((now - start)) 'BEGIN { printf "%.1f", b / 1048576 / s }') MB/s)"
      return 0
    fi
    now=$(date +%s)
    if [ $((now - start)) -gt "$limit" ]; then echo "  no answer from the Vita after $((now - start)) s"; return 1; fi
    if ! pgrep -f "deci4p_host.py --usb --host0 $HOST0 " > /dev/null; then echo "  the USB link stopped:"; tail -2 "$WORK/deci4p.out"; return 1; fi
    sleep 0.3
  done
}

step "1/4 the disc ($(mb "$TOTAL") MB in $NPARTS parts)"
vita_files > "$WORK/b3files.txt"
if [ "$(vsize disc.iso)" != 0 ]; then
  echo "ux0:data/b3/disc.iso is on the Vita: the game reads that one"
elif [ "$(vsize disc.pak)" = "$TOTAL" ]; then
  echo "ux0:data/b3/disc.pak is on the Vita whole already (b3disc.sh's): the game reads that one"
else
  if [ "$(vsize disc.pak)" != 0 ]; then
    # (a Wi-Fi upload that never finished: the game would try it before the parts)
    echo "ux0:data/b3/disc.pak is there but not whole (an unfinished Wi-Fi upload): moved to the trash"
    $VA fs trash --yes ux0:data/b3/disc.pak > /dev/null 2>&1
  fi
  for k in $(seq 0 $((NPARTS - 1))); do
    name=$(printf 'disc.pak.%03d' "$k")
    want=$PART; [ $(( (k + 1) * PART )) -gt "$TOTAL" ] && want=$((TOTAL - k * PART))
    if [ "$(vsize "$name")" = "$want" ]; then echo "  $name: on the Vita already"; continue; fi
    ok=0
    for try in 1 2 3; do
      dd if="$LOCAL" of="$STAGE/$name" bs=1M skip=$((k * 512)) count=512 status=none ||
        { echo "could not cut $name (space in WSL?)"; exit 1; }
      [ "$(stat -c %s "$STAGE/$name")" = "$want" ] || { echo "cut $name wrong"; exit 1; }
      [ "$(vsize "$name")" != 0 ] && $VA fs trash --yes "ux0:data/b3/$name" > /dev/null 2>&1   # (a part cut short)
      if copy "$name" "ux0:data/b3/$name"; then
        vita_files > "$WORK/b3files.txt"
        [ "$(vsize "$name")" = "$want" ] && { ok=1; break; }
        echo "  $name on the Vita is $(vsize "$name") bytes, not $want: again"
      fi
      sleep 2
    done
    rm -f "$STAGE/$name"
    [ $ok = 1 ] || { echo "$name did not go: run bash b3copy.sh again (a Vita restart first if it keeps failing)"; exit 1; }
  done
  # (a part past the last, from a bigger image some day: the game would read it as more disc)
  for extra in $(awk '$1 ~ /^disc\.pak\.[0-9][0-9][0-9]$/ { print $1 }' "$WORK/b3files.txt"); do
    [ "$((10#${extra##*.}))" -ge "$NPARTS" ] && $VA fs trash --yes "ux0:data/b3/$extra" > /dev/null 2>&1
  done
  echo "the disc is on the Vita"
fi

step "2/4 the movies"
if ls "$R"/movies/*.mp4 > /dev/null 2>&1; then
  $VA fs mkdir --yes ux0:data/b3/movies > /dev/null 2>&1
  vita_files ux0:data/b3/movies > "$WORK/b3movies.txt"
  sent=0; there=0
  for f in "$R"/movies/*.mp4; do
    name=$(basename "$f"); size=$(stat -c %s "$f")
    if [ "$(vsize "$name" "$WORK/b3movies.txt")" = "$size" ]; then there=$((there + 1)); continue; fi
    [ "$(vsize "$name" "$WORK/b3movies.txt")" != 0 ] && $VA fs trash --yes "ux0:data/b3/movies/$name" > /dev/null 2>&1
    cp -f "$f" "$STAGE/$name" || { echo "could not copy $name into WSL"; exit 1; }
    ok=0
    for try in 1 2 3; do copy "$name" "ux0:data/b3/movies/$name" && { ok=1; break; }; sleep 2; done
    rm -f "$STAGE/$name"
    [ $ok = 1 ] || { echo "$name did not go: run bash b3copy.sh again"; exit 1; }
    sent=$((sent + 1))
  done
  echo "movies: $sent sent, $there on the Vita already"
else
  echo "(no movies folder here: the movies play the old way)"
fi

step "3/4 build $N"
SUM=$(md5sum "$VPK" | cut -d' ' -f1)
if [ "$(cat "$R/queue/installed.md5" 2>/dev/null)" = "$SUM" ]; then
  echo "build $N is installed already (this same package)"
else
  cp -f "$VPK" "$STAGE/b3-vita-$N.vpk" || { echo "could not copy the VPK into WSL"; exit 1; }
  $VA fs trash --yes "ux0:data/b3-$N.vpk" > /dev/null 2>&1   # (one left from a stopped run)
  ok=0
  for try in 1 2 3; do copy "b3-vita-$N.vpk" "ux0:data/b3-$N.vpk" && { ok=1; break; }; sleep 2; done
  rm -f "$STAGE/b3-vita-$N.vpk"
  [ $ok = 1 ] || { echo "the build did not go: run bash b3copy.sh again"; exit 1; }
  echo "installing (tap OK on the Vita if it asks)"
  $VA session recover > /dev/null 2>&1
  res=$($VA app install --yes --timeout 300 "ux0:data/b3-$N.vpk" 2>&1 | tail -1)
  echo "$res" | cut -c1-240
  if ! echo "$res" | grep -Eq '"installed": *true'; then
    echo "$res" | grep -q -- '-28936' && echo "(the Vita's installer ran out of memory: restart the Vita first)"
    echo "the install did not go through: run bash b3copy.sh again"
    exit 1
  fi
  echo "$SUM" > "$R/queue/installed.md5"
  $VA fs trash --yes "ux0:data/b3-$N.vpk" > /dev/null 2>&1
fi

step "4/4 the game's settings file"
echo "# no settings" > "$STAGE/env.txt"
$VA fs trash --yes ux0:data/b3/env.txt > /dev/null 2>&1
if copy env.txt ux0:data/b3/env.txt; then echo "ux0:data/b3/env.txt emptied (no test settings)"
else echo "(env.txt was not emptied: run bash b3copy.sh again)"; fi
rm -f "$STAGE/env.txt"

echo
echo "== Done: start Dragon Ball Z: B3 from its bubble on the Vita."
