#!/usr/bin/env python3
"""Budokai 3's messages that name the PS2's memory card, made without it: the pictures as the game has them, the
words cut out and each changed line centred again - the game's own lettering, nothing redrawn. Only what to cut is kept
(runtime/upload_replace_b3msg.h: by the hash of each upload, rows and columns, as tools/replace/messages.py does for
Infinite World): upload_replace.c changes the game's bytes as they are uploaded, so nothing of the game's is in the
port.

    b3_messages.py <disc.pak or disc image> [preview dir]

The pictures: DATA_USA.AFS entries 1995 and 2025 (#AMT, the same 46 memory-card messages, 4-bit, each its own
palette), and every other #AMT picture of DATA_USA.AFS where the word is found (the Options' help lines, the start-up
warning). The word: " (PS2)" (the space before it goes too: "memory card (PS2), remove" -> "memory card, remove"),
found by its drawn pixels (the template: message 4's first line's last word, "No memory card (PS2)"). "MEMORY CARD
slot 1" / "slot 2" become "MEMORY CARD" (the Vita has the one card)."""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gshash import gshash
from pakdisc import Disc, S
from amt import pictures

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
disc = Disc(sys.argv[1])
prev = sys.argv[2] if len(sys.argv) > 2 else None
if prev:
    os.makedirs(prev, exist_ok=True)
    from PIL import Image
AFS = '/USR/DATA_USA.AFS'
MSGS = 1995


def pack4(px):
    p = px.reshape(-1)
    return ((p[0::2] & 15) | (p[1::2] << 4)).astype(np.uint8).tobytes()


def runs_of(cols):
    out, x = [], 0
    while x < len(cols):
        if cols[x]:
            x0 = x
            while x < len(cols) and cols[x]:
                x += 1
            out.append((x0, x))
        else:
            x += 1
    return out


def words_of(op_line, gap=4):
    """a line's words: its letters' runs, those less than gap columns apart one word"""
    out = []
    for a, b in runs_of(op_line.any(0)):
        if out and a - out[-1][1] < gap:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return out


def lines_of(opaque):
    out = []
    for y0, y1 in runs_of(opaque.any(1)):
        out.append((y0, y1))
    return out


def cut(px, opaque, y0, y1, x0, x1, bg, ops):
    """columns x0..x1 of rows y0..y1 taken out, the rows closed up (bg after), then moved right by what puts the line's
    drawing back where its middle was. Recorded in ops (y0, y1, x0, x1, shift): what upload_replace.c does."""
    w = px.shape[1]
    seg, op = px[y0:y1], opaque[y0:y1]
    keep = np.r_[0:x0, x1:w]
    nseg = np.full_like(seg, bg)
    nop = np.zeros_like(op)
    nseg[:, :len(keep)] = seg[:, keep]
    nop[:, :len(keep)] = op[:, keep]
    xs, oxs = np.nonzero(nop.any(0))[0], np.nonzero(op.any(0))[0]
    shift = int(round((oxs[0] + oxs[-1] + 1) / 2.0 - (xs[0] + xs[-1] + 1) / 2.0)) if len(xs) else 0
    out = np.full_like(seg, bg)
    outo = np.zeros_like(op)
    if shift >= 0:
        out[:, shift:] = nseg[:, :w - shift]
        outo[:, shift:] = nop[:, :w - shift]
    else:
        out[:, :w + shift] = nseg[:, -shift:]
        outo[:, :w + shift] = nop[:, -shift:]
    px[y0:y1] = out
    opaque[y0:y1] = outo
    ops.append((y0, y1, x0, x1, shift))


ERASE = -32768                   # (an op's shift: rows y0..y1, columns x0..x1 cleared to bg)
COPY, COPY_TO = -32767, -32766   # (two ops: rows y0..y1, columns x0..x1 copied to the next op's y0, x0)


