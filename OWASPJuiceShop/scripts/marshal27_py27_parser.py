import struct, sys

class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def read(self, n):
        b = self.data[self.pos:self.pos+n]
        self.pos += n
        return b

    def r_byte(self):
        return self.read(1)[0]

    def r_long(self):
        return struct.unpack('<i', self.read(4))[0]

    def r_object(self):
        code = self.r_byte()
        t = code & 0x7f
        c = chr(t)
        if c == '0':  # NULL
            return None
        if c == 'N':  # None
            return None
        if c == 'F':
            return False
        if c == 'T':
            return True
        if c == 'i':
            return self.r_long()
        if c == 'l':  # LONG
            n = self.r_long()
            size = abs(n)
            digits = struct.unpack('<%dH' % size, self.read(2*size))
            val = 0
            for i, d in enumerate(digits):
                val += d * (2**15)**i
            if n < 0:
                val = -val
            return val
        if c in ('s', 't', 'R'):  # STRING / INTERNED
            n = self.r_long()
            return self.read(n)
        if c == 'u':  # UNICODE
            n = self.r_long()
            return self.read(n).decode('utf-8')
        if c == '(':  # TUPLE
            n = self.r_long()
            return tuple(self.r_object() for _ in range(n))
        if c == '[':  # LIST
            n = self.r_long()
            return [self.r_object() for _ in range(n)]
        if c == 'c':  # CODE object (python 2.7 layout)
            argcount = self.r_long()
            nlocals = self.r_long()
            stacksize = self.r_long()
            flags = self.r_long()
            code = self.r_object()
            consts = self.r_object()
            names = self.r_object()
            varnames = self.r_object()
            freevars = self.r_object()
            cellvars = self.r_object()
            filename = self.r_object()
            name = self.r_object()
            firstlineno = self.r_long()
            lnotab = self.r_object()
            return {
                'argcount': argcount, 'consts': consts, 'names': names,
                'varnames': varnames, 'filename': filename, 'name': name,
            }
        raise ValueError('Unhandled type %r at pos %d' % (c, self.pos))


def load(data):
    # skip 8-byte header: magic(4) + mtime(4) (pyc without hash-based flags)
    r = Reader(data[8:])
    return r.r_object()


if __name__ == '__main__':
    with open(sys.argv[1], 'rb') as f:
        data = f.read()
    codeobj = load(data)
    print('name:', codeobj['name'])
    print('consts:')
    for c in codeobj['consts']:
        print(' ', repr(c)[:120])
