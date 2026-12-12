#!/usr/bin/env python3
"""Budokai 3's Vita Settings page's words (build 13, as vspage.py makes Infinite World's): every row, value, section
and help line the page shows (ux.c / ux_b3opt.h), drawn here once in lettering made to look like the Settings panel's
own (its Screen page: rounded heavy letters, a lime-green fill for the rows, teal for the values, each under a black
outline and a pale ring; the game dims the rows not chosen, ux.c does the same to ours), and the Controls page's
L2 / R2 row in that page's look, into one picture of ours (runtime/vspage_atlas_b3.h: a PNG and where each word lies
in it). Nothing of the game's is in it: the fonts are Nunito Black and Liberation Sans (SIL Open Font License), the
colours and sizes measured from the PC build's pictures of the pages (960 x 544).

    python3 tools/replace/b3_vspage.py [preview.png]

The help lines are set at run time from their letters (as vspage.py's): Liberation Sans widened to the cat's bubble's
lettering (its capitals 15 pixels tall, its letters wide and set apart: "Change the brightness of the monitor" 529
pixels across)."""
import io, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NUNITO = os.path.join(HERE, 'fonts', 'nunito-latin-900-normal.woff')
SANS = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
S = 4

SECTIONS = ['Display', 'Extras', 'Player 1 (you)', 'Player 2']
ROWS = ['Menus', 'Fight HUD', 'Fight frame rate', 'Resolution', 'Hyper Mode glow', 'Screen', 'Unlock all capsules',
        'Health', 'Ki', 'Fatigue', 'Recovery from fatigue', 'Ultimate Body', 'Speed']
VALUES = ['Stretched', '4:3 borders', '4:3 black bars', 'At the sides', 'In the middle', 'Off', 'On',
          '100%', '90%', '80%', '70%', 'Up to 60', 'Even',
          'Normal', 'Infinite', 'One hit KOs', 'Heal past the bars', 'None', 'Never changes alone', 'Never tired',
          'Tired after a hit', 'At once', 'Fast', 'Very fast']
HELP = {
    'menus:0': ['The menus fill the 16:9 screen.', 'Fights and films are always 16:9.'],
    'menus:1': ['The menus in 4:3 with gold borders.', 'Your own: ux0:data/b3/bars'],
    'menus:2': ['The menus in 4:3 with', 'black bars at the sides.'],
    'hud:0': ['The fight HUD unstretched,', 'each part at its side.'],
    'hud:1': ['The fight HUD unstretched,', 'in the middle, as on 4:3.'],
    'hud:2': ['The fight HUD stretched', 'across the screen.'],
    'res:0': ['Drawn at the full 960 x 544.', 'A change takes effect next start.'],
    'res:1': ['Drawn at fewer pixels, softer.', 'A change takes effect next start.'],
    'pace:0': ['Fights as fast as the Vita draws', 'them, up to 60 a second.'],
    'pace:1': ['An even pace in fights: 60 where', 'the Vita keeps up, else 30.'],
    'touch:0': ['L2 and R2 on the rear touch pad:', 'its left half L2, its right half R2.'],
    'touch:1': ['L2 and R2 on the screen: its left', 'half L2, its right half R2.'],
    # (the Controls page's bubble is narrower: three shorter lines)
    'ctltouch:0': ['L2 and R2 on the rear touch', 'pad: its left half L2,', 'its right half R2.'],
    'ctltouch:1': ['L2 and R2 on the screen:', 'its left half L2,', 'its right half R2.'],
    'hyper_glow:0': ['On: the red glow over a fighter', 'in Hyper Mode, as in the game.'],
    'hyper_glow:1': ['Off: no red glow in Hyper Mode,', 'only the aura.'],
    'gamescreen': ['Press X for the game\'s own page:', 'Brightness Control, Screen Adjust.'],
    'unlock_capsules': ['Every capsule, 9 of each.', 'Save in Settings to keep them.'],
    'health': ['Infinite, one hit KOs, or healing', 'past the bars the fight began with.'],
    'ki': ['Infinite, none at all, or ki that', 'never charges or fades by itself.'],
    'fatigue': ['Never tired from hits and teleports,', 'or tired after a single hit.'],
    'recover': ['At once: a tired fighter is', 'straight back to fighting.'],
    'body': ['Normal hits never stagger', 'the fighter, all fight long.'],
    'speed': ['How fast the fighter moves:', '1.5 or 2 times.'],
    'section': ['Up and Down: a setting.', 'Left and Right: change it. O: back.'],
    'vita': ['Settings for the PS Vita: the menus,', 'the HUD, extras and cheats.'],
}


