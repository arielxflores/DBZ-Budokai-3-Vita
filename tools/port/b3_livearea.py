#!/usr/bin/env python3
"""b3_livearea.py: Budokai 3's LiveArea and boot pictures (vita/b3/sce_sys/livearea/contents, vita/b3/sce_sys/pic0.png,
vita/b3/boot.z). The user's own, not made here: template.xml and frame1.png (LiveArea Designer, style ad0: the Budokai 3
logo as the start item, 328 x 221 full colour, as Infinite World's frame1 is; the template's content-rev raised to 3 so
an installed copy reads it again; their designer files kept in tools/replace/b3in/la/designer). Made here:

  bg0.png      the user's picture (tools/replace/b3in/la/b3_bg2_1.jpg, 1210 x 720), 840 x 500, 8-bit
  (no startup.png since build 15: ad0 has no gate, and the one made here held the game's own title logo)
  pic0.png     the system's splash (960 x 544, 8-bit) and boot.z the same picture in full colour (960 x 544 RGBA, zlib:
  boot.z       the port's own boot picture, plat_vita.c): the LiveArea's background alone, scaled to cover the screen
               (the user's choice: no logo on it)

(icon0.png is the user's own picture, resized.)

usage (from the repository's top; -P: tools/port/dis.py hides Python's own): python3 -P tools/port/b3_livearea.py [out dir] [look.png]"""
import re
import zlib
import os
import sys
import numpy as np
from PIL import Image
import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, '..', 'replace', 'b3in')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', '..', 'vita', 'b3', 'sce_sys', 'livearea', 'contents')


def to8(im, seed=1):
    """256 colours by k-means over the picture's pixels (smoother skies than median cut), Floyd-Steinberg"""
    im = im.convert('RGB')
    a = np.asarray(im).reshape(-1, 3).astype(np.float32)
    s = a[np.random.default_rng(seed).choice(len(a), min(len(a), 120000), replace=False)]
    cv2.setRNGSeed(seed)
    _, _, c = cv2.kmeans(s, 256, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.2), 3,
                         cv2.KMEANS_PP_CENTERS)
    pal = Image.new('P', (1, 1))
    pal.putpalette(np.clip(np.round(c), 0, 255).astype(np.uint8).reshape(-1).tolist())
    return im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG)


src = Image.open(os.path.join(IN, 'la', 'b3_bg2_1.jpg')).convert('RGB')
W, H = src.size                                     # 1210 x 720: 840 x 500's shape (within a pixel)
ch = round(W * 500 / 840)
top = (H - ch) // 2
to8(src.crop((0, top, W, top + ch)).resize((840, 500), Image.LANCZOS)).save(os.path.join(OUT, 'bg0.png'), optimize=True)

# where the LiveArea puts frame1's picture on the 840 x 500 card, as LiveArea Designer reckons it (its
# template-slots.mjs, from the Vita's own layout hints): ad0's frame1 is 840 x 414 centred at (0, -43) from the card's
# middle, y up; the template's x / y move the picture's middle from the frame's
LA = os.path.join(HERE, '..', '..', 'vita', 'b3', 'sce_sys', 'livearea', 'contents')
xml = open(os.path.join(LA, 'template.xml')).read()
assert 'style="ad0"' in xml, 'b3_livearea.py knows ad0\'s frame1 alone'
im_tag = re.search(r'<frame id="frame1".*?<image ([^>]*)>', xml, re.S).group(1)
at = dict(re.findall(r'(\w+)="(-?\d+)"', im_tag))
fw, fh, fx, fy = int(at['width']), int(at['height']), int(at['x']), int(at['y'])
logo1 = Image.open(os.path.join(LA, 'frame1.png')).convert('RGBA')
assert logo1.size == (fw, fh)
card_x = 420 + (fx + 0) - -(-fw // 2)                 # (the picture's top left on the card)
card_y = 250 - -(-fh // 2) - (fy + -43)

# the boot pictures: the LiveArea's background alone (the user's choice, no logo), the source picture to 960 wide (it
# is a little taller than 544) and its middle 544 rows
ps = src.resize((960, round(H * 960 / W)), Image.LANCZOS)
cy = (ps.height - 544) // 2
pic = ps.crop((0, cy, 960, cy + 544)).convert('RGBA')
open(os.path.join(OUT, '..', '..', '..', 'boot.z') if len(sys.argv) <= 1 else os.path.join(OUT, 'boot.z'), 'wb').write(
    zlib.compress(pic.tobytes(), 9))
p8 = to8(pic)
p8.save(os.path.join(OUT, '..', '..', 'pic0.png') if len(sys.argv) <= 1 else os.path.join(OUT, 'pic0.png'), optimize=True)
print('logo on the card at (%d, %d), %d x %d; boot pictures cut from row %d of %d' % (card_x, card_y, fw, fh, cy, ps.height))

if len(sys.argv) > 2:   # a look: the LiveArea as LiveArea Designer draws it (the card at (60, 44) of the screen)
    v = Image.new('RGBA', (960, 544), (20, 20, 20, 255))
    v.paste(Image.open(os.path.join(OUT, 'bg0.png')).convert('RGBA'), (60, 44))
    v.alpha_composite(logo1, (60 + card_x, 44 + card_y))
    v.convert('RGB').save(sys.argv[2])
for n in ('bg0.png',):
    im = Image.open(os.path.join(OUT, n))
    print(n, im.size, im.mode, os.path.getsize(os.path.join(OUT, n)), 'bytes')
print('pic0.png', p8.size, p8.mode, len(p8.getpalette()) // 3, 'colours')
