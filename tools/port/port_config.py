#!/usr/bin/env python3
"""Budokai 3's recompiler configuration from Infinite World's, through the function map:
   port_config.py   (run from the repository's top folder)
writes config/b3/hle.txt (the library functions the runtime stands in for, at Budokai 3's addresses) and
config/b3/names.txt (Budokai 3's functions the runtime calls or wraps, named as Infinite World's so that the
runtime's references bind to them). Sections of IW's hle.txt left out for now are listed in SKIP."""
import re, glob

fmap = {}
for l in open('config/iw2b3_funcs.map'):
    a, b, k, n = l.split()[:4]
    fmap[int(a, 16)] = (int(b, 16), k)
# found by hand (tools/port notes in NEXT.md): IW address -> B3 address
MANUAL = {
    0x10e270: 0x116550,   # scePadInit (IW's is split by Ghidra at 0x10e2f8; B3's is one function)
    0x10e968: 0x116bf8,   # scePadGetDmaStr (B3's older libpad: no DI / EI around it)
    0x111cd8: 0x119e30,   # sceMcEnd
    0x111d98: 0x119e98,   # sceMcChangeThreadPriority (IW's entry 0x10 into Ghidra's 0x111d88)
    0x127f20: 0x12fa30,   # qcopy64
    # Sofdec (B3's CRI is older: no stubs in front of these)
    0x18abd8: 0x1867c8,   # mwPlyStartFname
    0x18fac0: 0x18a638,   # mwPlyStartFnameLp
    0x18b050: 0x186a98,   # mwSfdStop
    0x187840: 0x184548,   # mwPlyDestroy
    # (B3 build 12) the two the game reaches through the handle's function table (0x3dd0b0: +0x20, +0x2c), which the
    # matcher did not pair (IW's have a stub in front)
    0x18cec8: 0x188230,   # mwPlyGetStat
    0x18d540: 0x1886e0,   # mwPlySetOutVol (B3's mwSfdSetOutVol)
    # a mesh's packets (hle_mesh.c): IW's FUN_001327f0 and what it calls, B3's the same code at other addresses
    # (read instruction by instruction; the function map's matcher missed them: Ghidra split IW's in two)
    0x1327f0: 0x138e40,   # the mesh's packets
    0x133770: 0x139de0,   # the VU1 program's tag
    0x1334a0: 0x139b40,   # the textures' CALLs
    0x1413b0: 0x147050,   # the texture lookup
    0x141800: 0x1474b0,   # the texture context's lookup
}
# call sites that do not carry by offset (B3's function laid out otherwise): IW site -> B3 site (the jal)
MANUAL_SITES = {0x132a34: 0x1390a0, 0x132a80: 0x1390f0, 0x132ae8: 0x139158, 0x132ab8: 0x139128}
# not stood in for yet in Budokai 3 (each needs checking against B3's code first)
SKIP = {'hle_sceSifSetDma',      # B3's libkernel: a system call (kernel.c handles 0x77)
        'hle_cri_error',
        # movies (movie.c, B3 build 12): in, but for three Budokai 3's game never calls (no wrapper of GetStat, no
        # GetTime, no subtitles: its movie module, 0x142f40-0x1445a0, reads only the status, the frame and the volume)
        'hle_mwPlyGetStatEx', 'hle_mwPlyGetTime', 'hle_mwPlySubtitle',
        'hle_screen_matrix',      # widescreen (wide.c): B3's projection to check first
        'hle_adxm_lock', 'hle_adxm_unlock',   # their data addresses to carry over first
        # (IW builds 219-262) Infinite World's own screens and data: its mesh packets (no B3 match), the HUD's and the
        # cameras' 16:9 hooks, its menus' and Options' hooks, the missions' clock. (In: the bone chains, B3's 0x2a3660
        # IW's 0x262970 with its branch-likelies as plain branches; the 2D batch's end, 0x138990, one nop more.)
        'hle_hud_draw', 'hle_timer_draw',
        'hle_cam_set', 'hle_cam_set2', 'hle_mission_clock', 'hle_cursor_step',
        # (B3 build 13: in) 'hle_tex_render', Menu_TextureRenderFunc_ 0x230fc0, and 'hle_help_set', the help set
        # 0x2db7c0: the Settings screen's (ux_b3opt.h)
        'hle_opt_screen_page'}

