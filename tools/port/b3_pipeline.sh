#!/bin/bash
# Budokai 3: the whole port configuration from SLUS_209.98 and Infinite World's map, then gen-b3:
#   find_funcs -> match_funcs (IW names) -> data_map -> port_config (config/b3/hle.txt, names.txt) -> fnptrs
#   (config/b3/entries.txt) -> regen_b3.sh. Run from the repository's top folder.
set -e
python3 tools/port/find_funcs.py SLUS_209.98 321900 b3_funcs_raw.csv
python3 tools/port/match_funcs.py SLUS_218.42 iw_funcs_usa.csv SLUS_209.98 b3_funcs_raw.csv config/iw2b3_funcs.map b3_funcs.csv
python3 tools/port/data_map.py SLUS_218.42 iw_funcs_usa.csv SLUS_209.98 b3_funcs_raw.csv config/iw2b3_funcs.map config/iw2b3_data.map
python3 tools/port/port_config.py
{ echo '# functions reached only through pointers (tools/port/fnptrs.py on SLUS_209.98)'; python3 tools/port/fnptrs.py SLUS_209.98 b3_funcs.csv 321900; } > config/b3/entries.txt
bash tools/regen_b3.sh
