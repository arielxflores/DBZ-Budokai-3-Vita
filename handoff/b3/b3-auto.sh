#!/usr/bin/env bash
# Runs the Budokai 3 test rounds Claude puts in b3-results/queue, one after another, unattended:
#     bash "/path/to/b3-results/b3-auto.sh"
# Needs `python3 client/vita_agent.py serve` running in another tab (as b3test.sh does). Stop it with Ctrl+C
# (or Claude can, by putting a file named "stop" in the queue folder). A round is queue/<name>.req:
#     build 58          (b3-vita-58.vpk in b3-results)
#     secs 300          (how long the game runs)
#     env IW_X=1        (any number: the game's settings for that round, ux0:data/b3/env.txt)
#     prof 150 20       (a CPU profile with psp2prof, over Wi-Fi: 20 s from 150 s after the launch; b3test.sh's IW_PROF)
# Results go to b3-results/test-<name> as with b3test.sh; queue/<name>.done says how it ended, status.txt what
# the runner is doing. While another project's runner is in the middle of a test (a .running file in
# bt3-results/queue changed in the last 20 minutes), it waits: one Vita.
R="${B3_RESULTS:-$(cd "$(dirname "$0")" && pwd)}"   # (the folder this script is in)
Q="$R/queue"
B="${WIN_HOME}/OneDrive/Documents/bt3-results/queue"
mkdir -p "$Q"
say() { echo "$(date '+%F %T') $*" | tee "$Q/status.txt"; }
say "started"
# (profiling rounds start the psp2-tooling USB link with sudo: the password once, now, kept fresh while this runs)
# (only for IW_PROF_USB=1: profiles go over Wi-Fi otherwise, psp2prof Wi-Fi, no password or cable needed)
if [ "${IW_PROF_USB:-0}" = 1 ] && { [ -f ${WIN_HOME}/Documents/vita-agent-use/bt3-prof/psp2-tooling/profile/psp2prof.py ] || [ -f ${WIN_HOME}/OneDrive/Documents/vita-agent-use/bt3-prof/psp2-tooling/profile/psp2prof.py ]; } && [ -t 0 ]; then
  echo "Your Ubuntu password, for the profiler rounds' USB link (press Enter at each prompt to skip: those rounds then run without a profile):"
  if sudo -v; then ( while sleep 240; do sudo -n -v 2>/dev/null || exit; done ) & fi
fi
last=""
while true; do
  if [ -f "$Q/stop" ]; then rm -f "$Q/stop"; say "stopped (stop file)"; exit 0; fi
  req=$(ls "$Q"/*.req 2>/dev/null | sort -V | head -1)
  if [ -z "$req" ]; then
    [ "$last" != idle ] && say "idle: nothing queued"
    last=idle; sleep 15; continue
  fi
  if [ -d "$B" ] && find "$B" -maxdepth 1 -name '*.running' -mmin -20 2>/dev/null | grep -q .; then
    [ "$last" != busy ] && say "waiting: the Vita is in another project's test"
    last=busy; sleep 30; continue
  fi
  last=""
  id=$(basename "$req" .req)
  tr -d '\r' < "$req" > "$Q/$id.running"; rm -f "$req"
  N=$(awk '$1=="build"{print $2}' "$Q/$id.running"); N=${N:-$id}
  S=$(awk '$1=="secs"{print $2}' "$Q/$id.running"); S=${S:-300}
  ENVF="$Q/$id.env.txt"
  awk '$1=="env"{sub(/^env[ \t]+/, ""); print}' "$Q/$id.running" > "$ENVF"
  PROFREQ=$(awk '$1=="prof"{$1=""; sub(/^ +/, ""); print; exit}' "$Q/$id.running")
  say "testing $id (build $N, $S s)"
  IW_PROF="$PROFREQ" bash "$R/b3test.sh" "$N" "$S" "$id" "$ENVF" < /dev/null > "$Q/$id.out.txt" 2>&1
  rc=$?
  tail -1 "$Q/$id.out.txt" | sed "s/^/rc=$rc /" > "$Q/$id.done"
  rm -f "$Q/$id.running"
  say "finished $id (rc $rc)"
done
