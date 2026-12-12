#!/bin/bash
# emu_b3.sh VPK SECS LABEL [KEY=VALUE ...]: a Budokai 3 Vita build in Vita3K, headless (from emu_iw.sh, IW build 191).
#
# Vita3K a01f2b1, Release, as the Burst Limit chat built and saved it (vita3k-a01f2b1-linux-x64.tar.gz: its README
# has the packages and the set-up): OpenGL on Mesa llvmpipe under Xvfb, user 00 logged in automatically. The VPK is
# installed by Vita3K from a relative path (it reads "/..." arguments as options), ux0:data/b3 gets the disc image
# (a link; DISC=<folder> links the parts in it, disc.pak.000 ...), env.txt from the KEY=VALUE arguments, and a sweep folder if SWEEP=<dir> is given (gxpsweep.py gen);
# ur0:data gets the user's libshacccg.suprx (SHACCCG=<file>), without which no shader compiles. Screenshots every
# 10 s; the run ends at SECS, when the emulator exits, or when the log says "sweep: done". Results in
# $EMU/results/LABEL-N: log.txt, shots, sweep/*.bin, shaders/*.bin (the game's program cache), v3k.log.
#
# The emulator's speed has nothing to do with the Vita's (a 2-core workspace): for programs the shader compiler
# makes, crashes, and what draws wrong, not for timing.
set -u
VPK=$(readlink -f "$1"); SECS=${2:-120}; LABEL=${3:-run}; shift 3
EMU=${EMU:-/root/emu}
V3K=${V3K:-$EMU/vita3k/bin/Vita3K}
SHACCCG=${SHACCCG:-$EMU/libshacccg.suprx}
DISC=${DISC:-/root/b3disc/disc.pak}
P=$HOME/.local/share/Vita3K/Vita3K
TID=DBZB00003
n=1; while [ -e "$EMU/results/$LABEL-$n" ]; do n=$((n + 1)); done
OUT=$EMU/results/$LABEL-$n; mkdir -p "$OUT/shots"
rm -rf "$P/ux0/app/$TID"
D=$P/ux0/data/b3; mkdir -p "$D"
rm -f "$D/disc.iso" "$D/disc.pak" "$D"/disc.pak.[0-9][0-9][0-9]
if [ -d "$DISC" ]; then   # (a folder: the disc in parts, disc.pak.000 ..., as b3copy.sh puts it on the Vita)
  for f in "$DISC"/disc.pak.[0-9][0-9][0-9]; do ln -sfn "$f" "$D/"; done
else ln -sfn "$DISC" "$D/disc.${DISC##*.}"; fi
rm -f "$D/movies"; [ -n "${MOVIES:-}" ] && ln -sfn "$MOVIES" "$D/movies"   # (MOVIES=<folder>: the MP4 copies, ux0:data/b3/movies)
rm -f "$D/log.txt" "$D/log-prev.txt"
: > "$D/env.txt"
for kv in "$@"; do echo "$kv" >> "$D/env.txt"; done
cp "$D/env.txt" "$OUT/env.txt"
rm -rf "$D/sweep"
if [ -n "${SWEEP:-}" ]; then
  mkdir -p "$D/sweep" && cp "$SWEEP"/list.txt "$SWEEP"/*.vs "$SWEEP"/*.fs "$D/sweep/"
  grep -q '^IW_SHADER_SWEEP=' "$D/env.txt" || echo "IW_SHADER_SWEEP=1" >> "$D/env.txt"
fi
[ -n "${KEEP_SHADERS:-}" ] || rm -rf "$D/shaders"
mkdir -p "$P/ur0/data/external"
if [ -f "$SHACCCG" ]; then
  cp -f "$SHACCCG" "$P/ur0/data/libshacccg.suprx"; cp -f "$SHACCCG" "$P/ur0/data/external/libshacccg.suprx"
else
  echo "no libshacccg.suprx at $SHACCCG: no shader will compile"
fi
export DISPLAY=${DISPLAY:-:99} SDL_AUDIODRIVER=dummy XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/tmp/xdg-emu}
mkdir -p "$XDG_RUNTIME_DIR"; chmod 700 "$XDG_RUNTIME_DIR"
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1280x800x24 >/dev/null 2>&1 &); sleep 1
pkill -x Vita3K 2>/dev/null; sleep 1
cp -f "$VPK" "$OUT/app.vpk"
(cd "$OUT" && exec "$V3K" app.vpk > "$OUT/v3k.log" 2>&1 &)
# (BURST=at:n, build 194: n screenshots one after another from at seconds on, shots/burst-NNN.png: what changes from
#  one shown picture to the next, a flicker; each takes ~0.1-0.3 s, so not every picture)
if [ -n "${BURST:-}" ]; then
  ( sleep "${BURST%%:*}"; for i in $(seq -w 1 "${BURST##*:}"); do import -window root "$OUT/shots/burst-$i.png" 2>/dev/null; done ) &
fi
if [ -n "${BURST2:-}" ]; then   # (a second one: shots/burst2-NNN.png)
  ( sleep "${BURST2%%:*}"; for i in $(seq -w 1 "${BURST2##*:}"); do import -window root "$OUT/shots/burst2-$i.png" 2>/dev/null; done ) &
fi
t=0
while [ $t -lt "$SECS" ]; do
  sleep 5; t=$((t + 5))
  pgrep -x Vita3K >/dev/null || { echo "the emulator exited at $t s"; break; }
  [ $((t % 10)) = 0 ] && import -window root "$OUT/shots/shot-$(printf %04d $t).png" 2>/dev/null
  grep -q "sweep: done" "$D/log.txt" 2>/dev/null && { sleep 3; echo "sweep done at $t s"; break; }
done
pkill -x Vita3K; sleep 2
rm -f "$OUT/app.vpk"
cp "$D/log.txt" "$OUT/log.txt" 2>/dev/null
[ -d "$D/sweep" ] && { mkdir -p "$OUT/sweep"; cp "$D"/sweep/*.bin "$OUT/sweep/" 2>/dev/null; }
[ -d "$D/shaders" ] && cp -r "$D/shaders" "$OUT/shaders"
echo "results: $OUT ($(ls "$OUT/sweep" 2>/dev/null | wc -l) sweep binaries, $(ls "$OUT/shaders" 2>/dev/null | wc -l) cached programs)"
grep -E "sweep: done|FATAL|no GL|shader compiler did not" "$OUT/log.txt" 2>/dev/null | tail -3
