#!/usr/bin/env python3
"""Budokai 3's PS2 button pictures drawn as the PS Vita's (runtime/upload_replace_b3.h: upload_replace.c's Edit
entries for Budokai 3, by the hash of the game's upload). Each entry keeps a rectangle of our own drawing only (the
button and the clear pixels round it), placed where the PS2's button was; nothing of the game's is kept.

    b3_paints.py <inputs dir> [preview dir]

The inputs dir (tools/replace/b3in) holds each picture as uploaded (IW_UPLOAD_DUMP: 4-bit, two pixels a byte) and its
palette (16 RGBA words, alpha 0-128), recovered from a decode of the picture (IW_TEX_DUMP) index by index:
    select.bin/.clut   the menus' "SELECT : Help" (168 x 32): the PS2's SELECT, a flat grey rectangle (rows 4-14,
                       columns 59-77) over the name, drawn as the Vita's SELECT: the small capsule (as paints.py draws
                       Infinite World's), the same height, its centre where the rectangle's was.
"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gshash import gshash

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
S = 8
IN = sys.argv[1]
PREV = sys.argv[2] if len(sys.argv) > 2 else None
if PREV:
    os.makedirs(PREV, exist_ok=True)


def unpack4(b, w, h):
    a = np.frombuffer(b, dtype=np.uint8)
    p = np.empty(a.size * 2, dtype=np.uint8)
    p[0::2] = a & 15
    p[1::2] = a >> 4
    return p.reshape(h, w).copy()


def pack4(p):
    f = p.reshape(-1).astype(np.uint8)
    return (f[0::2] | (f[1::2] << 4)).astype(np.uint8).tobytes()


def clut(name):
    pal = np.frombuffer(open(os.path.join(IN, name), 'rb').read(), dtype=np.uint8).reshape(-1, 4)[:16].astype(np.float64)
    pal[:, 3] = np.minimum(pal[:, 3] / 128.0, 1.0)
    return pal


def upload(name, w, h):
    b = open(os.path.join(IN, name), 'rb').read()
    assert len(b) == w * h // 2, (name, len(b))
    return b, unpack4(b, w, h)


def nearest(pm, pal):
    pp = pal.copy()
    pp[:, :3] *= pp[:, 3:4]
    d = ((pm[:, :, None, :3] - pp[None, None, :, :3]) ** 2).sum(-1) + (255.0 * (pm[:, :, None, 3] - pp[None, None, :, 3])) ** 2
    return d.argmin(-1)


def down(rgba):
    pm = rgba.copy()
    pm[..., :3] *= pm[..., 3:4]
    gh, gw = pm.shape[0] // S, pm.shape[1] // S
    return pm[:gh * S, :gw * S].reshape(gh, S, gw, S, 4).mean((1, 3))


def capsule(w, h, cx, top, bw, bh):
    """the PS Vita's START / SELECT button, bw x bh (its outline's outer edge), its top at row top, centred on cx:
    premultiplied colours, w x h pixels (a black outline, the face light along its top and darker to its bottom, a
    faint shadow round it)"""
    gy, gx = np.mgrid[0:h * S, 0:w * S]
    y = (gy + 0.5) / S
    x = (gx + 0.5) / S
    r = bh / 2.0
    x0, x1, yc = cx - bw / 2.0 + r, cx + bw / 2.0 - r, top + r
    d = np.sqrt((x - np.clip(x, x0, x1)) ** 2 + (y - yc) ** 2) - r
    OUT = 1.25
    rgba = np.zeros((h * S, w * S, 4))
    face = d <= -OUT
    t = np.clip((y - (top + OUT)) / (bh - 2 * OUT), 0, 1)
    g = np.interp(t, [0.0, 0.12, 0.3, 0.32, 0.55, 0.8, 1.0], [205, 205, 150, 128, 112, 92, 64])
    g = g * (1.0 - 0.35 * np.clip((d + OUT + 1.6) / 1.6, 0, 1))
    for c in range(3):
        rgba[face, c] = g[face]
    rgba[face, 3] = 1
    rgba[(d > -OUT) & (d <= 0)] = [0, 0, 0, 1]
    rgba[(d > 0) & (d <= 1.2)] = [0, 0, 0, 0.42]
    return down(rgba)


def show(idx, pal, bg):
    c = pal[idx]
    al = c[..., 3:4]
    return (c[..., :3] * al + np.array(bg, dtype=np.float64) * (1 - al)).astype(np.uint8)


edits = []   # (what, hash, len, w, h, new hash, px0, py0, pw, ph, pixels)


def edit(what, src, px, new, w, h, x0, y0, x1, y1, pal):
    """the picture with rows y0..y1, columns x0..x1 ours (new there); the rest of new must be the game's"""
    out = px.copy()
    out[y0:y1, x0:x1] = new[y0:y1, x0:x1]
    nb = pack4(out)
    edits.append((what, gshash(src), len(src), w, h, gshash(nb), x0, y0, x1 - x0, y1 - y0, out[y0:y1, x0:x1].copy()))
    print('%-30s %016x -> %016x, rows %d-%d, columns %d-%d' % (what[:30], gshash(src), gshash(nb), y0, y1, x0, x1))
    if PREV:
        im = np.concatenate([show(px, pal, (60, 95, 60)), show(out, pal, (60, 95, 60))], 0)
        Image.fromarray(im).resize((im.shape[1] * 6, im.shape[0] * 6), Image.NEAREST).save(
            os.path.join(PREV, ''.join(c if c.isalnum() else '_' for c in what.lower())[:40] + '.png'))


