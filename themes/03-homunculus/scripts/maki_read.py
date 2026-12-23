"""Read a compiled MAKI (.maki) file and print its tables and bytecode.

    python scripts/maki_read.py file.maki [--code]

Used to learn the format from scripts that ship with WACUP and to check the output
of maki_write.py.
"""
import struct, sys

ARG_OPS = {1, 3, 16, 17, 18, 24, 25, 112, 96}


class Reader:
    def __init__(self, data):
        self.d, self.i = data, 0

    def u8(self):
        v = self.d[self.i]; self.i += 1; return v

    def u16(self):
        v = struct.unpack_from('<H', self.d, self.i)[0]; self.i += 2; return v

    def u32(self):
        v = struct.unpack_from('<I', self.d, self.i)[0]; self.i += 4; return v

    def s(self):
        n = self.u16(); v = self.d[self.i:self.i + n].decode('latin-1'); self.i += n; return v


def guid(b):
    a, b_, c = struct.unpack_from('<IHH', b, 0)
    return '%08X-%04X-%04X-%s-%s' % (a, b_, c, b[8:10].hex().upper(), b[10:16].hex().upper())


def parse(data):
    r = Reader(data)
    assert data[:2] == b'FG'; r.i = 2
    m = {'version': r.u16(), 'extra': r.u32()}
    m['classes'] = [guid(data[r.i + 16 * k: r.i + 16 * k + 16]) for k in range(r.u32())]
    r.i += 16 * len(m['classes'])
    m['methods'] = []
    for _ in range(r.u32()):
        cc, dummy = r.u16(), r.u16(); m['methods'].append((cc, dummy, r.s()))
    m['vars'] = []
    for _ in range(r.u32()):
        m['vars'].append(struct.unpack_from('<BBHHHHHBB', data, r.i)); r.i += 14
    m['consts'] = [(r.u32(), r.s()) for _ in range(r.u32())]
    m['bindings'] = [(r.u32(), r.u32(), r.u32()) for _ in range(r.u32())]
    n = r.u32(); m['code_at'] = r.i; m['code'] = data[r.i:r.i + n]; r.i += n
    m['tail'] = data[r.i:]
    return m


def disasm(code):
    i, out = 0, []
    while i < len(code):
        op = code[i]; at = i; i += 1
        arg = None
        if op in ARG_OPS:
            arg = struct.unpack_from('<I', code, i)[0]; i += 4
        if op in (24, 112) and i < len(code) and code[i] == 0:      # see notes in maki_write.py
            pass
        out.append((at, op, arg))
    return out


if __name__ == '__main__':
    m = parse(open(sys.argv[1], 'rb').read())
    print('version', hex(m['version']), 'extra', m['extra'], 'classes', len(m['classes']))
    for k, c in enumerate(m['classes']):
        print(' class', k, c)
    for k, x in enumerate(m['methods']):
        print(' method', k, x)
    for k, v in enumerate(m['vars']):
        print(' var', k, v)
    for c in m['consts']:
        print(' const', c)
    for b in m['bindings']:
        print(' bind', b)
    print('code', len(m['code']), 'tail', m['tail'][:64].hex())
    if '--code' in sys.argv:
        for at, op, arg in disasm(m['code']):
            print('  %5d  op %3d  %s' % (at, op, '' if arg is None else arg))
