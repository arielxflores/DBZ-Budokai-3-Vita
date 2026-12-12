#!/usr/bin/env python3
"""A function map for an executable that has no Ghidra project (Budokai 3's SLUS_209.98).
   find_funcs.py <elf> <text end hex> <out.csv>

Function starts: the entry point, every jal target in the code, and the first instruction after a function's end.
A function ends at a jr ra (or a j out of it) with its delay slot, when no branch seen so far in the function
goes past it; padding (nop words) after an end is skipped. Switch tables are left to the recompiler (emit.py
extends a function over the cases past its end), and addresses reached only through pointers to config/entries
(fnptrs.py), as for Infinite World."""
import csv, struct, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'iwrecomp'))
from r5900 import decode  # noqa: E402

TEXT = 0x100000


def main():
    elf = open(sys.argv[1], 'rb').read()
    text_end = int(sys.argv[2], 16)
    entry, = struct.unpack_from('<I', elf, 24)

    def word(a):
        return struct.unpack_from('<I', elf, a - TEXT + 0x80)[0]

    starts = {TEXT, entry}
    for a in range(TEXT, text_end, 4):
        w = word(a)
        if w >> 26 == 3:
            t = (w & 0x3FFFFFF) << 2
            if TEXT <= t < text_end:
                starts.add(t)
    # walk: from each known start, find the end; the next non-padding word after an end is a start too
    funcs = {}
    pending = sorted(starts)
    seen = set()
    while pending:
        s = pending.pop(0)
        if s in seen or s >= text_end:
            continue
        seen.add(s)
        far = s
        a = s
        end = None
        while a < text_end:
            i = decode(word(a), a)
            if i.kind == 'branch':
                far = max(far, i.branch_target)
            if i.kind == 'jump' and s <= i.target < text_end and i.target > a:
                # a j forward inside the function (not a tail call) keeps it going
                nxt_start = min((x for x in starts if x > s), default=text_end)
                if i.target < nxt_start:
                    far = max(far, i.target)
            if (i.kind == 'jr' and i.rs == 31) or (i.kind == 'jump' and not (s <= i.target <= far)) or i.op == 'eret':
                if far <= a + 4:
                    end = a + 8
                    break
            a += 4
        if end is None:
            end = text_end
        funcs[s] = end
        n = end
        if end - 4 in starts:
            # (the jr's delay slot is a function's first instruction: SDK assembly such as sceSifInitRpc, which a
            #  "jr ra" stub ends right into; that function goes on past it, no new start after the slot)
            continue
        while n < text_end and word(n) == 0:
            n += 4
        if n < text_end and n not in seen:
            starts.add(n)
            pending.append(n)
            pending.sort()
    # ends: never past the next start
    ss = sorted(set(funcs) | starts)
    rows = []
    for k, s in enumerate(ss):
        if s >= text_end:
            continue
        nxt = ss[k + 1] if k + 1 < len(ss) else text_end
        e = min(funcs.get(s, nxt), nxt)
        if e <= s:
            e = nxt
        rows.append(('FUN_%08x' % s, s, e))
    with open(sys.argv[3], 'w', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['Name', 'Start', 'End', 'Size'])
        for n, s, e in rows:
            wr.writerow([n, '0x%08x' % s, '0x%08x' % e, e - s])
    print('functions: %d (jal targets %d)' % (len(rows), len(starts)))


if __name__ == '__main__':
    main()
