"""Write compiled MAKI (.maki) scripts without the old Winamp compiler.

The format was worked out by reading the compiled scripts that ship with WACUP
(see maki_read.py):

  header   'FG', u16 version 0x0403, u32 23
  classes  u32 n, n x 16-byte GUID (std.mi's 39 classes, in order)
  methods  u32 n, n x (u16 0x100|class, u16 0, str name)        resolved by name at load
  vars     u32 n, n x (u8 type, u8 isobj, u16 0, u16 init lo, u16 init hi, u16 0, u16 0, u8 global, u8 system)
           type: class index for objects; 2 int, 3 float, 4 float literal, 5 boolean, 6 string
           var 0 is System
  strings  u32 n, n x (u32 var, str value)
  bindings u32 n, n x (u32 var, u32 method, u32 code offset)       event handlers
  code     u32 size, bytecode

Bytecode is a stack machine. A call pushes the object, then the arguments last to
first, then 0x70 <u32 method> <u8 argc>; the result is left on the stack. Handlers
begin by popping their parameters into variables (0x03), in order. Jumps are relative
to the next instruction; 0x10 jumps when the value is false, 0x11 when it is true.
"""
import struct

STD_CLASSES = [
    '51654971-0D87-4A51-91E3-A6B53235F3E7', 'D6F50F64-93FA-49B7-93F1-BA66EFAE3E98', 'E90DC47B-840D-4AE7-B02C-040BD275F7FC',
    'B2023AB5-434D-4BA1-BEAE-59637503F3C6', '87C65778-E743-49FE-85F9-09CC532AFD56', '38603665-461B-42A7-AA75-D83F6667BF73',
    'F4787AF4-B2BB-4EF7-9CFB-E74BA9BEA88D', '3A370C02-3CBF-439F-84F1-86885BCF1E36', '5D0C5BB6-7DE1-4B1F-A70F-8D1659941941',
    '4EE3E199-C636-4BEC-97CD-78BC9C8628B0', '45BE95E5-2072-4191-935C-BB5FF9F117FD', '60906D4E-537E-482E-B004-CC9461885672',
    '403ABCC0-6F22-4BD6-8BA4-10C829932547', '97AA3E4D-F4D0-4FA8-817B-0AF22A454983', '64E4BBFA-81F4-49D9-B0C0-A85B2EC3BCFD',
    '62B65E3F-375E-408D-8DEA-76814AB91B77', 'CE4F97BE-77B0-4E19-9956-D49833C96C27', 'A8C2200D-51EB-4B2A-BA7F-5D4BC65D4C71',
    '8D1EBA38-489E-483E-B960-8D1F43C5C405', '0F08C940-AF39-4B23-80F3-B8C48F7EBB59', 'EFAA8672-310E-41FA-B7DC-85A9525BCB4B',
    '7DFD3244-3751-4E7C-BF40-82AE5F3ADC33', '5AB9FA15-9A7D-4557-ABC8-6557A6C67CA9', '698EDDCD-8F1E-4FEC-9B12-F944F909FF45',
    '6B64CD27-5A26-4C4B-8C59-E6A70CF6493A', '6DCB05E4-8AC4-48C2-B193-49F0910EF54A', 'B4DCCFFF-81FE-4BCC-961B-720FD5BE0FFF',
    '01E28CE1-B059-11D5-979F-E4DE6F51760A', '80F0F8BD-1BA5-42A6-A093-3236A00C8D4A', '9B2E341B-6C98-40FA-8B85-0C1B6EE89405',
    '36D59B71-03FD-4AF8-9795-0502B7DB267A', '7FD5F210-ACC4-48DF-A6A0-5451576CDC76', 'B5BAA535-05B3-4DCB-ADC1-E618D28F6896',
    '6129FEC1-DAB7-4D51-9165-01CA0C1B70DB', 'D59514F7-ED36-45E8-980F-3F4EA0522CD9', '9B3B4B82-667A-420E-8FFC-794115809C02',
    'C7ED3199-5319-4798-9863-60B15A298CAA', 'E2BBC14D-84F6-4173-BDB3-B2EB2F665550', '73C00594-961F-401B-9B1B-672427AC4165']