def b3(a):
    if a in MANUAL:
        return MANUAL[a]
    if a in fmap:
        return fmap[a][0]
    return None

import bisect, struct
B3ELF = open('SLUS_209.98', 'rb').read()
IWELF = open('SLUS_218.42', 'rb').read()
def word(elf, a):
    return struct.unpack_from('<I', elf, a - 0x100000 + 0x80)[0]
iw_starts = sorted(fmap)
import csv
b3_starts = sorted(int(r['Start'], 16) for r in csv.DictReader(open('b3_funcs_raw.csv')))

def b3_site(a):
    """a call site inside a function (hle.txt "site": the jal there calls the stand-in): carried by the containing
    function's offset when the two functions are equal (an exact match), else only when the B3 word at that offset is
    a jal to the B3 counterpart of the IW jal's target"""
    if a in MANUAL_SITES:
        return MANUAL_SITES[a]
    k = bisect.bisect_right(iw_starts, a) - 1
    if k < 0:
        return None
    fs = iw_starts[k]
    t, kind = fmap[fs]
    b = t + (a - fs)
    wi, wb = word(IWELF, a), word(B3ELF, b)
    if wi >> 26 != 3:
        return None
    ti = (wi & 0x3FFFFFF) << 2
    if wb >> 26 == 3 and b3(ti) == (wb & 0x3FFFFFF) << 2:
        return b
    # (a near match: the function moved by an instruction or two) the one call of the same function in each
    def calls(elf, s, e, tgt):
        return [x for x in range(s, e, 4) if word(elf, x) >> 26 == 3 and (word(elf, x) & 0x3FFFFFF) << 2 == tgt]
    ie = iw_starts[k + 1] if k + 1 < len(iw_starts) else fs + 0x1000
    j = bisect.bisect_right(b3_starts, t)
    be = b3_starts[j] if j < len(b3_starts) else t + 0x1000
    ci, cb = calls(IWELF, fs, ie, ti), calls(B3ELF, t, be, b3(ti) or 0)
    return cb[0] if len(ci) == 1 and len(cb) == 1 else None

out = ['# generated by tools/port/port_config.py from config/hle.txt (Infinite World) and the function map']
missing = []
for l in open('config/hle.txt'):
    if not l.strip() or l.startswith('#'):
        out.append(l.rstrip())
        continue
    if l.split()[0] == 'site':
        a, f = int(l.split()[1], 16), l.split()[2]
        t = None if f in SKIP else b3_site(a)
        out.append('site %08x %s' % (t, f) if t else '# site ???????? %s   (IW %08x: %s)' % (f, a, 'not yet' if f in SKIP else 'no matching call'))
        continue
    a, f = l.split()[:2]
    flags = l.split('#')[0].split()[2:]   # ("asguest": calls to it store and reload as calls to the guest function)
    a = int(a, 16)
    if f in SKIP:
        out.append('# %08x %s   (IW %08x: not yet)' % (b3(a) or 0, f, a))
        continue
    t = b3(a)
    if t is None:
        missing.append((a, f))
        out.append('# ???????? %s   (IW %08x: no match)' % (f, a))
        continue
    out.append(' '.join(['%08x %s' % (t, f)] + flags))
# Budokai 3's own (no Infinite World counterpart)
out.append('# Budokai 3 only')
out.append('site 002e6e44 hle_b3_list_step   # (build 15) the Settings main page\'s cursor step (0x2dbf90): its rows in our order (ux_b3opt.h)')
open('config/b3/hle.txt', 'w').write('\n'.join(out) + '\n')
# functions the runtime names directly
refs = set()
for p in glob.glob('runtime/**/*.c', recursive=True):
    for x in re.findall(r'F_00([0-9a-f]{6})', open(p, errors='ignore').read()):
        refs.add(int('00' + x, 16))
names = []
nomatch = []
for r in sorted(refs):
    t = b3(r)
    if t is None:
        nomatch.append(r)
    else:
        names.append('%08x F_%08x' % (t, r))
open('config/b3/names.txt', 'w').write('# B3 address, the IW name the runtime uses (generated by tools/port/port_config.py)\n' + '\n'.join(names) + '\n')
print('hle: %d unmatched %s' % (len(missing), missing))
print('names: %d; runtime references without a B3 match: %s' % (len(names), ' '.join('%08x' % r for r in nomatch)))
