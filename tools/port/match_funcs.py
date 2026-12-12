#!/usr/bin/env python3
"""Carry Infinite World's function names over to Budokai 3 (same Dimps engine, same SDK and CRI libraries, a few
years apart). Passes, repeated until nothing new matches:
  exact   the same instructions with addresses masked (jal / j targets, lui and the low halves that go with it,
          offsets off registers other than sp), unique on both sides
  graph   matched callers that make the same number of calls: callees taken in order, when of near-equal code
  fuzzy   most 4-instruction windows shared, similar length, sequence ratio >= 0.85, mutual best by a margin
  string  the same set of referenced strings (library error messages: "mwPlyStartFname: handle is invalid"),
          unique on both sides; message numbers and punctuation ignored
  order   between two matched functions with the same number of functions between them on both sides (a
          library's object file laid out the same way), the functions taken in order when their sizes agree
   match_funcs.py <iw elf> <iw funcs.csv> <b3 elf> <b3 funcs.csv> <out map> <out named b3 csv>
The map's lines: iw_addr b3_addr kind name."""
import bisect, csv, collections, difflib, re, struct, sys

TEXT = 0x100000


class Exe:
    def __init__(self, path, fcsv):
        self.path = path
        self.b = open(path, 'rb').read()
        phoff, = struct.unpack_from('<I', self.b, 28)
        self.end = TEXT + struct.unpack_from('<I', self.b, phoff + 16)[0]
        self.rows = [(r['Name'], int(r['Start'], 16), int(r['End'], 16)) for r in csv.DictReader(open(fcsv))]
        self.funcs = {s: (n, e) for n, s, e in self.rows}
        self.order = [s for n, s, e in sorted(self.rows, key=lambda r: r[1])]
        self._sig = {}

    def word(self, a):
        return struct.unpack_from('<I', self.b, a - TEXT + 0x80)[0]

    def sig(self, s):
        if s not in self._sig:
            e = self.funcs[s][1]
            self._sig[s] = tuple(key(self.word(a)) for a in range(s, e, 4))
        return self._sig[s]

    def calls(self, s):
        e = self.funcs[s][1]
        out = []
        for a in range(s, e, 4):
            w = self.word(a)
            if w >> 26 == 3:
                out.append((w & 0x3FFFFFF) << 2)
        return out

    def cstr(self, a):
        if not (TEXT <= a < self.end):
            return None
        o = a - TEXT + 0x80
        z = self.b.find(b'\0', o, o + 200)
        if z <= o + 4:
            return None
        t = self.b[o:z]
        if not all(32 <= c < 127 or c in (9, 10) for c in t):
            return None
        return t.decode()

    def strings(self, s):
        e = self.funcs[s][1]
        hi = {}
        out = set()
        for a in range(s, e, 4):
            w = self.word(a)
            op = w >> 26
            if op == 15:
                hi[(w >> 16) & 31] = (w & 0xFFFF) << 16
            elif op == 9 and ((w >> 21) & 31) in hi:
                lo = w & 0xFFFF
                if lo & 0x8000:
                    lo -= 0x10000
                t = self.cstr((hi[(w >> 21) & 31] + lo) & 0xFFFFFFFF)
                if t:
                    out.add(norm(t))
        return frozenset(out)


def norm(t):
    t = re.sub(r'^[EW][0-9A-Fa-f]{5,9}:? ?', '', t)
    return re.sub(r'[^A-Za-z]+', ' ', t).strip().lower()


def key(w):
    op = w >> 26
    if op in (2, 3):
        return op << 26
    if op == 0 or op in (1, 4, 5, 6, 7, 20, 21, 22, 23, 16, 17, 18, 28):
        return w
    if op == 15:
        return w & 0xFFFF0000
    rs = (w >> 21) & 31
    if rs == 29:
        return w
    return w & 0xFFFF0000


