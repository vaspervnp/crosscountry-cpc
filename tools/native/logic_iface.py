#!/usr/bin/env python3
"""The logic's interface (tools/native/data/iface.md): the logic's
variables (Vxxxx, v_..., course.py's ram_vars.asm) and the render state's
fields (src/native/state.asm) that the native's own code names, as its
sources have them, against the document's lists.

The logic: the units rehost.py places (logic and flow: generated into
build/native, not read here), the files iface.md's table of ours names
(File (ours) | Step: math.asm ...) and the routines of
src/native/course.asm and flow.asm its routines' table gives as `ours:
$xxxx` (flow.asm's flow_logo; their labels, and those named label_...
after them).  The native's own is every other line of src/native/*.asm
(course.asm's and flow.asm's routines the table says are `ours`: the
glue; the renderer, the disc, the sound, the core), and each name there
of a logic's variable or a render state's field is a use, of a kind (names as rasm reads them: any case; statements
apart where a line has several, a : between):

  r  read by name (ld a,(v_state))    w  written by name (ld (v_frame_job),a)
  a  its address taken (ld hl,v_slots; dw; v_scroll_table>>8): what goes through
     it, iface.md says
  d  defined here (v_sat: the sprite table's place, base 0)
  c  in a check (assert) or another's definition (equ)

check (make native-test's; no build needed, ~0.1 s): per variable and
field, the files and kinds of its uses the document's (a name the native
starts to use, or uses another way, is a change to the interface: write
it down first); every row in use; the fields state.asm's; a variable the
logic owns written by name by no native code; every routine of course.asm
and flow.asm with code or a variable classified, every label the table
names there.  Else what differs, exit 1.

list: the uses as the sources have them, as the tables' cells.

Usage: logic_iface.py [check|list]
"""
import collections
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
SRC = os.path.join(ROOT, 'src', 'native')
DOC = os.path.join(HERE, 'data', 'iface.md')
MIXED = ('course.asm', 'flow.asm')          # (the logic's routines and the glue, by the table)
STATE = 'state.asm'                         # (the render state's own definitions)
VAR = re.compile(r'\b(?:V[0-9A-F]{4}|v_[a-z0-9_]+)\b', re.I)     # (the logic's names: Vxxxx or v_...;
                                                                # in lower case here)
FIELD = re.compile(r'\brs(?:_[a-z0-9_]+)?\b', re.I)   # (lower case)
KINDS = 'rwadc'
# rasm's instructions (a line whose first word is one is code: the
# coverage takes them, logic_cover.py)
MNEMONICS = set('''adc add and bit call ccf cp cpd cpdr cpi cpir cpl daa dec di djnz ei ex exx
halt im in inc ind indr ini inir jp jr ld ldd lddr ldi ldir neg nop or otdr otir out outd outi
pop push res ret reti retn rl rla rlc rlca rld rr rra rrc rrca rrd rst sbc scf set sla sll sra
srl sub xor'''.split())


def code(line):
    """A line without its comment (a ; outside quotes; ex af,af' no quote)."""
    s = line.replace("af'", 'af_')
    q = None
    for i, ch in enumerate(s):
        if q:
            q = None if ch == q else q
        elif ch == '"':
            q = ch
        elif ch == ';':
            return line[:i].rstrip()
    return line.rstrip()


def split(rest):
    """A line's statements (rasm's: a : between, outside quotes)."""
    s = rest.replace("af'", 'af_')
    out, q, at = [], None, 0
    for i, ch in enumerate(s):
        if q:
            q = None if ch == q else q
        elif ch in '"\'':
            q = ch
        elif ch == ':':
            out.append(rest[at:i].strip())
            at = i + 1
    return out + [rest[at:].strip()]


def statements(path):
    """Per statement of a source: (its line's number, the line's label at
    column 0 or None (with its first statement), the statement, the
    label's kind: 'equ' for an equate, else '')."""
    for n, line in enumerate(open(path, errors='replace'), 1):
        c = code(line)
        label, rest, kind = None, c.strip(), ''
        m = re.match(r'([A-Za-z_][A-Za-z0-9_]*)(:?)\s*(.*)$', c)
        if m and c[:1] not in (' ', '\t', ''):
            label, rest = m.group(1), m.group(3)
            if re.match(r'equ\b', rest, re.I):
                kind = 'equ'
        parts = [rest] if kind == 'equ' else split(rest)
        for k, part in enumerate(parts):
            yield n, label if k == 0 else None, part, kind if k == 0 else ''