def erase(px, opaque, y0, y1, x0, x1, bg, ops):
    px[y0:y1, x0:x1] = bg
    opaque[y0:y1, x0:x1] = False
    ops.append((y0, y1, x0, x1, ERASE))


def move_down(px, opaque, y0, y1, n, bg, ops):
    """rows y0..y1 moved down n rows, those they leave bg (an op with x0 = x1 = -1, shift n)"""
    assert y1 + n <= px.shape[0]
    px[y0 + n:y1 + n] = px[y0:y1].copy()
    opaque[y0 + n:y1 + n] = opaque[y0:y1].copy()
    px[y0:y0 + n] = bg
    opaque[y0:y0 + n] = False
    ops.append((y0, y1, -1, -1, n))


def copy_block(px, opaque, y0, y1, x0, x1, dy, dx, ops):
    assert dy + y1 - y0 <= px.shape[0] and dx + x1 - x0 <= px.shape[1]
    px[dy:dy + y1 - y0, dx:dx + x1 - x0] = px[y0:y1, x0:x1].copy()
    opaque[dy:dy + y1 - y0, dx:dx + x1 - x0] = opaque[y0:y1, x0:x1].copy()
    ops.append((y0, y1, x0, x1, COPY))
    ops.append((dy, 0, dx, 0, COPY_TO))


def find(alpha, y0, y1, tmpl):
    """the best place of the template (its alpha) in rows y0..y1 (a row or two up or down): (x, dy, difference as a
    share of the template's own alpha)"""
    th, tw = tmpl.shape
    best = (None, 0, 9.0)
    tot = max(1.0, float(tmpl.sum()))
    for dy in range(-3, 4):
        ya = y0 + dy
        if ya < 0 or ya + th > alpha.shape[0] or alpha.shape[1] < tw:
            continue
        seg = alpha[ya:ya + th]
        win = np.lib.stride_tricks.sliding_window_view(seg, (th, tw))[0]   # (x, th, tw)
        e = np.abs(win - tmpl[None]).sum((1, 2)) / tot
        x = int(np.argmin(e))
        if e[x] < best[2]:
            best = (x, dy, float(e[x]))
    return best


pics = []   # (hash, length, w, h, bg, ops, new hash, name)


def save(raw, px, name, bg, ops, pal):
    nb = pack4(px)
    assert len(nb) == len(raw)
    if nb == raw:
        return
    pics.append((gshash(raw), len(raw), px.shape[1], px.shape[0], bg, list(ops), gshash(nb), name))
    if prev:
        rgba = pal[px].copy()
        rgba[..., 3] = np.minimum(255, rgba[..., 3].astype(int) * 2)
        Image.fromarray(rgba, 'RGBA').save(os.path.join(prev, name + '.png'))


msgs = pictures(disc.afs_entry(AFS, MSGS))
# the template: message 4's first line's last word
_, _, _, px4, pal4 = msgs[4]
op4 = pal4[:, 3][px4] > 0
ly0, ly1 = lines_of(op4)[0]
wx0, wx1 = words_of(op4[ly0:ly1])[-1]
TMPL = pal4[:, 3][px4][ly0:ly1, wx0:wx1].astype(np.float64)
TW = wx1 - wx0


def ps2_out(px, pal, name):
    """every " (PS2)" of the picture cut; True when there was one"""
    bg = int(np.argmin(pal[:, 3]))
    opaque = pal[:, 3][px] > 0
    ops = []
    for (y0, y1) in lines_of(opaque):
        if y1 - y0 < 10:
            continue
        while True:
            alpha = pal[:, 3][px].astype(np.float64)
            x, dy, e = find(alpha, y0, y1, TMPL)
            if x is None or e > 0.08:
                break
            ws = words_of(opaque[y0:y1])
            prev_end = max([b for (a, b) in ws if b <= x + 1] or [x])   # (the word before: the space goes too)
            cut(px, opaque, y0, y1, prev_end, x + TW, bg, ops)
    return bg, ops


