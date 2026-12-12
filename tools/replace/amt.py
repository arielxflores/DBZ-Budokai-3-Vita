"""#AMT texture archives (the game's own format, as tools/replace/messages.py reads Infinite World's): each picture's
width, height, its pixels' bytes and its palette (4-bit: 16 RGBA words, alpha 0-128)."""
import struct
import numpy as np


def unpack4(b, w, h):
    a = np.frombuffer(b, dtype=np.uint8)
    px = np.empty(a.size * 2, dtype=np.uint8)
    px[0::2] = a & 15
    px[1::2] = a >> 4
    return px[:w * h].reshape(h, w).copy()


def pictures(d):
    assert d[:4] == b'#AMT'
    cnt = struct.unpack_from('<I', d, 0x10)[0]
    offs = struct.unpack_from('<%dI' % cnt, d, 0x20)
    out = []
    for o in offs:
        fl = struct.unpack_from('<3I4H7I', d, o)
        w, h, do, ds, co = fl[5], fl[6], fl[7], fl[8], fl[11]
        raw = d[do + 32:do + 32 + ds]
        if w * h == 0 or ds * 2 != w * h:
            out.append((w, h, raw, None, None))
            continue
        pal = np.frombuffer(d[co + 32:co + 32 + 64], dtype=np.uint8).reshape(16, 4)
        out.append((w, h, raw, unpack4(raw, w, h), pal))
    return out