# class indexes, confirmed from the methods WACUP's own scripts call on them
SYSTEM, CONTAINER, TIMER, GUIOBJECT, GROUP, LAYOUT, SLIDER, TEXT, LAYER, BUTTON, ANIMLAYER, ALBUMART = 1, 2, 8, 9, 10, 11, 15, 20, 22, 23, 24, 25
INT, FLOAT, FLOATLIT, BOOL, STRING = 2, 3, 4, 5, 6

OPS = {'==': 8, '!=': 9, '>': 10, '>=': 11, '<': 12, '<=': 13, '+': 64, '-': 65, '*': 66, '/': 67, '%': 68,
       '&&': 80, '||': 81}
PUSH, POP, POPTO, JF, JT, JMP, CALLG, RET, MOV, NOT, NEG, NEW, CALL = 1, 2, 3, 16, 17, 18, 25, 33, 48, 74, 76, 96, 112


def guid_bytes(g):
    p = g.split('-')
    return struct.pack('<IHH', int(p[0], 16), int(p[1], 16), int(p[2], 16)) + bytes.fromhex(p[3] + p[4])


class Var:
    def __init__(self, idx, kind):
        self.i, self.kind = idx, kind


class Script:
    """Build a script: declare variables, write handlers and functions as statement lists.

    Expressions: Var, int, float, str, ('call', obj, class, 'method', [args]),
    (op, a, b) for op in OPS, ('!', a), ('neg', a).
    Statements: ('set', var, expr), ('do', expr), ('if', cond, [then], [else]),
    ('fn', name) to call a function, ('return',).
    """

    def __init__(self):
        self.vars = []                       # (type, isobj, init32, global, system)
        self.strings = []
        self.methods, self.mcache = [], {}
        self.bindings, self.funcs = [], {}
        self.cconst = {}
        self.system = self._var(SYSTEM, 1, 0, 1, 1)
        self.null = self._var(INT, 0, 0, 1, 0)

    def _var(self, t, obj, init, glob, system=0):
        self.vars.append((t, obj, init, glob, system)); return Var(len(self.vars) - 1, t)

    # ---- declarations
    def obj(self, cls):
        return self._var(cls, 1, 0, 1)

    def int(self, v=0):
        return self._var(INT, 0, v & 0xffffffff, 1)

    def float(self, v=0.0):
        return self._var(FLOAT, 0, struct.unpack('<I', struct.pack('<f', v))[0], 1)

    def string(self):
        return self._var(STRING, 0, 0, 1)

    def bool(self, v=False):
        return self._var(BOOL, 0, int(v), 1)

    def const(self, v):
        key = (type(v).__name__, v)
        if key not in self.cconst:
            if isinstance(v, bool):
                self.cconst[key] = self._var(BOOL, 0, int(v), 0)
            elif isinstance(v, int):
                assert v >= 0, 'negative literals: use ("neg", v)'
                self.cconst[key] = self._var(INT, 0, v, 0)
            elif isinstance(v, float):
                self.cconst[key] = self._var(FLOATLIT, 0, struct.unpack('<I', struct.pack('<f', v))[0], 0)
            else:
                var = self._var(STRING, 0, 0, 0); self.strings.append((var.i, v)); self.cconst[key] = var
        return self.cconst[key]

    def method(self, cls, name):
        k = (cls, name)
        if k not in self.mcache:
            self.methods.append((0x100 | cls, name)); self.mcache[k] = len(self.methods) - 1
        return self.mcache[k]

    # ---- code
    def on(self, var, cls, event, params, body):
        """Event handler: var.event(params) { body }."""
        self.bindings.append((var, self.method(cls, event), params, body))

    def function(self, name, body):
        self.funcs[name] = body

    def _expr(self, c, e):
        if isinstance(e, Var):
            c.op(PUSH, e.i)
        elif isinstance(e, (bool, int, float, str)):
            c.op(PUSH, self.const(e).i)
        elif e[0] == 'call':
            _, o, cls, name, args = e
            self._expr(c, o)
            for a in reversed(args):
                self._expr(c, a)
            c.op(CALL, self.method(cls, name)); c.b.append(len(args))
        elif e[0] == 'new':
            c.op(NEW, e[1])
        elif e[0] == '!':
            self._expr(c, e[1]); c.op(NOT)
        elif e[0] == 'neg':
            self._expr(c, e[1]); c.op(NEG)
        else:
            self._expr(c, e[1]); self._expr(c, e[2]); c.op(OPS[e[0]])

    def _stmts(self, c, body):
        for s in body:
            k = s[0]
            if k == 'set':
                c.op(PUSH, s[1].i); self._expr(c, s[2]); c.op(MOV); c.op(POP)
            elif k == 'do':
                self._expr(c, s[1]); c.op(POP)
            elif k == 'if':
                self._expr(c, s[1])
                j_else = c.jump(JF)
                self._stmts(c, s[2])
                if len(s) > 3 and s[3]:
                    j_end = c.jump(JMP); c.land(j_else)
                    self._stmts(c, s[3]); c.land(j_end)
                else:
                    c.land(j_else)
            elif k == 'fn':
                c.callg(s[1]); c.op(POP)
            elif k == 'return':
                c.op(PUSH, self.null.i); c.op(RET)
            else:
                raise ValueError(s)

    def compile(self):
        c = Code()
        offsets, binds = {}, []
        for name, body in self.funcs.items():
            offsets[name] = len(c.b)
            self._stmts(c, body); c.op(PUSH, self.null.i); c.op(RET)
        for var, m, params, body in self.bindings:
            binds.append((var.i, m, len(c.b)))
            for p in params:
                c.op(POPTO, p.i)
            self._stmts(c, body); c.op(PUSH, self.null.i); c.op(RET)
        for at, name in c.calls:
            struct.pack_into('<i', c.b, at, offsets[name] - (at + 4))
        out = bytearray(b'FG') + struct.pack('<HI', 0x0403, 23)
        out += struct.pack('<I', len(STD_CLASSES)) + b''.join(guid_bytes(g) for g in STD_CLASSES)
        out += struct.pack('<I', len(self.methods))
        for cc, name in self.methods:
            n = name.encode('latin-1'); out += struct.pack('<HHH', cc, 0, len(n)) + n
        out += struct.pack('<I', len(self.vars))
        for t, obj, init, glob, system in self.vars:
            out += struct.pack('<BBHHHHHBB', t, obj, 0, init & 0xffff, init >> 16, 0, 0, glob, system)
        out += struct.pack('<I', len(self.strings))
        for i, s in self.strings:
            n = s.encode('latin-1'); out += struct.pack('<IH', i, len(n)) + n
        out += struct.pack('<I', len(binds)) + b''.join(struct.pack('<III', *b) for b in binds)
        out += struct.pack('<I', len(c.b)) + bytes(c.b)
        return bytes(out)


class Code:
    def __init__(self):
        self.b, self.calls = bytearray(), []

    def op(self, o, arg=None):
        self.b.append(o)
        if arg is not None:
            self.b += struct.pack('<I', arg)

    def jump(self, o):
        self.b.append(o); at = len(self.b); self.b += b'\0\0\0\0'; return at

    def land(self, at):
        struct.pack_into('<i', self.b, at, len(self.b) - (at + 4))

    def callg(self, name):
        self.b.append(CALLG); self.calls.append((len(self.b), name)); self.b += b'\0\0\0\0'
