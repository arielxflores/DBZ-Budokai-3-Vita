#!/bin/bash
# Budokai 3: regenerate gen-b3's VU1 code (vu1_rec.c, vu1_words.c, vu1_native*.c) from SLUS_209.98 and the programs
# the game uploads from its data files (config/b3/vu1extra: vu1_<start>_<hash>.bin, written by a run with
# IW_VU_DUMP=dir or, on the Vita, into ux0:data/b3/vu1dump by any program not compiled). ~30 s.
set -e
cd "$(dirname "$0")/.."
export VU_EXTRA_DIR=config/b3/vu1extra
python3 tools/vu/vurecomp.py SLUS_209.98 gen-b3/vu1_rec.c
python3 tools/vu/vuwords.py SLUS_209.98 gen-b3/vu1_words.c
VUSPLIT=4 python3 tools/vu/vunative.py SLUS_209.98 gen-b3/vu1_native.c > /dev/null
echo "gen-b3: VU1 code regenerated ($(ls $VU_EXTRA_DIR 2>/dev/null | wc -l) programs from the data files)"