def text_mask(text, cap, squeeze=1.0, ref='H'):
    f = ImageFont.truetype(NUNITO, 200)
    bb = f.getbbox(ref)
    size = int(round(200 * cap * S / (bb[3] - bb[1])))
    f = ImageFont.truetype(NUNITO, size)
    bb = f.getbbox(text)
    asc = f.getbbox(ref)
    pad = 24 * S
    w, h = bb[2] - bb[0] + 2 * pad, int((asc[3] - asc[1]) * 1.6) + 2 * pad
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((pad - bb[0], pad - asc[1]), text, font=f, fill=255)
    if squeeze != 1.0:
        im = im.resize((int(round(w * squeeze)), h), Image.LANCZOS)
    return np.asarray(im).astype(np.float64) / 255.0, pad


def styled(text, cap, top, bottom, outline, outline_col, ring, ring_col, squeeze=1.0):
    """the fill's gradient over the capitals, a black outline, a pale ring round it (ring_col with its alpha)"""
    a, captop = text_mask(text, cap, squeeze)
    F = a > 0.5
    d = ndimage.distance_transform_edt(~F) / S
    h, w = a.shape
    img = np.zeros((h, w, 4))
    t = np.clip((np.arange(h) - captop) / max(cap * S, 1), 0, 1)[:, None]
    top, bottom = np.asarray(top) / 255.0, np.asarray(bottom) / 255.0
    fill = top[None, None, :] * (1 - t[..., None]) + bottom[None, None, :] * t[..., None]
    img[..., :3] = np.where(F[..., None], np.broadcast_to(fill, (h, w, 3)), 0)
    img[..., 3] = F
    O = (~F) & (d <= outline)
    img[O, :3] = np.asarray(outline_col) / 255.0
    img[O, 3] = 1.0
    R = (~F) & (d > outline) & (d <= outline + ring)
    img[R, :3] = np.asarray(ring_col[:3]) / 255.0
    img[R, 3] = ring_col[3]
    pm = img.copy()
    pm[..., :3] *= pm[..., 3:4]
    hh, ww = h // S * S, w // S * S
    pm = pm[:hh, :ww].reshape(hh // S, S, ww // S, S, 4).mean((1, 3))
    al = pm[..., 3:4]
    rgb = np.where(al > 0, pm[..., :3] / np.maximum(al, 1e-6), 0)
    out = np.concatenate([rgb, al], -1)
    nz = np.where(out[..., 3] > 0.01)
    cc = captop / S + cap / 2.0
    y0, y1, x0, x1 = int(round(cc - cap)), int(round(cc + cap)), nz[1].min(), nz[1].max() + 1
    assert y0 >= 0 and y0 <= nz[0].min() and y1 >= nz[0].max() + 1, text
    return (np.clip(out[y0:y1, x0:x1], 0, 1) * 255 + 0.5).astype(np.uint8)


# the help lines' lettering: Liberation Sans, its capitals CAPH pixels tall, widened by WIDE, its letters SPACE pixels
# further apart than the font sets them, a little heavier (HEAVY pixels)
CAPH, WIDE, SPACE, HEAVY = 15.0, 1.28, 1.95, 0.35


def help_font():
    f = ImageFont.truetype(SANS, 200)
    bb = f.getbbox('H')
    size = int(round(200 * CAPH * S / (bb[3] - bb[1])))
    return ImageFont.truetype(SANS, size)


def help_glyph(ch, phase):
    """one letter of the help lines at a pen phase / 4 of a pixel on: its pixels (32 rows round the capitals' middle,
    alpha only) and its left column's offset from the pen"""
    f = help_font()
    bb = f.getbbox('H')
    pad = 8 * S
    pen = (9 + phase / 4.0) * S / WIDE
    w, h = int(f.getlength(ch)) + 2 * pad + 4 * S, int(f.size * 1.5) + 8 * S
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).text((pen, 8 * S), ch, font=f, fill=255)
    a = np.asarray(im) > 127
    if not a.any():
        return None, 0
    a = ndimage.distance_transform_edt(~a) / S <= HEAVY
    a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((int(w * WIDE), h), Image.LANCZOS)) / 255.0
    h2, w2 = a.shape
    hh, ww = h2 // S * S, w2 // S * S
    cov = a[:hh, :ww].reshape(hh // S, S, ww // S, S).mean((1, 3))
    cc = (8 * S + (bb[1] + bb[3]) / 2.0) / S
    y0 = int(round(cc - 16))
    cov = cov[y0:y0 + 32]
    cols = np.where(cov.max(0) > 0.01)[0]
    x0 = cols[0]
    cov = cov[:, x0:cols[-1] + 1]
    out = np.zeros(cov.shape + (4,), dtype=np.uint8)
    out[..., 3] = (np.clip(cov, 0, 1) * 255 + 0.5).astype(np.uint8)
    return out, int(x0) - 9


def help_advance(ch):
    """the pen's move after a letter, in 64ths of a pixel"""
    return int(round((help_font().getlength(ch) / S * WIDE + SPACE) * 64))


ROW = dict(top=(206, 242, 142), bottom=(118, 186, 52), outline=1.8, outline_col=(10, 14, 6), ring=1.2,
           ring_col=(214, 226, 178, 0.85))
VALUE = dict(top=(46, 186, 176), bottom=(0, 112, 104), outline=1.8, outline_col=(0, 8, 8), ring=1.2,
             ring_col=(150, 162, 140, 0.75))
SECTION = dict(top=(252, 226, 120), bottom=(222, 160, 48), outline=1.8, outline_col=(24, 12, 4), ring=1.2,
               ring_col=(236, 226, 190, 0.8))
entries = []
for t in SECTIONS:
    entries.append(('section:' + t, styled(t, 16.0, **SECTION)))
for t in ROWS:
    entries.append(('row:' + t, styled(t, 17.5, **ROW)))
for t in VALUES:
    entries.append(('value:' + t, styled(t, 16.5, **VALUE)))
for k in ('<', '>'):
    entries.append(('arrow:' + k, styled(k, 16.5, **VALUE)))
# the Controls page's row: its label as the page's chosen label ("Vibration": pale green, a dark outline), its values as
# the page's chosen value ("ON": bright teal, a dark outline, a pale ring)
entries.append(('ctl:L2 / R2', styled('L2 / R2', 16.0, top=(216, 232, 180), bottom=(160, 198, 112), outline=1.8,
                                      outline_col=(22, 28, 14), ring=0.8, ring_col=(150, 170, 110, 0.5))))
for t in ('REAR', 'FRONT'):   # (lit: the chosen row's, "ON"; the game halves both for its rows not chosen, as vp_put's dim)
    entries.append(('ctl:' + t, styled(t, 15.5, top=(70, 214, 228), bottom=(0, 142, 166), outline=1.6,
                                       outline_col=(0, 8, 18), ring=1.6, ring_col=(240, 242, 210, 0.95))))
glyphs = {}
for c in range(32, 127):
    for ph in range(4):
        im, ox = help_glyph(chr(c), ph)
        glyphs[(c, ph)] = ox
        if im is not None:
            entries.append(('glyph:%d:%d' % (c, ph), im))

W = 1024
x = y = rowh = 0
places = []
for key, im in entries:
    h, w = im.shape[:2]
    if x + w > W:
        x, y, rowh = 0, y + rowh + 1, 0
    places.append((key, x, y, w, h))
    x += w + 1
    rowh = max(rowh, h)
H = y + rowh
atlas = np.zeros((H, W, 4), dtype=np.uint8)
for (key, im), (_, px, py, w, h) in zip(entries, places):
    atlas[py:py + h, px:px + w] = im
buf = io.BytesIO()
Image.fromarray(atlas, 'RGBA').quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(buf, 'PNG', optimize=True)
png = buf.getvalue()
out = ['/* made by tools/replace/b3_vspage.py: do not edit. Budokai 3\'s Vita Settings page\'s words, ours (Nunito Black,',
       '   Liberation Sans: SIL Open Font License), in a %d x %d picture: a PNG, and where each word lies in it. */' % (W, H),
       'static const unsigned char k_vsp_png[%d] = {' % len(png)]
for i in range(0, len(png), 24):
    out.append('    ' + ','.join('%d' % b for b in png[i:i + 24]) + ',')
out.append('};')
out.append('typedef struct { const char *key; unsigned short x, y, w, h; } VspWord;')
out.append('static const VspWord k_vsp_words[] = {')
pl = {}
for key, px, py, w, h in places:
    if key.startswith('glyph:'):
        pl[key] = (px, py, w, h)
        continue
    out.append('    {"%s", %d, %d, %d, %d},' % (key.replace('\\', '\\\\').replace('"', '\\"'), px, py, w, h))
out.append('    {0, 0, 0, 0, 0}};')
out.append('typedef struct { unsigned short x, y; unsigned char w, h; signed char ox, pad; } VspGlyph;')
out.append('static const VspGlyph k_vsp_glyph[95][4] = {')
for c in range(32, 127):
    row = []
    for ph in range(4):
        k = 'glyph:%d:%d' % (c, ph)
        if k in pl:
            px, py, w, h = pl[k]
            row.append('{%d, %d, %d, %d, %d, 0}' % (px, py, w, h, glyphs[(c, ph)]))
        else:
            row.append('{0, 0, 0, 0, 0, 0}')
    out.append('    {%s},   /* %r */' % (', '.join(row), chr(c)))
out.append('};')
out.append('static const unsigned short k_vsp_adv64[95] = {%s};' % ', '.join(str(help_advance(chr(c))) for c in range(32, 127)))
out.append('typedef struct { const char *key; const char *line[3]; } VspHelp;')
out.append('static const VspHelp k_vsp_help[] = {')


def cstr(t):
    return '"%s"' % t.replace('\\', '\\\\').replace('"', '\\"')


for key, lines in HELP.items():
    out.append('    {%s, {%s}},' % (cstr(key), ', '.join(cstr(l) for l in lines) + ''.join(', 0' for _ in range(3 - len(lines)))))
out.append('    {0, {0, 0, 0}}};')
open(os.path.join(ROOT, 'runtime', 'vspage_atlas_b3.h'), 'w').write('\n'.join(out) + '\n')
# (the widest help line, in pixels, against the bubble's room: about 530)
widest = max((sum(help_advance(ch) for ch in l) / 64.0, l) for v in HELP.values() for l in v)
print('atlas %d x %d, %d words, PNG %d bytes; widest help line %.0f px: %s' % (W, H, len(places), len(png), widest[0], widest[1]))
print('"Change the brightness of the monitor": %.0f px (the game\'s: 529)' % (sum(help_advance(c) for c in 'Change the brightness of the monitor') / 64.0))
if len(sys.argv) > 1:
    bg = np.zeros((H, W, 3), dtype=np.uint8)
    bg[:] = (20, 60, 20)
    a = atlas[..., 3:4] / 255.0
    Image.fromarray((atlas[..., :3] * a + bg * (1 - a)).astype(np.uint8)).save(sys.argv[1])
