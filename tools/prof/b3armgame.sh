#!/bin/bash
# b3armgame.sh BIN TAG FROM:N WHICH [env...]: Budokai 3's ARM build (make GAME=b3 armrep) under qemu-arm into a fight
# (the device test's sequence, tools/port/b3_fight_seq.txt, a fresh card, IW_GPU_NULL=1) with QEMU's iwcache plugin
# (lazy: nothing instrumented before the first measured step) counting the game's thread over the fight's steps
# FROM..FROM+N-1 (IW_ARMGATE; WHICH 1 drawn, 0 undrawn, 2 both). Instructions, cache misses and a cycle model (the
# Vita's Cortex-A9: 32 KB 4-way L1s, 2 MB L2 as the IW port's armgame.sh) by function, with the game's names.
#   QEMU: a qemu-arm 8.2 built with --enable-plugins (default /root/src-ext/qemu-8.2.2/build/qemu-arm)
#   PLUG: tools/prof/qemu/iwcache.c built against that QEMU's include/qemu (default /root/src-ext/libiwcache.so)
#   B3DATA: a folder with disc.pak (default /root/b3fresh)
set -u
BIN=$1; TAG=$2; RANGE=$3; WHICH=$4; shift 4
HERE=$(cd "$(dirname "$0")/../.." && pwd)
D=${OUTDIR:-/root/b3run/armgame}
DATA=${B3DATA:-/root/b3fresh}
QEMU=${QEMU:-/root/src-ext/qemu-8.2.2/build/qemu-arm}
PLUG=${PLUG:-/root/src-ext/libiwcache.so}
NM=${NM:-llvm-nm}
mkdir -p "$D"; cd "$D" || exit 1
ON=$($NM "$BIN" | awk '$3 == "armrep_on" {print "0x" $1}'); OFF=$($NM "$BIN" | awk '$3 == "armrep_off" {print "0x" $1}')
SEQ=$(cat "$HERE/tools/port/b3_fight_seq.txt")
# (LEAF="sym ...": those functions counted for their callers too: leaf-TAG.txt, by-caller-TAG.txt, as armgame.sh)
LF=""
if [ -n "${LEAF:-}" ]; then
  for s in $LEAF; do
    r=$($NM -S "$BIN" | awk -v s="$s" '$4 == s {print $1, $2; exit}')
    [ -n "$r" ] && read la ls <<< "$r" && LF="$LF,leaf=0x$la-0x$(printf %x $((0x$la + 0x$ls)))"
  done
  r=$(readelf -SW "$BIN" | awk '$2 == ".iplt" {print $4, $6}')   # (the C library's copies are reached through .iplt stubs)
  [ -n "$r" ] && read la ls <<< "$r" && LF="$LF,leaf=0x$la-0x$(printf %x $((0x$la + 0x$ls)))"
  LF="$LF,leafout=$D/leaf-$TAG.txt"
fi
: > "$DATA/log.txt"
env BT3_GS=gpu IW_DATA=$DATA IW_MC=armtest IW_MC_FRESH=1 IW_TASK_NEW=1 "IW_PAD_SEQ=$SEQ" IW_GPU_NULL=1 IW_DMA_COPY=2 \
  IW_DEC_MIN_GAP=1 IW_ARMGATE=$RANGE IW_ARMGATE_WHICH=$WHICH "$@" \
  timeout ${SECS:-7200} "$QEMU" \
  -plugin "$PLUG,lazy=1,on=$ON,off=$OFF,icachesize=32768,iassoc=4,iblksize=32,dcachesize=32768,dassoc=4,dblksize=32,l2=on,l2cachesize=2097152,l2assoc=16,l2blksize=32,evict=lru,cores=1,limit=1$LF" \
  -d plugin -D "$D/cache-$TAG.log" "$BIN" > "$D/run-$TAG.out" 2>&1
cp "$DATA/log.txt" "$D/log-$TAG.txt"
N=$(grep -a "armgate: measured" "$D/log-$TAG.txt" | sed -E 's/.*measured ([0-9]+) drawn and ([0-9]+) undrawn.*/\1 \2/')
echo "$TAG: $(grep -a 'armgate: measured' "$D/log-$TAG.txt")"
[ -z "$N" ] && { echo "$TAG: no measured steps (see $D/log-$TAG.txt, $D/run-$TAG.out)"; exit 1; }
python3 - "$D/cache-$TAG.log" $N "$WHICH" "$HERE" > "$D/report-$TAG.txt" <<'PY'
import sys, re, glob, csv, os
t = open(sys.argv[1]).read(); nd, nu, which, here = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
n = nd if which == 1 else nu if which == 0 else nd + nu
names = {}
for f in glob.glob(os.path.join(here, 'gen-b3', 'code_*.c')):
    for m in re.finditer(r'/\* (\S+)\s+([0-9a-f]{8})-[0-9a-f]{8} \*/\nvoid F_([0-9a-f]{8})\(', open(f).read()):
        names['F_' + m.group(3)] = m.group(1)
idx = os.path.join(here, 'config', 'orig', 'b3_decomp_index.csv')   # (the decompilation's names, by the GH address)
if os.path.exists(idx):
    for r in csv.DictReader(open(idx)):
        names.setdefault('F_' + r['b3gh'], r['name'] + ' (' + r['source'] + ')')
m = re.search(r"iwcache totals: instructions (\d+), L1D misses (\d+), L1I misses (\d+), L2 misses (\d+)", t)
I, d, i, l2 = map(int, m.groups())
est = I + 20 * (d + i - l2) + 120 * l2
print(f"steps measured: {nd} drawn, {nu} undrawn (counted: {n})")
print(f"a step: {I/n/1e6:.2f} M instructions, L1D misses {d/n/1e3:.1f} k, L1I misses {i/n/1e3:.1f} k, L2 misses {l2/n/1e3:.1f} k; model {est/n/1e6:.2f} M cycles = {est/n/444e3:.1f} ms at 444 MHz")
sec = t[t.index("by function"):].splitlines()[1:]
for line in sec[:80]:
    p = line.split()
    if len(p) < 5 or not p[0].isdigit(): continue
    e, dd, ii, ll = map(int, p[:4]); sym = p[4]
    uc = 0
    if len(p) >= 6 and p[4].isdigit():
        uc, sym = int(p[4]), p[5]
    c = e + 20 * (dd + ii - ll) + 120 * ll + uc
    print(f"{c/n/444e3:7.3f} ms {e/n/1e3:9.1f} k instr {dd/n/1e3:6.2f} k L1D {ii/n/1e3:6.2f} k L1I {ll/n/1e3:6.2f} k L2  {sym} {names.get(sym.split('.')[0], '')}")
PY
[ -n "${LEAF:-}" ] && python3 "$HERE/tools/prof/armlines.py" "$BIN" "$D/leaf-$TAG.txt" 40 > "$D/by-caller-$TAG.txt"
head -45 "$D/report-$TAG.txt"
