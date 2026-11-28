#!/usr/bin/env python3
"""A Z80 instruction decoder (our own module: the tests decode the
native's own code with it, and it holds no table or byte of any ROM).

decode(mem, pc) -> Ins or None: the instruction at pc in mem (bytes or a
list), its length, its text with {nn} (a 16-bit operand, maybe an
address), {t} (a branch target) and {n}/{d} placeholders, its flow
('seq', 'jump', 'cjump', 'ijump', 'call', 'ret', 'cret') and target.  Undocumented or
alternative encodings decode with raw=True.

Its users: tools/native/logic_diff.py (the mutants' places), logic_spec.py,
flow_diff.py (find) and sound_test.py.
"""

R = ['b', 'c', 'd', 'e', 'h', 'l', '(hl)', 'a']
RP = ['bc', 'de', 'hl', 'sp']
RP2 = ['bc', 'de', 'hl', 'af']
CC = ['nz', 'z', 'nc', 'c', 'po', 'pe', 'p', 'm']
ALU = ['add a,', 'adc a,', 'sub ', 'sbc a,', 'and ', 'xor ', 'or ', 'cp ']
ROT = ['rlc', 'rrc', 'rl', 'rr', 'sla', 'sra', None, 'srl']   # sll: undocumented
BLOCK = {(4, 0): 'ldi', (4, 1): 'cpi', (4, 2): 'ini', (4, 3): 'outi',
         (5, 0): 'ldd', (5, 1): 'cpd', (5, 2): 'ind', (5, 3): 'outd',
         (6, 0): 'ldir', (6, 1): 'cpir', (6, 2): 'inir', (6, 3): 'otir',
         (7, 0): 'lddr', (7, 1): 'cpdr', (7, 2): 'indr', (7, 3): 'otdr'}


class Ins:
    """A decoded instruction.  `text` may hold {nn} (16-bit operand, maybe
    an address), {t} (branch target) and {n}/{d} placeholders."""

    def __init__(self, length, text, flow='seq', target=None, nn=None, nn_kind=None,
                 n=None, d=None, raw=False):
        self.length, self.text, self.flow, self.target = length, text, flow, target
        self.nn, self.nn_kind, self.n, self.d, self.raw = nn, nn_kind, n, d, raw


def hx(v, digits=2):
    return '#%0*X' % (digits, v)


def s8(v):
    return v - 256 if v > 127 else v


def decode(mem, pc):
    """Decode the instruction at pc; None if it can't be (out of range)."""
    ins = _decode(mem, pc)
    if ins is None or pc + ins.length > len(mem):
        return None
    return ins


def _decode(mem, pc):
    def b(i):
        return mem[pc + i] if pc + i < len(mem) else None

    op = b(0)
    if op is None:
        return None
    if op in (0xDD, 0xFD):
        return decode_index(mem, pc, 'ix' if op == 0xDD else 'iy')
    if op == 0xCB:
        o = b(1)
        if o is None:
            return None
        return decode_cb(o, 2, R[o & 7])
    if op == 0xED:
        return decode_ed(mem, pc)
    x, y, z, p, q = op >> 6, (op >> 3) & 7, op & 7, (op >> 4) & 3, (op >> 3) & 1
    nn = (b(1) or 0) | (b(2) or 0) << 8
    n = b(1)
    if x == 0:
        if z == 0:
            if y == 0:
                return Ins(1, 'nop')
            if y == 1:
                return Ins(1, "ex af,af'")
            t = (pc + 2 + s8(n)) & 0xFFFF
            if y == 2:
                return Ins(2, 'djnz {t}', 'cjump', t)
            if y == 3:
                return Ins(2, 'jr {t}', 'jump', t)
            return Ins(2, 'jr %s,{t}' % CC[y - 4], 'cjump', t)
        if z == 1:
            if q == 0:
                return Ins(3, 'ld %s,{nn}' % RP[p], nn=nn, nn_kind='imm')
            return Ins(1, 'add hl,%s' % RP[p])
        if z == 2:
            forms = [['ld (bc),a', 'ld (de),a', 'ld ({nn}),hl', 'ld ({nn}),a'],
                     ['ld a,(bc)', 'ld a,(de)', 'ld hl,({nn})', 'ld a,({nn})']]
            t = forms[q][p]
            if '{nn}' in t:
                return Ins(3, t, nn=nn, nn_kind='mem')
            return Ins(1, t)
        if z == 3:
            return Ins(1, '%s %s' % ('inc' if q == 0 else 'dec', RP[p]))
        if z == 4:
            return Ins(1, 'inc %s' % R[y])
        if z == 5:
            return Ins(1, 'dec %s' % R[y])
        if z == 6:
            return Ins(2, 'ld %s,{n}' % R[y], n=n)
        return Ins(1, ['rlca', 'rrca', 'rla', 'rra', 'daa', 'cpl', 'scf', 'ccf'][y])
    if x == 1:
        if op == 0x76:
            return Ins(1, 'halt')
        return Ins(1, 'ld %s,%s' % (R[y], R[z]))
    if x == 2:
        return Ins(1, ALU[y] + R[z])
    # x == 3
    if z == 0:
        return Ins(1, 'ret %s' % CC[y], 'cret')
    if z == 1:
        if q == 0:
            return Ins(1, 'pop %s' % RP2[p])
        return [Ins(1, 'ret', 'ret'), Ins(1, 'exx'), Ins(1, 'jp (hl)', 'ijump'),
                Ins(1, 'ld sp,hl')][p]
    if z == 2:
        return Ins(3, 'jp %s,{t}' % CC[y], 'cjump', nn)
    if z == 3:
        if y == 0:
            return Ins(3, 'jp {t}', 'jump', nn)
        if y == 2:
            return Ins(2, 'out ({n}),a', n=n)
        if y == 3:
            return Ins(2, 'in a,({n})', n=n)
        return Ins(1, [None, None, None, None, 'ex (sp),hl', 'ex de,hl', 'di', 'ei'][y])
    if z == 4:
        return Ins(3, 'call %s,{t}' % CC[y], 'call', nn)
    if z == 5:
        if q == 0:
            return Ins(1, 'push %s' % RP2[p])
        return Ins(3, 'call {t}', 'call', nn)        # p == 0 (others are prefixes)
    if z == 6:
        return Ins(2, ALU[y] + '{n}', n=n)
    return Ins(1, 'rst %s' % hx(y * 8), 'call', y * 8)