# ---- the memory-card messages (entry 1995; 2025 is the same archive)
SLOT = {34: 'slot 1', 35: 'slot 2'}   # "MEMORY CARD slot n": its last two words out


def slash_parts(px, pal, opaque, y0, y1, a, b):
    """a word with a slash in it ("off/reset"), columns a..b of rows y0..y1: each drawn pixel given to the glyph whose
    fill (the light pixels) is nearest; the slash the glyph reaching lowest. (slash, left of it, right of it): masks"""
    from scipy import ndimage
    seg = px[y0:y1, a:b]
    lum = pal[:, :3].astype(np.float64).mean(1)
    fill = (lum[seg] > 90) & (pal[:, 3][seg] > 0)
    lab, n = ndimage.label(fill, structure=np.ones((3, 3)))
    bottom = [np.nonzero(lab == i)[0].max() for i in range(1, n + 1)]
    mid = np.array([0.0] + [np.nonzero(lab == i)[1].mean() for i in range(1, n + 1)])
    sl_ = int(np.argmax(bottom)) + 1
    _, ind = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    owner = lab[ind[0], ind[1]]
    op = opaque[y0:y1, a:b]
    sl = op & (owner == sl_)
    left = op & (owner != sl_) & (mid[owner] < mid[sl_])
    return sl, left, op & (owner != sl_) & ~left


def edit_line(px, pal, opaque, y0, y1, bg, ops, what, i=None, j=None):
    """span i j: from the end of word i to the end of word j out; head i: from the line's start to word i's;
    slash_after i: word i's slash and what follows it out ("off/reset" -> "off")"""
    ws = words_of(opaque[y0:y1])
    if what == 'span':
        cut(px, opaque, y0, y1, ws[i][1], ws[j][1], bg, ops)
    elif what == 'head':
        cut(px, opaque, y0, y1, ws[0][0], ws[i][0], bg, ops)
    elif what == 'slash_after':
        a, b = ws[i]
        sl, left, right = slash_parts(px, pal, opaque, y0, y1, a, b)
        x0 = np.nonzero(left.any(0))[0].max() + 1
        gone = (sl | right).copy()
        gone[:, x0:] = False
        for r in range(gone.shape[0]):   # (the slash's own pixels left of the cut cleared, a run of a row at a time)
            for (c0, c1) in runs_of(gone[r]):
                erase(px, opaque, y0 + r, y0 + r + 1, a + c0, a + c1, bg, ops)
        cut(px, opaque, y0, y1, a + x0, b, bg, ops)


# the console's hardware ("remove the controller", "reset"): on the Vita the card's messages say "Do not remove
# memory card or switch off the console." (line, what, words), the lines as the game has them, before the "(PS2)"s
LINE_EDITS = {
    8: [(1, 'span', 1, 5), (2, 'head', 1)],            # memory card (PS2), remove the controller, / reset, or switch off
    17: [(1, 'span', 1, 5), (2, 'slash_after', 2)],     # ... / or switch off/reset the console.
    26: [(1, 'span', 1, 5), (2, 'slash_after', 2)],
    32: [(1, 'span', 1, 5), (2, 'slash_after', 2)],
    12: [(1, 'span', 4, 5), (3, 'slash_after', 2)],     # Do not remove memory card (PS2), / remove the controller, / ...
}
for k, (w, h, raw, px, pal) in enumerate(msgs):
    if px is None:
        continue
    px = px.copy()
    bg = int(np.argmin(pal[:, 3]))
    ops = []
    if k in LINE_EDITS:
        opaque = pal[:, 3][px] > 0
        ls = lines_of(opaque)
        for (li, what, *ij) in LINE_EDITS[k]:
            y0, y1 = ls[li]
            edit_line(px, pal, opaque, y0, y1, bg, ops, what, *ij)
        if k == 12:
            # (its third line, "remove the controller,", out: the last line moved up half a line into its place, the
            # first two down half a line: the three centred in the picture as the four were)
            (a0, a1), (b0, b1), (c0, c1), (d0, d1) = ls
            half = (d0 - c0) // 2
            erase(px, opaque, b1, d0, 0, w, bg, ops)
            copy_block(px, opaque, d0, h, 0, w, d0 - half, 0, ops)
            erase(px, opaque, h - half, h, 0, w, bg, ops)
            move_down(px, opaque, 0, b1, half, bg, ops)
    bg_, ops2 = ps2_out(px, pal, 'msg%02d' % k)
    ops += ops2
    if k in SLOT:
        opaque = pal[:, 3][px] > 0
        (y0, y1), = lines_of(opaque)
        ws = words_of(opaque[y0:y1])
        assert len(ws) == 4, (k, ws)       # MEMORY CARD slot n
        cut(px, opaque, y0, y1, ws[1][1], ws[3][1], bg, ops)
    if ops:
        save(raw, px, 'msg%02d' % k, bg, ops, pal)
