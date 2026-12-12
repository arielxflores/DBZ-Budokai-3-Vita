#!/bin/bash
# b3_publish.sh <out dir>: the Budokai 3 repository as it is published (github.com/arielxflores/DBZ-Budokai-3-Vita),
# made from this branch's last commit: Budokai 3's README, CHANGELOG and THIRD_PARTY at the top (docs/b3), GAME=b3
# the Makefile's default; left out: Infinite World's own notes and screenshots, and the lists made with the help of
# the Budokai 3 decompilation (config/orig: a reference only, none of it used by the build). One commit on main,
# written as <out dir>/DBZ-Budokai-3-Vita.bundle for handoff/b3/b3publish.sh (the user's PC: the screenshots added,
# then pushed). The game's own files are not in the branch (.gitignore), so not in this either: checked below.
set -e
OUT=$(realpath "${1:?give the output folder}")
TOP=$(cd "$(dirname "$0")/../.." && pwd)
REPO="$OUT/DBZ-Budokai-3-Vita"
rm -rf "${REPO:?}"
mkdir -p "$REPO"
(cd "$TOP" && git archive HEAD) | tar -x -C "$REPO"
cd "$REPO"
cp docs/b3/README.md README.md
cp docs/b3/CHANGELOG.md CHANGELOG.md
cp docs/b3/THIRD_PARTY.md THIRD_PARTY.md
rm -rf docs/b3 config/orig config/orig2b3_funcs.map NEXT.md
rm -f docs/screenshots/*.jpg          # (Infinite World's; Budokai 3's added by b3publish.sh)
sed -i 's/^GAME ?= iw$/GAME ?= b3/' Makefile
grep -q '^GAME ?= b3$' Makefile
# (the test scripts name this PC's folders: made general, as the Infinite World repository's are: the results folder
#  the script's own (B3_RESULTS= another), the Windows home WIN_HOME)
python3 - handoff/b3/*.sh <<'PY'
import re, sys
for p in sys.argv[1:]:
    s = open(p).read()
    s = re.sub(r'R="/mnt/c/Users/[^"/]+/[^"]*/b3-results"', 'R="${B3_RESULTS:-$(cd "$(dirname "$0")" && pwd)}"   # (the folder this script is in)', s)
    out = []
    for line in s.split('\n'):
        if line.lstrip().startswith('#'):
            line = re.sub(r'/mnt/c/Users/[^/"$<]+/[^"]*/b3-results', '/path/to/b3-results', line)
            line = re.sub(r'/mnt/c/Users/[^/"$<]+', '/mnt/c/Users/<you>', line)
        else:
            line = re.sub(r'/mnt/c/Users/[^/"$<]+', '${WIN_HOME}', line)
        out.append(line)
    s = '\n'.join(out)
    if '${WIN_HOME}' in s:
        s = s.replace('\nset ', '\nWIN_HOME="${WIN_HOME:-/mnt/c/Users/$USER}"   # (your Windows home folder, as WSL sees it)\nset ', 1)
    open(p, 'w').write(s)
PY
! grep -rlE '/mnt/c/Users/[A-Za-z0-9_.-]+/' . --exclude-dir=.git | grep . || { echo "b3_publish: a personal path is left"; exit 1; }
for f in handoff/b3/*.sh; do bash -n "$f"; done
# (nothing of the game's: its executables, the recompiled code, the pictures and programs taken from its files)
for p in SLUS_209.98 SLUS_218.42 SLES_553.47 gen-b3 gen-usa tools/replace/b3in config/b3/vu1extra; do
  [ ! -e "$p" ] || { echo "b3_publish: $p is in the tree"; exit 1; }
done
if find . -iname '*.iso' -o -iname '*.sfd' -o -iname '*.afs' -o -iname 'disc.pak*' | grep -q .; then
  echo "b3_publish: game files in the tree"; exit 1
fi
git init -q -b main
git add -A
git -c user.name=arielxflores -c user.email=59953353+arielxflores@users.noreply.github.com commit -q \
  -m "1.0: the first release" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git bundle create "$OUT/DBZ-Budokai-3-Vita.bundle" main 2>&1 | tail -1
echo "b3_publish: $(git ls-files | wc -l) files, $(du -sh "$OUT/DBZ-Budokai-3-Vita.bundle" | cut -f1) bundle"
