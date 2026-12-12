#!/usr/bin/env bash
# Publishes the Budokai 3 port on GitHub as arielxflores/DBZ-Budokai-3-Vita, from b3-results/publish:
#     bash "/path/to/b3-results/b3publish.sh"
# What it uses (Claude puts the first two there; the screenshots are yours):
#   publish/DBZ-Budokai-3-Vita.bundle   the repository (one commit, made by tools/port/b3_publish.sh)
#   publish/DBZ_Budokai_3_Vita.vpk      the release's package
#   publish/screenshots/title, overworld, fight, controls (a 960 x 544 .jpg as it is; another size or a .png is
#                                       converted, which needs python3-pil)
#                                       the README's four pictures, as the Infinite World repository has them: your
#                                       own, taken on the Vita (PS + START) and copied here
# It makes ~/DBZ-Budokai-3-Vita from the bundle, adds the screenshots, creates the GitHub repository (public) and
# pushes it, then makes the 1.0 release with the package. Needs the GitHub CLI signed in (gh auth login, once).
# Run again once the repository is on GitHub, it adds the bundle's files as a new commit on top of GitHub's history
# (its message: the first argument, if given) and puts the package on the release again. Every commit it makes
# carries Claude as co-author, which GitHub lists among the contributors.
set -eu
R="${B3_RESULTS:-$(cd "$(dirname "$0")" && pwd)}"   # (the folder this script is in)
P="$R/publish"
NAME=DBZ-Budokai-3-Vita
OWNER=arielxflores
[ -f "$P/$NAME.bundle" ] || { echo "missing $P/$NAME.bundle"; exit 1; }
[ -f "$P/DBZ_Budokai_3_Vita.vpk" ] || { echo "missing $P/DBZ_Budokai_3_Vita.vpk"; exit 1; }
command -v gh > /dev/null || { echo "the GitHub CLI is missing: sudo apt install gh, then gh auth login"; exit 1; }
gh auth status > /dev/null 2>&1 || { echo "sign in first: gh auth login"; exit 1; }

# The pictures, made ready before anything else: a 960 x 544 .jpg is used as it is (no Python picture library
# needed); another size, or a .png, is converted, which needs python3-pil.
SHOTS=$(mktemp -d)
python3 - "$P/screenshots" "$SHOTS" <<'PY'
import sys, os, shutil
src, dst = sys.argv[1], sys.argv[2]
def jpeg_size(f):
    d = open(f, 'rb').read(1 << 16)
    if d[:2] != b'\xff\xd8': return None
    i = 2
    while i + 9 <= len(d):
        if d[i] != 0xff: return None
        m = d[i + 1]
        if m == 0xff: i += 1; continue
        if m == 0x01 or 0xd0 <= m <= 0xd9: i += 2; continue
        if m in (0xc0, 0xc1, 0xc2, 0xc3, 0xc5, 0xc6, 0xc7, 0xc9, 0xca, 0xcb, 0xcd, 0xce, 0xcf):
            return (d[i + 7] << 8 | d[i + 8], d[i + 5] << 8 | d[i + 6])
        i += 2 + (d[i + 2] << 8 | d[i + 3])
    return None
for n in ('title', 'overworld', 'fight', 'controls'):
    f = next((os.path.join(src, n + e) for e in ('.jpg', '.jpeg', '.png') if os.path.exists(os.path.join(src, n + e))), None)
    if f is None:
        sys.exit(f"missing {os.path.join(src, n)}.jpg (or .png): your own picture, named {n}")
    if f.endswith(('.jpg', '.jpeg')) and jpeg_size(f) == (960, 544):
        shutil.copy(f, os.path.join(dst, n + '.jpg'))
        print('screenshot', n, '960 x 544')
        continue
    try:
        from PIL import Image
    except ImportError:
        sys.exit(f"{f}: not a 960 x 544 .jpg; converting it needs Python's picture library: sudo apt install python3-pil")
    im = Image.open(f).convert('RGB')
    w, h = im.size
    if w * 544 != h * 960:                  # another shape: the middle of it, at 960:544, not stretched
        cw, ch = (round(h * 960 / 544), h) if w * 544 > h * 960 else (w, round(w * 544 / 960))
        x, y = (w - cw) // 2, (h - ch) // 2
        im = im.crop((x, y, x + cw, y + ch))
    if im.size != (960, 544):
        im = im.resize((960, 544), Image.LANCZOS)
    im.save(os.path.join(dst, n + '.jpg'), quality=90)
    print('screenshot', n, '960 x 544 (converted)')
PY

D="$HOME/$NAME"
GH="https://github.com/$OWNER/$NAME.git"
AUTHOR=(-c user.name="$OWNER" -c user.email="59953353+$OWNER@users.noreply.github.com")
CLAUDE="Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"   # (Claude in the repository's contributors)
if gh repo view "$OWNER/$NAME" > /dev/null 2>&1; then
  # Published already: GitHub's history kept as it is, the bundle's files put on top of it as a new commit.
  ONLINE=1
  [ -d "$D/.git" ] || git clone -q "$GH" "$D"
  cd "$D"
  git remote remove origin 2> /dev/null || true
  git remote add origin "$GH"
  git fetch -q origin main
  git checkout -q -B main origin/main
  git reset -q --hard origin/main
  git fetch -q "$P/$NAME.bundle" main
  git read-tree -u --reset FETCH_HEAD    # the files as the bundle has them (the screenshots put back below)
  MSG=${1:-"Brought up to date with the port's source"}
else
  ONLINE=0
  if [ ! -d "$D/.git" ]; then
    git clone -q -b main "$P/$NAME.bundle" "$D"
  else                                   # an earlier run that stopped before pushing: brought back to the bundle
    git -C "$D" fetch -q "$P/$NAME.bundle" main
    git -C "$D" checkout -q -B main FETCH_HEAD
    git -C "$D" reset -q --hard FETCH_HEAD
  fi
  cd "$D"
  git remote remove origin 2> /dev/null || true   # (a clone's origin is the bundle; gh repo create adds GitHub's)
  MSG="1.0: the screenshots"
fi
mkdir -p docs/screenshots
mv "$SHOTS"/*.jpg docs/screenshots/
rmdir "$SHOTS"
git add -A
git diff --cached --quiet || git "${AUTHOR[@]}" commit -q -m "$MSG" -m "$CLAUDE"

if [ "$ONLINE" = 1 ]; then
  git push -u origin main
else
  gh repo create "$OWNER/$NAME" --public \
    --description "Dragon Ball Z: Budokai 3 for the PS Vita: a native port (the game's executable recompiled), no game data included" \
    --source . --remote origin --push
fi
gh repo edit "$OWNER/$NAME" --add-topic ps-vita --add-topic vita-homebrew --add-topic dragon-ball-z > /dev/null 2>&1 || true

NOTES=$(mktemp)
awk '/^## 1.0/{on=1; next} /^## /{if(on) exit} on' CHANGELOG.md > "$NOTES"
if gh release view v1.0 -R "$OWNER/$NAME" > /dev/null 2>&1; then
  gh release upload v1.0 "$P/DBZ_Budokai_3_Vita.vpk" --clobber -R "$OWNER/$NAME"
else
  gh release create v1.0 "$P/DBZ_Budokai_3_Vita.vpk" -R "$OWNER/$NAME" --title "1.0" --notes-file "$NOTES"
fi
rm -f "$NOTES"
echo
echo "== Published: https://github.com/$OWNER/$NAME (release v1.0 with DBZ_Budokai_3_Vita.vpk)"
