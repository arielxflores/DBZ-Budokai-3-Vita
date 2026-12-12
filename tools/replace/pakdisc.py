"""Reading a disc's files from disc.pak (tools/port/discpack.py's packed image) or a whole .iso: sectors by number,
files by ISO 9660 path, AFS entries."""
import struct

S = 2048


class Disc:
    def __init__(self, path):
        self.f = open(path, 'rb')
        h = self.f.read(S)
        self.runs = None
        if h[:8] == b'PS2DPACK':
            n = struct.unpack_from('<I', h, 8)[0]
            self.runs, at = [], 1
            for k in range(n):
                a, c = struct.unpack_from('<II', h, 12 + 8 * k)
                self.runs.append((a, c, at))
                at += c

    def read(self, lba, n):
        """n bytes from sector lba on"""
        out = b''
        while n > 0:
            if self.runs is None:
                self.f.seek(lba * S)
                return out + self.f.read(n)
            for a, c, at in self.runs:
                if a <= lba < a + c:
                    break
            else:
                raise ValueError('sector %d not in the image' % lba)
            take = min(n, (a + c - lba) * S)
            self.f.seek((at + lba - a) * S)
            out += self.f.read(take)
            n -= take
            lba += take // S
        return out

    def _dir(self, sec, size):
        d = self.read(sec, size)
        out, i = {}, 0
        while i < len(d):
            l = d[i]
            if l == 0:
                i = (i // S + 1) * S
                continue
            ext, sz = struct.unpack_from('<I', d, i + 2)[0], struct.unpack_from('<I', d, i + 10)[0]
            nl = d[i + 32]
            out[d[i + 33:i + 33 + nl].decode('latin1').split(';')[0]] = (ext, sz)
            i += l
        return out

    def file(self, path):
        """(first sector, size) of /DIR/NAME"""
        pvd = self.read(16, S)
        ents = self._dir(struct.unpack_from('<I', pvd, 158)[0], struct.unpack_from('<I', pvd, 166)[0])
        parts = path.strip('/').split('/')
        for p in parts[:-1]:
            ents = self._dir(*ents[p])
        return ents[parts[-1]]

    def afs_count(self, path):
        sec, _ = self.file(path)
        return struct.unpack_from('<I', self.read(sec, 8), 4)[0]

    def afs_entry(self, path, e):
        sec, _ = self.file(path)
        o, s = struct.unpack_from('<2I', self.read(sec, 16 + 8 * e), 8 + 8 * e)
        b = sec * S + o
        return self.read(b // S, (b % S) + s)[b % S:]
