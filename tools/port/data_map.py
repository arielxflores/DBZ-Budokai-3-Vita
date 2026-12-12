#!/usr/bin/env python3
"""Infinite World's data addresses carried over to Budokai 3 through the functions matched by match_funcs.py:
in a pair of matched functions of the same length whose instructions agree with addresses masked, every address
the two compute (lui + addiu / ori / a load or store off that register, and gp-relative loads and stores) is a
pair. An address gets its partner when the pairs agree (votes); the map also gives each pair's distance, so an
address inside a known object (a table's field) can be carried by the object's shift.
   data_map.py <iw elf> <iw funcs.csv> <b3 elf> <b3 funcs.csv> <iw2b3 function map> <out data map>
   data_map.py ... --query 0x4acd58 0x424910 ...      (prints each address's partner)"""
import collections, csv, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from match_funcs import Exe  # noqa: E402

TEXT = 0x100000


def gp_of(x):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'iwrecomp'))
    from emit import Program
    return Program(x.path).gp


def _gp_of_unused(x):
    # lui a0 / addiu a0 / or gp, a0, zero in the start-up code (as emit.py finds it)
    for a in range(0x100008, 0x100400, 4):
        w = x.word(a)
        if w == 0x0080e025 or w == 0x0080e02d:
            hi = lo = None
            for b in range(a - 4, a - 40, -4):
                v = x.word(b)
                if v >> 26 == 15 and (v >> 16) & 31 == 4 and hi is None:
                    hi = (v & 0xFFFF) << 16
                if v >> 26 == 9 and (v >> 16) & 31 == 4 and lo is None:
                    lo = v & 0xFFFF
                    lo = lo - 0x10000 if lo & 0x8000 else lo
            if hi is not None and lo is not None:
                return (hi + lo) & 0xFFFFFFFF
    return None


def addrs(x, s, e, gp):
    """the address each instruction computes, by position: {index: address}"""
    hi = {}
    out = {}
    for k, a in enumerate(range(s, e, 4)):
        w = x.word(a)
        op = w >> 26
        rs, rt = (w >> 21) & 31, (w >> 16) & 31
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        if op == 15:
            hi[rt] = imm << 16
            continue
        if op in (9, 13) and rs in hi:
            out[k] = (hi[rs] + simm) & 0xFFFFFFFF if op == 9 else hi[rs] | imm
            if rt != rs:
                hi.pop(rt, None)
            else:
                hi.pop(rt, None)
            continue
        if (32 <= op <= 63 or op in (26, 27, 30, 31)) and rs in hi:
            out[k] = (hi[rs] + simm) & 0xFFFFFFFF
            if 32 <= op <= 39 or op in (26, 27, 30, 49, 54, 55):   # loads overwrite rt
                hi.pop(rt, None)
            continue
        if (32 <= op <= 63 or op in (26, 27, 30, 31)) and rs == 28 and gp:
            out[k] = (gp + simm) & 0xFFFFFFFF
            continue
        if op in (2, 3) or (op == 0 and (w & 63) in (8, 9)):
            hi = {}
        # anything else writing rt / rd ends a pending hi
        if op != 0:
            hi.pop(rt, None)
        else:
            hi.pop((w >> 11) & 31, None)
    return out


def main():
    iw = Exe(sys.argv[1], sys.argv[2])
    b3 = Exe(sys.argv[3], sys.argv[4])
    fmap = {}
    for line in open(sys.argv[5]):
        a, b = line.split()[:2]
        fmap[int(a, 16)] = int(b, 16)
    gi, gb = gp_of(iw), gp_of(b3)
    votes = collections.defaultdict(collections.Counter)
    for x, y in fmap.items():
        if x not in iw.funcs or y not in b3.funcs:
            continue
        ax = addrs(iw, x, iw.funcs[x][1], gi)
        ay = addrs(b3, y, b3.funcs[y][1], gb)
        si, sb = iw.sig(x), b3.sig(y)
        if si == sb:
            pairs = [(k, k) for k in range(len(si))]
        else:
            # the instructions both have, aligned (a function that changed a little between the games)
            import difflib
            pairs = []
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, si, sb, autojunk=False).get_opcodes():
                if tag == 'equal' or (tag == 'replace' and i2 - i1 == j2 - j1):
                    pairs += [(i1 + d, j1 + d) for d in range(i2 - i1)]
        for k, j in pairs:
            if k in ax and j in ay and ax[k] >= TEXT:
                votes[ax[k]][ay[j]] += 1
    dm = {}
    for v, c in votes.items():
        (w, n), = c.most_common(1)
        if n * 2 > sum(c.values()):
            dm[v] = w
    if '--query' in sys.argv:
        ks = sorted(dm)
        import bisect
        for q in sys.argv[sys.argv.index('--query') + 1:]:
            a = int(q, 16)
            if a in dm:
                print('%08x -> %08x (direct, %d votes)' % (a, dm[a], sum(votes[a].values())))
                continue
            k = bisect.bisect_right(ks, a) - 1
            lo = ks[k] if k >= 0 else None
            hi = ks[k + 1] if k + 1 < len(ks) else None
            print('%08x: nearest below %s (shift %s), above %s (shift %s)' % (
                a, '%08x' % lo if lo is not None else '-', '%+x' % (dm[lo] - lo) if lo is not None else '-',
                '%08x' % hi if hi is not None else '-', '%+x' % (dm[hi] - hi) if hi is not None else '-'))
        return
    with open(sys.argv[6], 'w') as f:
        f.write('# iw b3 (gp iw %08x b3 %08x)\n' % (gi or 0, gb or 0))
        for v in sorted(dm):
            f.write('%08x %08x\n' % (v, dm[v]))
    print('gp: IW %08x B3 %08x; data addresses paired: %d' % (gi or 0, gb or 0, len(dm)))


if __name__ == '__main__':
    main()