# ---- the menus' "SELECT : Help" ----
SW, SH = 168, 32
ssrc, spx = upload('select.bin', SW, SH)
spal = clut('select.clut')
CLEAR = int(np.argmin(spal[:, 3]))                 # (index 8: alpha 0)
ys, xs = np.nonzero(spx[:15, :96] != CLEAR)        # (the rectangle: above the name, left of the ':')
RY0, RY1, RX0, RX1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
assert (RY0, RY1, RX0, RX1) == (4, 15, 59, 78), (RY0, RY1, RX0, RX1)
BOX = (3, 16, 53, 85)                              # (ours: rows 3-15, columns 53-84; clear but for the rectangle)
by0, by1, bx0, bx1 = BOX
assert (spx[by0:by1, bx0:bx1] != CLEAR).sum() == (spx[RY0:RY1, RX0:RX1] != CLEAR).sum()   # (nothing else in it)
cx = (RX0 + RX1) / 2.0
pm = capsule(SW, SH, cx, 3.6, 25.0, 10.6)
base = spx.copy()
base[by0:by1, bx0:bx1] = CLEAR
pp = spal.copy()
pp[:, :3] *= pp[:, 3:4]
q = nearest(pm + pp[base] * (1 - pm[..., 3:4]), spal)
snew = np.where(pm[..., 3] > 0.004, q, base)
edit('SELECT as the Vita\'s', ssrc, spx, snew, SW, SH, bx0, by0, bx1, by1, spal)

# ---- the Controller page's "START [the PS2's START] Default": the page's header band (600 x 120, 4-bit; the PS2's
# START, a dark triangle, rows 27-46, columns 421-451, on the band's flat green) with the Vita's START capsule there
BW, BH = 600, 120
bsrc, bpx = upload('band.bin', BW, BH)
bpal = clut('band.clut')
FILL = int(bpx[24, 414])                           # (the band's flat green round it)
box = (22, 52, 412, 462)                           # (ours: rows 22-51, columns 412-461: the fill but for the triangle)
by0, by1, bx0, bx1 = box
ys, xs = np.nonzero(bpx[by0:by1, bx0:bx1] != FILL)
assert (ys.min() + by0, ys.max() + by0 + 1, xs.min() + bx0, xs.max() + bx0 + 1) == (27, 47, 421, 452), (ys.min(), xs.min())
assert (bpx[by0:by1, bx0:bx1] != FILL).sum() == (bpx[27:47, 421:452] != FILL).sum()
pm = capsule(BW, BH, (421 + 452) / 2.0, 30.5, 31.0, 13.0)
base = bpx.copy()
base[by0:by1, bx0:bx1] = FILL
pp = bpal.copy()
pp[:, :3] *= pp[:, 3:4]
q = nearest(pm + pp[base] * (1 - pm[..., 3:4]), bpal)
bnew = np.where(pm[..., 3] > 0.004, q, base)
edit('START as the Vita\'s (Controller page)', bsrc, bpx, bnew, BW, BH, bx0, by0, bx1, by1, bpal)