def decode_cb(o, length, operand, raw_ok=True):
    x, y, z = o >> 6, (o >> 3) & 7, o & 7
    if x == 0:
        if ROT[y] is None:
            return Ins(length, 'sll ' + operand, raw=True)
        return Ins(length, '%s %s' % (ROT[y], operand))
    return Ins(length, '%s %d,%s' % (['', 'bit', 'res', 'set'][x], y, operand))


def decode_ed(mem, pc):
    if pc + 1 >= len(mem):
        return None
    op = mem[pc + 1]
    x, y, z, p, q = op >> 6, (op >> 3) & 7, op & 7, (op >> 4) & 3, (op >> 3) & 1
    nn = (mem[pc + 2] if pc + 2 < len(mem) else 0) | (mem[pc + 3] if pc + 3 < len(mem) else 0) << 8
    if x == 1:
        if z == 0:
            return Ins(2, 'in %s,(c)' % R[y], raw=(y == 6))
        if z == 1:
            return Ins(2, 'out (c),%s' % R[y], raw=(y == 6))
        if z == 2:
            return Ins(2, '%s hl,%s' % ('sbc' if q == 0 else 'adc', RP[p]))
        if z == 3:
            t = ('ld ({nn}),%s' if q == 0 else 'ld %s,({nn})') % RP[p]
            # ED 63 / ED 6B duplicate the unprefixed hl forms
            return Ins(4, t, nn=nn, nn_kind='mem', raw=(p == 2))
        if z == 4:
            return Ins(2, 'neg', raw=(y != 0))
        if z == 5:
            if y == 1:
                return Ins(2, 'reti', 'ret')
            return Ins(2, 'retn', 'ret', raw=(y != 0))
        if z == 6:
            im = {0: '0', 2: '1', 3: '2'}.get(y)
            return Ins(2, 'im %s' % (im or '?'), raw=im is None)
        if z == 7:
            t = ['ld i,a', 'ld r,a', 'ld a,i', 'ld a,r', 'rrd', 'rld', None, None][y]
            return Ins(2, t or 'nop', raw=t is None)
    if x == 2 and z <= 3 and y >= 4:
        return Ins(2, BLOCK[(y, z)])
    return Ins(2, 'ed nop', raw=True)


def decode_index(mem, pc, ix):
    """DD/FD prefixed: replace hl by ix/iy, (hl) by (ix+d)."""
    if pc + 1 >= len(mem):
        return None
    op = mem[pc + 1]
    if op == 0xCB:
        if pc + 3 >= len(mem):
            return None
        d, o = s8(mem[pc + 2]), mem[pc + 3]
        ins = decode_cb(o, 4, '(%s%+d)' % (ix, d))
        if (o & 7) != 6:
            ins.raw = True        # undocumented: also copies to a register
        return ins
    base = decode(mem, pc + 1)
    if base is None:
        return None
    if op in (0xDD, 0xED, 0xFD):
        return Ins(1, 'prefix', raw=True)
    t = base.text
    uses_hl = '(hl)' in t
    if uses_hl:
        d = s8(mem[pc + 2]) if pc + 2 < len(mem) else 0
        t = t.replace('(hl)', '(%s%+d)' % (ix, d))
        length = base.length + 2
        if op == 0x36:          # ld (ix+d),n: the immediate follows d
            n = mem[pc + 3] if pc + 3 < len(mem) else 0
            return Ins(4, t.replace('{n}', hx(n)))
        if base.n is not None:
            base.n = mem[pc + 3]
        ins = Ins(length, t, base.flow, base.target, base.nn, base.nn_kind, base.n)
        # ld h,(ix+d) / ld (ix+d),l keep plain h and l
        return ins
    if op == 0xE9:
        return Ins(2, 'jp (%s)' % ix, 'ijump')
    if op in (0xE1, 0xE5, 0xE3, 0xF9, 0x21, 0x22, 0x2A, 0x23, 0x2B, 0x09, 0x19, 0x29, 0x39):
        t = t.replace('hl', ix)
        if base.nn is not None:
            nn = mem[pc + 2] | mem[pc + 3] << 8
            return Ins(base.length + 1, t, nn=nn, nn_kind=base.nn_kind)
        return Ins(base.length + 1, t)
    # h/l/ixh/ixl forms and prefixes on instructions that ignore them
    return Ins(base.length + 1, '%s %s' % (ix, t), base.flow, base.target, base.nn,
               base.nn_kind, base.n, raw=True)
