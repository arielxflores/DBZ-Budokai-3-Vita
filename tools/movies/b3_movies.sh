#!/bin/bash
# Budokai 3's movies (MPEG-1 + ADX, Sofdec's SFD) to MP4 (H.264 + AAC) for the Vita's hardware decoder (B3 build 12):
#     tools/movies/b3_movies.sh <disc.pak or the .iso> <out folder>
# runtime/movie.c plays a copy in place of the game's Sofdec when one is there (ux0:data/b3/movies):
#   /USR/OPENING.SFD   the opening (512 x 448, 30 pictures a second, ~95 s)  -> OPENING.mp4
#   /USR/ENDING00.SFD  the ending's (224 x 224, ~231 s)                       -> ENDING00.mp4
#   /USR/DBZ2OPUS.SFD, DBZ2OPEU.SFD  Budokai 2's opening (the bonus for its save) -> DBZ2OPUS.mp4, DBZ2OPEU.mp4
#   DATA_CMN.AFS (the game's AFS partition 0) 3963: the first logo (512 x 448, ~4 s, with sound) -> AFS0_3963.mp4
#                3970-3982: the stage previews (224 x 224, ~11 s, no sound) -> AFS0_<n>.mp4
# Made from the user's own disc; the copies are the game's, kept out of the repository (b3-results/movies on the PC).
set -e
DISC=$1; OUT=$2
[ -f "$DISC" ] && [ -n "$OUT" ] || { echo "usage: $0 <disc.pak or .iso> <out folder>"; exit 1; }
HERE="$(cd "$(dirname "$0")" && pwd)"
TMP=$(mktemp -d)
mkdir -p "$OUT"
python3 -P - "$DISC" "$TMP" "$HERE/../replace" <<'PY'
import sys, struct
sys.path.insert(0, sys.argv[3])
import pakdisc
d = pakdisc.Disc(sys.argv[1]); tmp = sys.argv[2]
for n in ('OPENING', 'ENDING00', 'DBZ2OPUS', 'DBZ2OPEU'):
    lba, size = d.file('/USR/%s.SFD' % n)
    open('%s/%s.sfd' % (tmp, n), 'wb').write(d.read(lba, size))
lba, size = d.file('/USR/DATA_CMN.AFS')
n = struct.unpack_from('<I', d.read(lba, 8), 4)[0]
tbl = d.read(lba, 8 + 8 * n)
for k in [3963] + list(range(3970, 3983)):
    o, s = struct.unpack_from('<II', tbl, 8 + 8 * k)
    data = d.read(lba + o // 2048, s + o % 2048)[o % 2048:]
    assert data[:4] == b'\0\0\1\xba', k
    open('%s/AFS0_%d.sfd' % (tmp, k), 'wb').write(data[:s])
PY
V="-c:v libx264 -preset medium -crf 20 -maxrate 4000k -bufsize 8000k -pix_fmt yuv420p -profile:v main -level 3.1 -r 30 -vsync cfr"
A="-c:a aac -b:a 160k -ac 2 -ar 48000"
for f in "$TMP"/*.sfd; do
  b=$(basename "$f" .sfd)
  if ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$f" | grep -q .; then
    ffmpeg -nostdin -hide_banner -loglevel error -y -i "$f" -map 0:v:0 -map 0:a:0 $V $A -movflags +faststart "$OUT/$b.mp4"
  else
    ffmpeg -nostdin -hide_banner -loglevel error -y -i "$f" -map 0:v:0 -an $V -movflags +faststart "$OUT/$b.mp4"
  fi
  echo "$b.mp4 $(stat -c %s "$OUT/$b.mp4")"
done
rm -rf "$TMP"
