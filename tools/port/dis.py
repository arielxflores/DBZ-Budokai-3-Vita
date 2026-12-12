#!/usr/bin/env python3
"""dis.py <elf> <start hex> <end hex>: a readable listing of the R5900 code in [start, end) (the port's own decoder,
tools/iwrecomp/r5900.py): address, word, mnemonic and operands by register name, branch targets, the lui + addiu /
ori pairs' addresses."""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'iwrecomp'))
from r5900 import decode  # noqa: E402

R = ['zero', 'at', 'v0', 'v1', 'a0', 'a1', 'a2', 'a3', 't0', 't1', 't2', 't3', 't4', 't5', 't6', 't7',
     's0', 's1', 's2', 's3', 's4', 's5', 's6', 's7', 't8', 't9', 'k0', 'k1', 'gp', 'sp', 'fp', 'ra']


def main():
    elf = open(sys.argv[1], 'rb').read()
    s, e = int(sys.argv[2], 16), int(sys.argv[3], 16)
    word = lambda a: struct.unpack_from('<I', elf, a - 0x100000 + 0x80)[0]
    hi = {}
    for a in range(s, e, 4):
        w = word(a)
        i = decode(w, a)
        op = w >> 26
        rs, rt, rd = (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31
        imm = w & 0xFFFF
        simm = imm - 0x10000 if imm & 0x8000 else imm
        txt = i.op
        if i.kind == 'branch':
            txt += ' %s, %s -> %x' % (R[rs], R[rt], i.branch_target)
        elif i.op in ('jal', 'j'):
            txt += ' %x' % i.target
        elif i.op in ('jr', 'jalr'):
            txt += ' %s' % R[rs]
        elif op == 15:
            txt += ' %s, 0x%x' % (R[rt], imm)
            hi[rt] = imm << 16
        elif op in (8, 9, 12, 13, 14, 10, 11, 24, 25):
            txt += ' %s, %s, %d' % (R[rt], R[rs], simm if op in (8, 9, 10, 24, 25) else imm)
            if rs in hi and op in (9, 13):
                txt += '   ; = %x' % ((hi[rs] + simm) & 0xFFFFFFFF if op == 9 else hi[rs] | imm)
        elif 32 <= op <= 63 or op in (26, 27, 30, 31):
            base = R[rs]
            reg = ('f%d' % rt) if op in (49, 57) else ('vf%d' % rt) if op in (54, 62) else R[rt]
            txt += ' %s, %d(%s)' % (reg, simm, base)
            if rs in hi:
                txt += '   ; = %x' % ((hi[rs] + simm) & 0xFFFFFFFF)
            if rs == 28:
                txt += '   ; gp%+d' % simm
        elif op == 0 and w != 0:
            sa = (w >> 6) & 31
            if (w & 63) in (0, 2, 3, 0x38, 0x3a, 0x3b, 0x3c, 0x3e, 0x3f):
                txt += ' %s, %s, %d' % (R[rd], R[rt], sa)
            else:
                txt += ' %s, %s, %s' % (R[rd], R[rs], R[rt])
        elif op == 17:
            txt += ' fmt %d ft f%d fs f%d fd f%d (rt %s)' % (rs, rt, rd, (w >> 6) & 31, R[rt])
        elif op == 18:
            txt += ' (cop2 %08x: ft vf%d fs vf%d fd vf%d rt %s)' % (w, rt, rd, (w >> 6) & 31, R[rt])
        if i.kind in ('branch',) or i.op in ('jal', 'j', 'jr', 'jalr'):
            hi = {}
        elif op != 15 and op != 0 and not (32 <= op <= 63):
            hi.pop(rt, None)
        print('%06x  %08x  %s' % (a, w, txt))


if __name__ == '__main__':
    main()
