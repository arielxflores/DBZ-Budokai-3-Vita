#!/bin/bash
# tools/vu/harness.sh dump.bin [repeat]: build the VU harness for ARM (as the Vita build: Cortex-A9, NEON) and run
# it under qemu-arm. Needs gcc-arm-linux-gnueabihf and qemu-user. VU_SRC: another compiled-programs file;
# VU_CFLAGS: extra flags for it; OUT: the binary's name; NORUN=1: build only; REUSE=1: keep the programs' objects.
set -e
cd "$(dirname "$0")/../.."
B=build/vuharness
OUT=${OUT:-vuharness}
mkdir -p $B
# (CC: the compiler, e.g. "clang --target=arm-linux-gnueabihf" with LDX=-fuse-ld=lld; GEN: the generated code's folder, gen-b3 for Budokai 3)
CC=${CC:-arm-linux-gnueabihf-gcc}
GEN=${GEN:-gen-usa}
CF="-std=gnu11 -O2 -fno-strict-aliasing -mcpu=cortex-a9 -mfpu=neon -mfloat-abi=hard -mthumb -Iruntime -Iruntime/gsref -I$GEN -DIW_GSREF -w"
# (REUSE=1: the compiled programs' objects as they are, only the harness itself rebuilt)
[ -n "$REUSE" ] && [ -f $B/$OUT-rec.o ] || $CC $CF -funsafe-math-optimizations ${VU_CFLAGS} -c ${VU_SRC:-$GEN/vu1_rec.c} -o $B/$OUT-rec.o
[ -n "$REUSE" ] && [ -f $B/$OUT-native.o ] || $CC $CF -funsafe-math-optimizations ${VU_CFLAGS} -c ${VU_NATIVE_SRC:-$GEN/vu1_native.c} -o $B/$OUT-native.o
# (the parts of a split one: VUSPLIT, tools/vu/vunative.py)
NS=${VU_NATIVE_SRC:-$GEN/vu1_native.c}
PARTS=""
for p in ${NS%.c}_p*.c; do
    [ -f "$p" ] || continue
    o=$B/$OUT-$(basename ${p%.c}).o
    [ -n "$REUSE" ] && [ -f $o ] || $CC $CF -funsafe-math-optimizations ${VU_CFLAGS} -c $p -o $o
    PARTS="$PARTS $o"
done
$CC $CF -c tools/vu/vuharness.c -o $B/vuharness.o
$CC $CF -c tools/vu/harness_stubs.c -o $B/harness_stubs.o
$CC ${LDX:-} -static -o $B/$OUT $B/vuharness.o $B/harness_stubs.o $B/$OUT-rec.o $B/$OUT-native.o $PARTS -lm
[ -n "$NORUN" ] || ${QEMU:-qemu-arm} $B/$OUT "$@"