print('memory-card messages changed:', len(pics))

# ---- every other #AMT picture of DATA_USA.AFS with the word (4-bit, a few lines high)
sec, size = disc.file(AFS)
n = struct.unpack_from('<I', disc.read(sec, 8), 4)[0]
toc = disc.read(sec, 8 + 8 * n)
seen = {p[0] for p in pics}
for e in range(0 if not os.environ.get('B3MSG_NOSCAN') else n):   # (B3MSG_NOSCAN=1: not, for a quick try)
    if e in (MSGS, 2025):
        continue
    o, s = struct.unpack_from('<2I', toc, 8 + 8 * e)
    if s == 0:
        continue
    b0 = sec * S + o
    if disc.read(b0 // S, (b0 % S) + 4)[b0 % S:] != b'#AMT':
        continue
    d = disc.read(b0 // S, (b0 % S) + s)[b0 % S:]
    for k, (w, h, raw, px, pal) in enumerate(pictures(d)):
        if px is None or w < TW or h < TMPL.shape[0] or gshash(raw) in seen:
            continue
        px = px.copy()
        bg, ops = ps2_out(px, pal, 'e%04d_%02d' % (e, k))
        if ops:
            seen.add(gshash(raw))
            save(raw, px, 'e%04d_%02d' % (e, k), bg, ops, pal)
            print('entry %d picture %d (%dx%d): %d cuts' % (e, k, w, h, len(ops)))

# ---- the Settings' Save / Load help lines (224 x 68, 4-bit, three centred lines: "... on the / memory card (PS2) / in
# MEMORY CARD slot 1."): the last line out, the full stop put after "card", the two left moved down half a line, as
# messages.py does Infinite World's. Their uploads (IW_UPLOAD_DUMP) and palettes in tools/replace/b3in/help_*.
import glob
for fn in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'b3in', 'help_*.bin'))):
    raw = open(fn, 'rb').read()
    hpal = np.frombuffer(open(fn[:-4] + '.clut', 'rb').read(), np.uint8).reshape(16, 4)
    W_, H_ = 224, 68
    assert len(raw) == W_ * H_ // 2
    a = np.frombuffer(raw, np.uint8)
    px = np.empty(a.size * 2, np.uint8)
    px[0::2], px[1::2] = a & 15, a >> 4
    px = px.reshape(H_, W_).copy()
    bg = int(np.bincount(px.reshape(-1)).argmax())
    opaque = px != bg
    ls = lines_of(opaque)
    assert len(ls) == 3, ls
    (l1a, l1b), (l2a, l2b), (l3a, l3b) = ls
    ws = words_of(opaque[l2a:l2b])
    assert len(ws) == 3 and 40 <= ws[2][1] - ws[2][0] <= 64, ws   # memory card (PS2)
    xs = np.nonzero(opaque[l2a:l2b].any(0))[0]
    stop = runs_of(opaque[l3a:l3b].any(0))[-1]                    # (the last line's full stop)
    assert stop[1] - stop[0] <= 8, stop
    # (its bottom on the bottom of "card", a word with no descender)
    card_bottom = l2a + np.nonzero(opaque[l2a:l2b, ws[1][0]:ws[1][1]].any(1))[0].max()
    srows = np.nonzero(opaque[l3a:l3b, stop[0]:stop[1]].any(1))[0]
    sy0, sy1 = l3a + srows.min(), l3a + srows.max() + 1
    ops = []
    copy_block(px, opaque, sy0, sy1, stop[0], stop[1], card_bottom + 1 - (sy1 - sy0), ws[2][1] + 1, ops)
    cut(px, opaque, l2a, l2b, ws[1][1], ws[2][1], bg, ops)
    erase(px, opaque, l2b, H_, 0, W_, bg, ops)
    move_down(px, opaque, 0, l2b, (l3a - l2a) // 2, bg, ops)
    save(raw, px, os.path.basename(fn)[:-4], bg, ops, hpal)
    print('%s: %d cuts' % (os.path.basename(fn), len(ops)))

# ---- the start-up warning (504 x 168, 4-bit, centred lines; not in an #AMT of DATA_USA.AFS: its upload, IW_UPLOAD_DUMP,
# and palette, from a decode, in tools/replace/b3in): its third line's next-to-last word, "(PS2)", and the space before it
WIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'b3in')
if os.path.exists(os.path.join(WIN, 'warning.bin')):
    raw = open(os.path.join(WIN, 'warning.bin'), 'rb').read()
    wpal = np.frombuffer(open(os.path.join(WIN, 'warning.clut'), 'rb').read(), np.uint8).reshape(16, 4)
    W_, H_ = 504, 168
    a = np.frombuffer(raw, np.uint8)
    px = np.empty(a.size * 2, np.uint8)
    px[0::2], px[1::2] = a & 15, a >> 4
    px = px.reshape(H_, W_).copy()
    bg = int(np.bincount(px.reshape(-1)).argmax())
    opaque = px != bg
    ls = lines_of(opaque)
    assert len(ls) == 5, ls
    y0, y1 = ls[2]
    ws = words_of(opaque[y0:y1])
    assert len(ws) >= 5 and 50 <= ws[-2][1] - ws[-2][0] <= 64, ws   # (... card (PS2) after)
    ops = []
    cut(px, opaque, y0, y1, ws[-3][1], ws[-2][1], bg, ops)
    save(raw, px, 'warning', bg, ops, wpal)
    print('the start-up warning: %d cuts' % len(ops))
