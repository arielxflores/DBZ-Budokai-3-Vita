#!/bin/bash
# Budokai 3: regenerate gen-b3 (the recompiled game code) from SLUS_209.98 (make GAME=b3 ...).
# The function map: tools/port/find_funcs.py (no Ghidra project for this game), names carried over from Infinite
# World by tools/port/match_funcs.py; config/b3/: the HLE table, the runtime's names, the pointer-only entries
# (tools/port/port_config.py, fnptrs.py). Written to gen-b3.new first; only the files whose text changed are copied
# into gen-b3, so make rebuilds those alone. (Infinite World build 221 / 226: --merge-tails, --cs-elide, --sp-names)
set -e
cd "$(dirname "$0")/.."
rm -rf gen-b3.new && mkdir -p gen-b3.new gen-b3
cp gen-b3/vu1_*.c gen-b3/vu1_*.h gen-b3.new/ 2>/dev/null || true
(cd tools/iwrecomp && python3 emit.py ../../SLUS_209.98 ../../b3_funcs.csv ../../gen-b3.new --hle ../../config/b3/hle.txt \
    --names ../../config/b3/names.txt --files 96 --entries ../../config/b3/entries.txt --boot SLUS_209.98 --text-end 321900 --merge-tails --cs-elide --sp-names)
n=0
for f in gen-b3.new/*; do
  b=gen-b3/$(basename "$f")
  if ! cmp -s "$f" "$b"; then cp "$f" "$b"; n=$((n + 1)); fi
done
rm -rf gen-b3.new
echo "gen-b3: $n files changed"