def found_in(text, state=False):
    """The logic's variables and render state's fields a statement names."""
    return ({v.lower() for v in VAR.findall(text)}
            | ({x.lower() for x in FIELD.findall(text)} if not state else set()))


def is_code(rest):
    return rest.split(' ')[0].split('\t')[0].lower() in MNEMONICS


def kind_of(name, rest, label, lkind):
    """The kind of a use of name in a statement (label: the line's)."""
    if label and label.lower() == name.lower():
        return 'd'
    if lkind == 'equ' or re.match(r'assert\b', rest, re.I):
        return 'c'
    m = re.match(r'(\w+)\s+(.*)$', rest)
    if not m:
        return 'a'
    mn, ops = m.group(1).lower(), [o.strip() for o in m.group(2).split(',')]
    for i, o in enumerate(ops):
        if re.search(r'\b%s\b' % name, o, re.I) and o.startswith('(') and o.endswith(')'):
            return 'w' if mn == 'ld' and i == 0 and len(ops) == 2 else 'r'
    return 'a'


# iface.md's tables read here and by logic_cover.py: their headers' first
# two cells
T_ROUTINES = ('Routine (labels)', 'File')
T_STEPS = ('Step', 'What')
T_FIELDS = ('Field', 'Bytes')
T_OURS = ('File (ours)', 'Step')
T_VARS = ('Variable', 'Owner')


def doc_tables(path=DOC):
    """iface.md's tables, by their headers' first two cells: [row cells]."""
    tables, cur = {}, None
    for line in open(path):
        if not line.startswith('|'):
            cur = None
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if cur is None:
            cur = tables.setdefault(tuple(cells[:2]), [])
        elif not set(''.join(cells)) <= set('-: '):
            cur.append(cells)
    return tables


def names(cell):
    return re.findall(r'`([^`]+)`', cell)


def ours(tables=None):
    """The table of ours (the files wholly the logic): {file: its step};
    none before its first."""
    tables = tables or doc_tables()
    return {names(c[0])[0]: c[1] for c in tables.get(T_OURS, [])}


def routines(tables=None):
    """The routines' table: per file {label: ('ours' (the native's: the
    glue) or 'ours: $xxxx' (the logic), its step or None)}."""
    tables = tables or doc_tables()
    out = collections.defaultdict(dict)
    for cells in tables[T_ROUTINES]:
        labels, f, role, step = cells[0], cells[1], cells[2], cells[3]
        for lab in names(labels):
            out[f][lab] = ('ours' if role == 'ours' else role, None if step in ('', '-', '—') else step)
    return out


def classify(f, label, table):
    """The routine a label of a mixed file belongs to: its own row, else
    the longest listed label it begins with and _ (or a listed name* it
    begins with); None: unclassified."""
    rows = table.get(f, {})
    if label in rows:
        return label
    best = None
    for lab in rows:
        stem = lab[:-1] if lab.endswith('*') else lab + '_'
        if label.startswith(stem) and (best is None or len(stem) > len(best[1])):
            best = lab, stem
    return best and best[0]


def scan(table, logic_files=()):
    """-> uses {name: {file: kinds}}, the problems found reading (the
    files logic_files the logic's, ours: not read)."""
    uses = collections.defaultdict(lambda: collections.defaultdict(set))
    problems = []
    for path in sorted(glob.glob(os.path.join(SRC, '*.asm'))):
        f = os.path.basename(path)
        if f in logic_files:
            continue
        region = None                       # (a mixed file's: the routine, its row)
        seen_code = collections.defaultdict(bool)
        for n, label, rest, lkind in statements(path):
            if label and lkind != 'equ' and f in MIXED:
                region = (label, classify(f, label, table))
            text = (label or '') + ' ' + rest
            found = found_in(text, f == STATE)
            logic = False
            if f in MIXED and (found or is_code(rest)):
                if region is None or region[1] is None:
                    where = region[0] if region else '(the file\'s start)'
                    if not seen_code[where]:
                        problems.append(f'{f}:{n}: {where} not in iface.md\'s routines\' table '
                                        '(the logic\'s or the glue: classify it)')
                    seen_code[where] = True
                    continue
                logic = table[f][region[1]][0] != 'ours'
            if logic:
                continue
            for name in found:
                uses[name][f].add(kind_of(name, rest, label, lkind))
    for f, rows in table.items():
        labels = set(lab for _, lab, _, _ in statements(os.path.join(SRC, f)) if lab)
        for lab in rows:
            if not (lab in labels or lab.endswith('*') and any(x.startswith(lab[:-1]) for x in labels)):
                problems.append(f'iface.md: the routine {lab} is not in {f}')
    return uses, problems