# ---- (build 13) the Settings screen's names, as Infinite World's Options have them (asked by the user): "Screen" as
# "Vita Settings" (the port's settings, ux_b3opt.h) and "Controller" as "Controls", in the list (vs/list: 208 x 280, a
# word every 40 rows: Game Options, Save/Load, Controller, Screen, Sound, EXIT, EXIT) and the panel's titles
# (vs/titles: 232 x 240, 40 rows each); the Screen row's help line (vs/help3, 328 x 46) cleared: the page's help is
# ours (ux_b3opt.h draws it in the bubble). The words ours: Nunito Black (SIL Open Font License, fonts/), as tall as
# the game's capitals, laid as the game's letters are, read off the word they stand in for: the fill by its distance
# from the letters' edge and by row (the bright top, the darker bottom, a darker edge inside), then by the distance
# out from them the black outline, the light halo, the clear round it, each the palette entry the game's word uses
# most at that distance.
NUNITO = os.path.join(HERE, 'fonts', 'nunito-latin-900-normal.woff')


def word_mask(text, cap, squeeze_to=None):
    """the word's coverage at 1:1 (a pixel in when over half covered), its capitals cap pixels tall; its rows from
    the capitals' top (row 0); squeezed across to at most squeeze_to pixels"""
    from PIL import ImageFont, ImageDraw
    f = ImageFont.truetype(NUNITO, 200)
    bb = f.getbbox('H')
    f = ImageFont.truetype(NUNITO, int(round(200 * cap * S / (bb[3] - bb[1]))))
    hb = f.getbbox('H')
    tb = f.getbbox(text)
    pad = 4 * S
    W, H = tb[2] - tb[0] + 2 * pad, int((hb[3] - hb[1]) * 1.6) + 2 * pad
    im = Image.new('L', (W, H), 0)
    from PIL import ImageDraw as _D
    _D.Draw(im).text((pad - tb[0], pad - hb[1]), text, font=f, fill=255)
    a = np.asarray(im).astype(np.float64) / 255.0
    if squeeze_to and (tb[2] - tb[0]) / S > squeeze_to:
        k = squeeze_to / ((tb[2] - tb[0]) / S)
        a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((int(W * k), H), Image.LANCZOS)) / 255.0
    hh, ww = a.shape[0] // S * S, a.shape[1] // S * S
    cov = a[:hh, :ww].reshape(hh // S, S, ww // S, S).mean((1, 3))
    m = cov > 0.5
    ys, xs = np.nonzero(m)
    return m[pad // S:, xs.min():xs.max() + 1]   # (rows from the capitals' top; columns from the word's left)


def lettering(band, pal, text, squeeze_to, centred):
    """band (a word's 40 rows of indices) with its word replaced by text in the same look"""
    from scipy import ndimage
    sat = pal[:, :3].max(1) - pal[:, :3].min(1)
    fill = [k for k in range(16) if pal[k, 3] > 0.9 and sat[k] > 60]
    if len(fill) >= 3:   # (the darkest of them is the ring round the black outline, and the shade at the edge inside)
        fill = sorted(fill, key=lambda k: pal[k, :3].sum())[1:]
    F = np.isin(band, fill)
    ys, xs = np.nonzero(F)
    top, bot, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    din = ndimage.distance_transform_edt(F)
    dout = ndimage.distance_transform_edt(~F)
    clear = [k for k in range(16) if pal[k, 3] < 0.05]

    def common(mask, among=None):   # (the index the game's word uses most there)
        v = band[mask]
        if among is not None:
            v = v[np.isin(v, among)]
        if not len(v):
            return None
        u, c = np.unique(v, return_counts=True)
        return int(u[c.argmax()])
    edge = common(F & (din <= 1.0))
    by_row = {}
    for y in range(top, bot):
        row = np.zeros_like(F)
        row[y] = F[y] & (din[y] > 1.0)
        if not row.any():
            row[y] = F[y]
        k = common(row, fill)
        if k is not None:
            by_row[y - top] = k
    outside = {}
    for dd in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0):
        k = common((~F) & (dout > dd - 0.5) & (dout <= dd))
        outside[dd] = k if k is not None and pal[k, 3] > 0.05 else None
    far = (~F) & (dout > 6)
    bg = common(far, clear) if far.any() else clear[0]
    m = word_mask(text, bot - top - 0.5, squeeze_to)
    h, w = band.shape
    M = np.zeros((h, w), bool)
    x0 = int(round((left + right) / 2.0 - m.shape[1] / 2.0)) if centred else left
    mh, mw = min(m.shape[0], h - top), min(m.shape[1], w - x0)
    M[top:top + mh, x0:x0 + mw] = m[:mh, :mw]
    nin = ndimage.distance_transform_edt(M)
    nout = ndimage.distance_transform_edt(~M)
    out = np.full((h, w), bg, dtype=np.uint8)
    for dd in sorted(outside, reverse=True):   # (the far layers first, the nearer over them)
        if outside[dd] is not None:
            out[(~M) & (nout <= dd)] = outside[dd]
    for y in range(h):
        out[y, M[y]] = by_row.get(min(max(y - top, 0), bot - top - 1), fill[0])
    out[M & (nin <= 1.0)] = edge
    return out


for nm, w, h, words in (('list', 208, 280, ((3, 'Vita Settings'), (2, 'Controls'))),
                        ('titles', 232, 240, ((3, 'Vita Settings'), (2, 'Controls')))):
    src, px = upload(os.path.join('vs', nm + '.bin'), w, h)
    pal = clut(os.path.join('vs', nm + '.clut'))
    new = px.copy()
    for band, text in words:
        new[band * 40:(band + 1) * 40] = lettering(px[band * 40:(band + 1) * 40], pal, text, w - 16, nm == 'titles')
    ys = np.nonzero((new != px).any(1))[0]
    edit('Settings: %s %s' % (nm, ', '.join(t for _, t in words)), src, px, new, w, h, 0, ys.min(), w, ys.max() + 1, pal)
hsrc, hpx = upload(os.path.join('vs', 'help3.bin'), 328, 46)
hpal = clut(os.path.join('vs', 'help3.clut'))
edit('Settings: the Screen row help cleared', hsrc, hpx, np.full_like(hpx, int(np.argmin(hpal[:, 3]))), 328, 46, 0, 0,
     328, 46, hpal)

# ---- the Controls page's banner (vs/banner: 216 x 104; "Controller" in wavy orange letters, each a fill of 6-14, a
# dark outline 2, a soft shadow below and to the left 0 / 3 / 4 / 5): "Controls". The game's word kept to its seventh
# letter; from the "l"'s last column on the picture is ours: the letters past it gone, an "s" (Nunito Black, as tall as the
# game's "o", leaning as the word does there) after the "l", its fill coloured row by row as the game's "o" is, its
# edge, outline and shadow (and the "l"'s right side, made again) each the index the game's letters have at that
# offset from their nearest fill (read off the game's letters left of the cut).
def banner_word():
    from scipy import ndimage
    from PIL import ImageFont, ImageDraw
    W_, H_ = 216, 104
    src, px = upload(os.path.join('vs', 'banner.bin'), W_, H_)
    pal = clut(os.path.join('vs', 'banner.clut'))
    FILLS = [6, 7, 9, 10, 11, 12, 13, 14]
    CLEAR = 1
    F = np.isin(px, FILLS)
    lab, n = ndimage.label(F)
    objs = ndimage.find_objects(lab)
    order = sorted(range(n), key=lambda i: objs[i].start if False else objs[i][1].start)
    assert n == 10, n                      # (C o n t r o l l e r)
    keep = np.isin(lab, [i + 1 for i in order[:7]])
    o_lab = order[5] + 1                   # (the second "o")
    # (ours from the first column the gone letters' outline or shadow reaches: its "l"'s last column)
    dist, (iy, ix) = ndimage.distance_transform_edt(~F, return_indices=True)
    yy, xx = np.mgrid[0:H_, 0:W_]
    gone = np.isin(lab, [i + 1 for i in order[7:]])[iy, ix] & ~F & (pal[px, 3] > 0.01)
    CUT = int(xx[gone].min())
    assert CUT == objs[order[6]][1].stop - 1, (CUT, objs[order[6]])
    l_lab = order[6] + 1
    table = {}
    zone = (~F) & (xx < CUT - 8) & (dist <= 7)
    for y, x in zip(*np.nonzero(zone)):
        key = (int(iy[y, x] - y), int(ix[y, x] - x))
        table.setdefault(key, []).append(int(px[y, x]))
    table = {k: np.bincount(v, minlength=16).argmax() for k, v in table.items() if len(v) >= 2}
    # (the "o"'s fill by row from its top, and its edge)
    oy, ox = np.nonzero(lab == o_lab)
    otop, obot = oy.min(), oy.max() + 1
    din = ndimage.distance_transform_edt(F)
    o_in = (lab == o_lab)
    rows = {}
    for y in range(otop, obot):
        v = px[y][o_in[y] & (din[y] > 1.0)]
        if not len(v):
            v = px[y][o_in[y]]
        rows[y - otop] = int(np.bincount(v, minlength=16).argmax())
    ev = px[o_in & (din <= 1.0)]
    edge = int(np.bincount(ev, minlength=16).argmax())
    # (the "s": as tall as the "o", leaning ANG degrees, its left 3 columns past the "l")
    ANG, SX0, SY1 = 9.0, objs[order[6]][1].stop + 4, 48
    f = ImageFont.truetype(NUNITO, 400)
    bb = f.getbbox('s')
    hgt = (obot - otop) * S * 0.94
    f = ImageFont.truetype(NUNITO, int(round(400 * hgt / (bb[3] - bb[1]))))
    bb = f.getbbox('s')
    im = Image.new('L', (bb[2] - bb[0] + 40 * S, bb[3] - bb[1] + 40 * S), 0)
    ImageDraw.Draw(im).text((20 * S - bb[0], 20 * S - bb[1]), 's', font=f, fill=255)
    im = im.rotate(ANG, resample=Image.BICUBIC, expand=True)
    a = np.asarray(im).astype(np.float64) / 255.0
    hh, ww = a.shape[0] // S * S, a.shape[1] // S * S
    cov = a[:hh, :ww].reshape(hh // S, S, ww // S, S).mean((1, 3)) > 0.5
    ys, xs = np.nonzero(cov)
    m = cov[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    M = keep.copy()
    sy0 = SY1 - m.shape[0]
    M[sy0:SY1, SX0:SX0 + m.shape[1]] |= m
    Ms = np.zeros_like(M)
    Ms[sy0:SY1, SX0:SX0 + m.shape[1]] = m
    new = px.copy()
    reg = xx >= CUT
    new[reg] = CLEAR
    d2, (jy, jx) = ndimage.distance_transform_edt(~M, return_indices=True)
    for y, x in zip(*np.nonzero(reg & ~M & (d2 <= 7))):
        k = table.get((int(jy[y, x] - y), int(jx[y, x] - x)))
        if k is not None:
            new[y, x] = k
    nin = ndimage.distance_transform_edt(M)
    for y in range(H_):
        sel = reg[y] & Ms[y]
        if sel.any():
            new[y, sel] = rows.get(min(max(int(round((y - sy0) * (obot - otop) / float(SY1 - sy0))), 0), obot - otop - 1), 12)
    l_in = lab == l_lab                   # (the "l"'s last column: its fill by row as left of it, its edge)
    for y in range(H_):
        sel = reg[y] & l_in[y]
        if sel.any():
            v = px[y][l_in[y] & (xx[y] < CUT) & (din[y] > 1.0)]
            v = v if len(v) else px[y][l_in[y] & (xx[y] < CUT)]
            new[y, sel] = int(np.bincount(v, minlength=16).argmax()) if len(v) else edge
    new[reg & M & (nin <= 1.0)] = edge
    ys = np.nonzero((new != px).any(1))[0]
    edit('Controls page banner: Controls', src, px, new, W_, H_, CUT, 0, W_, H_, pal)


banner_word()

# ---- the header ----
out = ['/* made by tools/replace/b3_paints.py: do not edit. Budokai 3\'s PS2 buttons drawn as the PS Vita\'s, our own',
       '   drawing (rectangles of palette indices, an index a byte), by the hash of the game\'s upload */']
for k, e in enumerate(edits):
    pix = e[10].reshape(-1)
    out.append('static const uint8_t k_b3_pix_%d[%d] = {' % (k, pix.size))
    for i in range(0, pix.size, 32):
        out.append('    ' + ', '.join('%d' % v for v in pix[i:i + 32]) + ',')
    out.append('};')
out.append('static const Edit k_edit_b3[] = {')
for k, e in enumerate(edits):
    what, h, ln, w, hh, nh, x0, y0, pw, ph, _ = e
    out.append('    {0x%016xull, %d, %d, %d, 4, 0x%016xull, %d, %d, %d, %d, k_b3_pix_%d, 0, 0, 0, 0},   /* %s */'
               % (h, ln, w, hh, nh, x0, y0, pw, ph, k, what))
out.append('    {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}};')
open(os.path.join(ROOT, 'runtime', 'upload_replace_b3.h'), 'w').write('\n'.join(out) + '\n')
print('runtime/upload_replace_b3.h: %d pictures' % len(edits))
