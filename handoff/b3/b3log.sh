#!/usr/bin/env bash
# Fetches the game's log (its last run) and the newest crash dump from the Vita into test-<N>:
#     bash b3log.sh <build number>
# (for when a test round stopped before fetching them, e.g. after a crash)
set -u
N="${1:-}"
[ -z "$N" ] && { echo "give the build number, e.g. bash b3log.sh 18"; exit 1; }
R="${B3_RESULTS:-$(cd "$(dirname "$0")" && pwd)}"   # (the folder this script is in)
cd ~/vita-agent-use || { echo "no ~/vita-agent-use"; exit 1; }
VA="python3 client/vita_agent.py"
OUT="$R/test-$N"
mkdir -p "$OUT"
$VA session recover >/dev/null 2>&1
$VA fs download ux0:data/b3/log.txt "$OUT/log-full.txt" | tail -1
python3 - "$OUT/log-full.txt" "$OUT/log-$N.txt" <<'PY'
import sys
lines = open(sys.argv[1], errors="replace").read().split("\n")
start = max([i for i, l in enumerate(lines) if "new run" in l] or [0])
open(sys.argv[2], "w").write("\n".join(lines[start:]))
PY
rm -f "$OUT/log-full.txt"
# (diagnostics the game may leave: a movie picture's memory)
$VA fs download ux0:data/b3/movieframe.bin "$OUT/movieframe.bin" >/dev/null 2>&1 || rm -f "$OUT/movieframe.bin"
# crash dumps (the system writes ux0:data/*.psp2dmp when an application crashes)
$VA fs list ux0:data > "$OUT/data-list.json" 2>&1
DMP=$(python3 - "$OUT/data-list.json" <<'PY'
import json, sys
best = None
for line in open(sys.argv[1], errors="replace"):
    try: j = json.loads(line)
    except Exception: continue
    for e in (j.get("result") or {}).get("entries", []):
        n = e.get("name", "")
        if n.endswith(".psp2dmp") and (best is None or e.get("modified", "") > best[1]):
            best = (n, e.get("modified", ""))
print(best[0] if best else "")
PY
)
if [ -n "$DMP" ] && ls "$R"/test-*/"$DMP" >/dev/null 2>&1 && [ ! -f "$OUT/$DMP" ]; then
  echo "no new crash dump (the newest, $DMP, is from an earlier round)"
elif [ -n "$DMP" ]; then
  echo "crash dump: $DMP"
  $VA fs download "ux0:data/$DMP" "$OUT/$DMP" | tail -1
else
  echo "no crash dump in ux0:data"
fi
cd "$R" && rm -f "test-$N.zip" && python3 -c "import shutil; shutil.make_archive('test-$N', 'zip', 'test-$N')"
echo "done: $OUT"