def cell(per_file):
    return ', '.join(f'{f} {"".join(k for k in KINDS if k in ks)}' for f, ks in sorted(per_file.items()))


def parse_uses(text):
    out = {}
    for part in filter(None, (p.strip() for p in text.strip('—-').split(','))):
        f, _, ks = part.partition(' ')
        out[f] = set(ks.strip())
    return out


def fields():
    """The render state's fields (state.asm's labels with room: not rs,
    rs_end, its bounds)."""
    return [label for _, label, rest, _ in statements(os.path.join(SRC, STATE))
            if label and FIELD.fullmatch(label) and re.match(r'(db|dw|ds)\b', rest, re.I)]


def check():
    tables = doc_tables()
    files = ours(tables)
    uses, problems = scan(routines(tables), files)
    for f in files:
        if not os.path.exists(os.path.join(SRC, f)):
            problems.append(f'iface.md: {f} (ours) is not in src/native')
    doc = {}
    for title, key in ((T_VARS, 'var'), (T_FIELDS, 'field')):
        for cells in tables.get(title, []):
            name = names(cells[0])[0].lower()
            if name in doc:
                problems.append(f'iface.md: {name} twice')
            owner = cells[1] if title == T_VARS else None
            doc[name] = (key, owner, parse_uses(cells[2]))
    state = fields()
    for name in sorted(set(uses) | set(doc)):
        got = {f: ks for f, ks in uses.get(name, {}).items()}
        if name not in doc:
            problems.append(f'{name}: named by the native\'s own code ({cell(got)}), not in iface.md')
            continue
        key, owner, want = doc[name]
        if not got and not (key == 'field' and name in state):
            problems.append(f'{name}: in iface.md, named by no native code (gone from the interface?)')
            continue
        if got != want:
            problems.append(f'{name}: the native\'s uses {cell(got) or "none"}, iface.md\'s {cell(want) or "none"}')
        if owner == 'logic' and any('w' in ks for ks in got.values()):
            writers = {f: ks for f, ks in got.items() if 'w' in ks}
            problems.append(f'{name}: the logic\'s, written by name by {cell(writers)}')
        if owner not in (None, 'logic', 'native', 'both'):
            problems.append(f'{name}: owner {owner!r} (logic, native or both)')
    for name in state:
        if doc.get(name, ('',))[0] != 'field':
            problems.append(f'{name}: a field of the render state (state.asm), not in iface.md')
    for name, (key, _, _) in doc.items():
        if key == 'field' and name not in state:
            problems.append(f'{name}: in iface.md\'s render state, not in state.asm')
    return problems, uses, doc


def main(mode='check'):
    problems, uses, doc = check()
    if mode == 'list':
        for name in sorted(uses):
            print(f'| `{name}` | {doc.get(name, ("", "?"))[1] or ""} | {cell(uses[name])} |')
        return
    if mode != 'check':
        raise SystemExit(__doc__)
    nvar = sum(1 for k, _, _ in doc.values() if k == 'var')
    labels = [x for rows in routines().values() for x in rows.values()]
    logic = sum(1 for role, _ in labels if role.startswith('ours:'))
    glue = sum(1 for role, _ in labels if role == 'ours')
    other = len(labels) - logic - glue
    print(f'the logic\'s interface: {nvar} of the logic\'s variables and the render state\'s {len(doc) - nvar} '
          f'fields named by the native\'s own code, course.asm\'s and flow.asm\'s routines ({len(labels)} labels: '
          f'{logic} the logic\'s, {glue} glue' + (f', {other} other' if other else '') + ') classified: '
          + (f'{len(problems)} differ from iface.md' if problems else 'as iface.md has them'))
    for p in problems:
        print('  ' + p)
    if problems:
        raise SystemExit(1)


if __name__ == '__main__':
    main(*sys.argv[1:])