else:
    print('the start-up warning: tools/replace/b3in/warning.bin not there (left as it is)')

out = ['/* made by tools/replace/b3_messages.py from the game\'s disc: do not edit. Budokai 3\'s pictures naming the PS2\'s',
       '   memory card: the hash of the game\'s upload, its length, width, height (4-bit), the index left where columns go,',
       '   the hash of the result, and its cuts (rows y0..y1: columns x0..x1 out, then the rows moved right by shift) */']
for i, (h, ln, w, hh, bg, ops, nh, name) in enumerate(pics):
    out.append('static const RepCut k_b3cuts_%d[] = {%s};   /* %s */' % (i, ', '.join('{%d, %d, %d, %d, %d}' % o for o in ops), name))
out.append('static const Rep k_rep_b3[] = {')
for i, (h, ln, w, hh, bg, ops, nh, name) in enumerate(pics):
    out.append('    {0x%016xull, %d, %d, %d, %d, 0x%016xull, %d, k_b3cuts_%d},' % (h, ln, w, hh, bg, nh, len(ops), i))
out.append('    {0, 0, 0, 0, 0, 0, 0, 0}};')
open(os.path.join(ROOT, 'runtime', 'upload_replace_b3msg.h'), 'w').write('\n'.join(out) + '\n')
print(len(pics), 'pictures in runtime/upload_replace_b3msg.h')
