#!/usr/bin/env python3
"""A PS2 disc image without its empty stretches, for the Vita (runtime/cdimage.c reads it as disc.pak):
   discpack.py <disc.iso> <disc.pak>
The runs: the system area and every file's sectors (the ISO 9660 directories walked), joined where they are less
than 64 sectors apart. Budokai 3: 4.66 GB -> 2.28 GB."""
import struct, sys, hashlib

S = 2048


def files(f):
    def rd(lba, n):
        f.seek(lba * S)
        return f.read(n)
    pvd = rd(16, S)
    vol = struct.unpack_from('<I', pvd, 80)[0]
    out = []
    def walk(lba, ln):
        out.append((lba, (ln + S - 1) // S))
        d = rd(lba, ln)
        i = 0
        while i < len(d):
            L = d[i]
            if L == 0:
                i = (i // S + 1) * S
                continue
            elba, esz = struct.unpack_from('<I', d, i + 2)[0], struct.unpack_from('<I', d, i + 10)[0]
            fl, nl = d[i + 25], d[i + 32]
            nm = d[i + 33:i + 33 + nl]
            i += L
            if nm in (b'\0', b'\1'):
                continue
            if fl & 2:
                walk(elba, esz)
            else:
                out.append((elba, (esz + S - 1) // S))
    root = pvd[156:190]
    walk(struct.unpack_from('<I', root, 2)[0], struct.unpack_from('<I', root, 10)[0])
    out.append((0, 32))   # the system area and the volume descriptors
    return vol, out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    f = open(src, 'rb')
    vol, ext = files(f)
    ext.sort()
    runs = []
    for a, n in ext:
        if n == 0:
            continue
        if runs and a <= runs[-1][0] + runs[-1][1] + 64:
            runs[-1][1] = max(runs[-1][1], a + n - runs[-1][0])
        else:
            runs.append([a, n])
    assert len(runs) <= 160, len(runs)
    hdr = bytearray(S)
    hdr[0:8] = b'PS2DPACK'
    struct.pack_into('<I', hdr, 8, len(runs))
    for k, (a, n) in enumerate(runs):
        struct.pack_into('<II', hdr, 12 + 8 * k, a, n)
    total = 0
    h = hashlib.md5()
    with open(dst, 'wb') as o:
        o.write(hdr)
        h.update(hdr)
        for a, n in runs:
            f.seek(a * S)
            left = n * S
            while left:
                b = f.read(min(left, 8 << 20))
                if not b:
                    b = bytes(min(left, 8 << 20))   # (an image cut short: zeros)
                o.write(b)
                h.update(b)
                left -= len(b)
            total += n
    print('%s: %d runs, %d of %d sectors (%.2f of %.2f GB), md5 %s' % (dst, len(runs), total, vol, total * S / 1e9, vol * S / 1e9, h.hexdigest()))


if __name__ == '__main__':
    main()