def main():
    iw = Exe(sys.argv[1], sys.argv[2])
    b3 = Exe(sys.argv[3], sys.argv[4])
    m, rb, kind = {}, {}, {}

    def add(x, y, k):
        if x in m or y in rb:
            return False
        m[x] = y
        rb[y] = x
        kind[x] = k
        return True

    def exact():
        n = 0
        di, db = collections.defaultdict(list), collections.defaultdict(list)
        for _, s, e in iw.rows:
            if s not in m and e - s >= 8:
                di[iw.sig(s)].append(s)
        for _, s, e in b3.rows:
            if s not in rb and e - s >= 8:
                db[b3.sig(s)].append(s)
        for k, la in di.items():
            lb = db.get(k)
            if lb and len(la) == 1 and len(lb) == 1:
                n += add(la[0], lb[0], 'exact')
        return n

    def graph():
        n = 0
        for ia, ba in list(m.items()):
            ci, cb = iw.calls(ia), b3.calls(ba)
            if len(ci) != len(cb):
                continue
            for x, y in zip(ci, cb):
                if x in m or y in rb or x not in iw.funcs or y not in b3.funcs:
                    continue
                si, sb = iw.sig(x), b3.sig(y)
                if len(si) != len(sb):
                    if not (0.8 <= len(si) / max(1, len(sb)) <= 1.25):
                        continue
                    if difflib.SequenceMatcher(None, si, sb, autojunk=False).ratio() < 0.8:
                        continue
                else:
                    diff = sum(1 for p, q in zip(si, sb) if p != q)
                    if diff > max(2, len(si) // 20):
                        continue
                n += add(x, y, 'graph')
        return n

    def fuzzy():
        def grams(x, s):
            k = x.sig(s)
            return set(k[i:i + 4] for i in range(len(k) - 3))
        gi = {s: grams(iw, s) for _, s, e in iw.rows if s not in m and e - s >= 24}
        gb = {s: grams(b3, s) for _, s, e in b3.rows if s not in rb and e - s >= 24}
        ii, ib = collections.defaultdict(list), collections.defaultdict(list)
        for s, g in gi.items():
            for t in g:
                ii[t].append(s)
        for s, g in gb.items():
            for t in g:
                ib[t].append(s)

        def best(g, inv, x, xs, other):
            cnt = collections.Counter()
            for t in g:
                l = inv.get(t)
                if l and len(l) < 40:
                    cnt.update(l)
            res = []
            for y, c in cnt.most_common(6):
                sa, sb = x.sig(xs), other.sig(y)
                if not (0.75 <= len(sa) / max(1, len(sb)) <= 1.33):
                    continue
                res.append((difflib.SequenceMatcher(None, sa, sb, autojunk=False).ratio(), y))
            res.sort(reverse=True)
            return res
        n = 0
        for xs, g in sorted(gi.items()):
            r = best(g, ib, iw, xs, b3)
            if not r or r[0][0] < 0.85 or (len(r) > 1 and r[1][0] > r[0][0] - 0.08):
                continue
            y = r[0][1]
            if y in rb:
                continue
            back = best(gb[y], ii, b3, y, iw)
            if not back or back[0][1] != xs:
                continue
            n += add(xs, y, 'fuzzy%d' % int(r[0][0] * 100))
        return n

    def strings():
        di, db = collections.defaultdict(list), collections.defaultdict(list)
        for _, s, e in iw.rows:
            if s not in m:
                t = iw.strings(s)
                if t:
                    di[t].append(s)
        for _, s, e in b3.rows:
            if s not in rb:
                t = b3.strings(s)
                if t:
                    db[t].append(s)
        n = 0
        for k, la in di.items():
            lb = db.get(k)
            if lb and len(la) == 1 and len(lb) == 1:
                n += add(la[0], lb[0], 'string')
        return n

    def string1():
        # a string referenced by one function on each side
        def owners(x, done):
            d = collections.defaultdict(set)
            for _, s_, e in x.rows:
                for t in x.strings(s_):
                    d[t].add(s_)
            return d
        oi, ob = owners(iw, m), owners(b3, rb)
        n = 0
        votes = collections.defaultdict(collections.Counter)
        for t, si in oi.items():
            sb = ob.get(t)
            if sb and len(si) == 1 and len(sb) == 1 and len(t) > 12:
                votes[next(iter(si))][next(iter(sb))] += 1
        for x, c in votes.items():
            if len(c) == 1:
                y = next(iter(c))
                lx, ly = iw.funcs[x][1] - x, b3.funcs[y][1] - y
                if 0.5 <= lx / max(4, ly) <= 2:
                    n += add(x, y, 'string1')
        return n

    def callees():
        # the same calls in the same order, every callee matched already (at least two calls)
        db = collections.defaultdict(list)
        for _, s_, e in b3.rows:
            if s_ not in rb:
                c = tuple(b3.calls(s_))
                if len(c) >= 2:
                    db[c].append(s_)
        di = collections.defaultdict(list)
        for _, s_, e in iw.rows:
            if s_ in m:
                continue
            c = iw.calls(s_)
            if len(c) >= 2 and all(x in m for x in c):
                di[tuple(m[x] for x in c)].append(s_)
        n = 0
        for k, la in di.items():
            lb = db.get(k)
            if lb and len(la) == 1 and len(lb) == 1:
                x, y = la[0], lb[0]
                lx, ly = iw.funcs[x][1] - x, b3.funcs[y][1] - y
                if 0.5 <= lx / max(4, ly) <= 2:
                    n += add(x, y, 'callees')
        return n

    def order():
        n = 0
        pairs = sorted((x, y) for x, y in m.items())
        for (xa, ya), (xb, yb) in zip(pairs, pairs[1:]):
            if yb <= ya:
                continue
            ia, ja = bisect.bisect_right(iw.order, xa), bisect.bisect_left(iw.order, xb)
            ib_, jb = bisect.bisect_right(b3.order, ya), bisect.bisect_left(b3.order, yb)
            xs, ys = iw.order[ia:ja], b3.order[ib_:jb]
            if not xs or len(xs) != len(ys) or len(xs) > 24:
                continue
            for x, y in zip(xs, ys):
                lx, ly = iw.funcs[x][1] - x, b3.funcs[y][1] - y
                if x in m or y in rb or not (0.6 <= lx / max(4, ly) <= 1.67):
                    continue
                n += add(x, y, 'order')
        return n

    tot = collections.Counter()
    for rnd in range(6):
        got = 0
        for name, fn in (('exact', exact), ('graph', graph), ('string', strings), ('string1', string1), ('callees', callees), ('fuzzy', fuzzy), ('graph', graph), ('order', order)):
            k = fn()
            tot[name] += k
            got += k
        print('round %d: %d new (%d total)' % (rnd + 1, got, len(m)))
        if not got:
            break
    with open(sys.argv[5], 'w') as f:
        for a in sorted(m):
            f.write('%08x %08x %s %s\n' % (a, m[a], kind[a], iw.funcs[a][0]))
    named = 0
    with open(sys.argv[6], 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['Name', 'Start', 'End', 'Size'])
        for n, s, e in b3.rows:
            if s in rb:
                iname = iw.funcs[rb[s]][0]
                if not iname.startswith(('FUN_', 'gap_')):
                    n = iname
                    named += 1
            wr.writerow([n, '0x%08x' % s, '0x%08x' % e, e - s])
    print('IW functions %d, B3 functions %d; matched %d (%s); B3 functions given IW names %d'
          % (len(iw.rows), len(b3.rows), len(m), ', '.join('%s %d' % kv for kv in tot.items()), named))


if __name__ == '__main__':
    main()
