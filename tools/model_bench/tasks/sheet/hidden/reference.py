"""Reference implementation of TASK.md (spreadsheet formula engine). Used only to compute expected answers.

Whole-sheet recomputation on demand: dependency graph over formula cells, Tarjan SCC (iterative)
for cycles, evaluation in dependency order so no Python recursion follows reference chains."""
import math
import re
from decimal import ROUND_HALF_UP, Context, Decimal

ADDR = re.compile(r"([A-Za-z]{1,2})([1-9][0-9]{0,3})\Z")
NUMLIT = re.compile(r"[+-]?([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?\Z")
REFWORD = re.compile(r"[A-Za-z]+[0-9]+\Z")
TOKEN_NUM = re.compile(r"([0-9]+(\.[0-9]*)?|\.[0-9]+)([eE][+-]?[0-9]+)?")
WORD = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


class SheetError:
    __slots__ = ("code",)

    def __init__(self, code):
        self.code = code

    def __eq__(self, other):
        return isinstance(other, SheetError) and other.code == self.code

    def __hash__(self):
        return hash(self.code)

    def __repr__(self):
        return "SheetError(%r)" % self.code


DIV0, VALUE, REF, NAME, NUM, CYCLE = (SheetError(c) for c in ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#CYCLE!"))


def addr(text):
    """(row, col) of a valid address, else None."""
    m = ADDR.match(text) if isinstance(text, str) else None
    if not m:
        return None
    col = 0
    for ch in m.group(1).upper():
        col = col * 26 + ord(ch) - 64
    return int(m.group(2)), col


def literal(text):
    if NUMLIT.match(text):
        v = float(text)
        if math.isfinite(v):
            return v
    if text.upper() in ("TRUE", "FALSE"):
        return text.upper() == "TRUE"
    return text


# ---------------------------------------------------------------- parsing

def tokenize(src):
    toks, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in " \t":
            i += 1
            continue
        if c.isascii() and (c.isdigit() or (c == "." and i + 1 < n and src[i + 1].isascii() and src[i + 1].isdigit())):
            m = TOKEN_NUM.match(src, i)
            toks.append(("num", float(m.group(0))))
            i = m.end()
            continue
        if c == '"':
            j, buf = i + 1, []
            while True:
                if j >= n:
                    raise ValueError("unterminated string")
                if src[j] == '"':
                    if j + 1 < n and src[j + 1] == '"':
                        buf.append('"')
                        j += 2
                        continue
                    break
                buf.append(src[j])
                j += 1
            toks.append(("str", "".join(buf)))
            i = j + 1
            continue
        if c.isascii() and c.isalpha():
            m = WORD.match(src, i)
            w = m.group(0)
            i = m.end()
            if REFWORD.match(w):
                if i < n and src[i] == ":":
                    m2 = WORD.match(src, i + 1)
                    if not m2 or not REFWORD.match(m2.group(0)):
                        raise ValueError("bad range")
                    toks.append(("range", w, m2.group(0)))
                    i = m2.end()
                else:
                    toks.append(("ref", w))
            elif i < n and src[i] == "(":
                toks.append(("func", w.upper()))
                i += 1
            else:
                toks.append(("name", w))
            continue
        two = src[i:i + 2]
        if two in ("<=", ">=", "<>"):
            toks.append(("op", two))
            i += 2
            continue
        if c in "+-*/^&=<>(),":
            toks.append(("op", c))
            i += 1
            continue
        raise ValueError("bad character %r" % c)
    return toks


class Parser:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ("end", None)

    def take_op(self, *ops):
        k, v = self.peek()[:2]
        if k == "op" and v in ops:
            self.i += 1
            return v
        return None

    def parse(self):
        e = self.cmp()
        if self.i != len(self.t):
            raise ValueError("unexpected token")
        return e

    def binary(self, sub, ops):
        left = sub()
        while True:
            op = self.take_op(*ops)
            if op is None:
                return left
            left = ("bin", op, left, sub())

    def cmp(self):
        return self.binary(self.cat, ("=", "<>", "<", "<=", ">", ">="))

    def cat(self):
        return self.binary(self.add, ("&",))

    def add(self):
        return self.binary(self.mul, ("+", "-"))

    def mul(self):
        return self.binary(self.pow, ("*", "/"))

    def pow(self):
        return self.binary(self.unary, ("^",))

    def unary(self):
        op = self.take_op("+", "-")
        if op:
            return ("un", op, self.unary())
        return self.primary()

    def primary(self):
        tok = self.peek()
        k = tok[0]
        self.i += 1
        if k == "num":
            return ("num", tok[1])
        if k == "str":
            return ("str", tok[1])
        if k == "ref":
            return ("ref", addr(tok[1]))
        if k == "range":
            a, b = addr(tok[1]), addr(tok[2])
            if a is None or b is None:
                return ("range", None)
            return ("range", (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
        if k == "name":
            u = tok[1].upper()
            return ("bool", u == "TRUE") if u in ("TRUE", "FALSE") else ("name",)
        if k == "func":
            args = []
            if not self.take_op(")"):
                while True:
                    args.append(self.cmp())
                    if self.take_op(")"):
                        break
                    if not self.take_op(","):
                        raise ValueError("expected , or )")
            return ("call", tok[1], args)
        if k == "op" and tok[1] == "(":
            e = self.cmp()
            if not self.take_op(")"):
                raise ValueError("expected )")
            return ("paren", e)
        raise ValueError("unexpected token")


def parse_formula(text):
    toks = tokenize(text[1:])
    if not toks:
        raise ValueError("empty formula")
    return Parser(toks).parse()


def deps_of(node, out):
    k = node[0]
    if k == "ref" and node[1]:
        out.append(("cell", node[1]))
    elif k == "range" and node[1]:
        out.append(("box", node[1]))
    elif k in ("bin",):
        deps_of(node[2], out)
        deps_of(node[3], out)
    elif k in ("un",):
        deps_of(node[2], out)
    elif k == "paren":
        deps_of(node[1], out)
    elif k == "call":
        for a in node[2]:
            deps_of(a, out)
    return out


# ---------------------------------------------------------------- conversions

def to_num(v):
    if isinstance(v, SheetError):
        return v
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return 1.0 if v else 0.0
    if isinstance(v, float):
        return v
    if NUMLIT.match(v):
        f = float(v)
        if math.isfinite(f):
            return f
    return VALUE


def fmt(x):
    s = "%.15g" % x
    return "0" if s == "-0" else s


def to_text(v):
    if isinstance(v, SheetError):
        return v
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, float):
        return fmt(v)
    return v


def to_bool(v):
    if isinstance(v, SheetError):
        return v
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    if isinstance(v, float):
        return v != 0
    u = v.lower()
    if u in ("true", "false"):
        return u == "true"
    return VALUE


def finite(x):
    return x if math.isfinite(x) else NUM


def rank(v):
    return 0 if isinstance(v, float) else 1 if isinstance(v, str) else 2


# ---------------------------------------------------------------- the sheet

ARITY = {"SUM": (1, None), "AVERAGE": (1, None), "MIN": (1, None), "MAX": (1, None), "COUNT": (1, None),
         "IF": (2, 3), "AND": (1, None), "OR": (1, None), "NOT": (1, 1), "LEN": (1, 1), "ROUND": (2, 2)}


class Sheet:
    def __init__(self):
        self.raw = {}        # (row, col) -> content text
        self.lit = {}        # (row, col) -> literal value
        self.ast = {}        # (row, col) -> formula AST
        self.vals = None     # computed values of formula cells, or None when stale

    def _cell(self, cell):
        a = addr(cell)
        if a is None:
            raise ValueError("bad cell address %r" % (cell,))
        return a

    def set(self, cell, content):
        a = self._cell(cell)
        if not isinstance(content, str):
            raise ValueError("content must be a string")
        if content.startswith("="):
            tree = parse_formula(content)
            self.lit.pop(a, None)
            self.ast[a] = tree
            self.raw[a] = content
        elif content == "":
            self.raw.pop(a, None)
            self.lit.pop(a, None)
            self.ast.pop(a, None)
        else:
            self.ast.pop(a, None)
            self.lit[a] = literal(content)
            self.raw[a] = content
        self.vals = None

    def content(self, cell):
        return self.raw.get(self._cell(cell), "")

    def value(self, cell):
        a = self._cell(cell)
        if a in self.lit:
            return self.lit[a]
        if a not in self.ast:
            return None
        if self.vals is None:
            self._recompute()
        return self.vals[a]

    # -- evaluation order and cycles
    def _recompute(self):
        cells = list(self.ast)
        graph = {}
        for a in cells:
            out = []
            for kind, x in deps_of(self.ast[a], []):
                if kind == "cell":
                    if x in self.ast:
                        out.append(x)
                else:
                    r1, c1, r2, c2 = x
                    out.extend(b for b in cells if r1 <= b[0] <= r2 and c1 <= b[1] <= c2)
            graph[a] = out
        index, low, onstack, stack, order, cyclic = {}, {}, set(), [], [], set()
        counter = 0
        for root in cells:
            if root in index:
                continue
            work = [(root, 0)]
            while work:
                v, pi = work.pop()
                if pi == 0:
                    index[v] = low[v] = counter
                    counter += 1
                    stack.append(v)
                    onstack.add(v)
                recurse = False
                succ = graph[v]
                while pi < len(succ):
                    w = succ[pi]
                    pi += 1
                    if w not in index:
                        work.append((v, pi))
                        work.append((w, 0))
                        recurse = True
                        break
                    if w in onstack:
                        low[v] = min(low[v], index[w])
                if recurse:
                    continue
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = stack.pop()
                        onstack.discard(w)
                        comp.append(w)
                        if w == v:
                            break
                    if len(comp) > 1 or v in graph[v]:
                        cyclic.update(comp)
                    order.extend(comp)
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[v])
        self.vals = {}
        for a in order:  # Tarjan emits components after everything they depend on
            if a in cyclic:
                self.vals[a] = CYCLE
            else:
                r = self._ev(self.ast[a])
                if r is None:
                    r = 0.0
                elif isinstance(r, float) and r == 0:
                    r = 0.0
                self.vals[a] = r

    def _get(self, a):
        if a in self.lit:
            return self.lit[a]
        if a in self.ast:
            return self.vals[a]
        return None

    def _box(self, box):
        r1, c1, r2, c2 = box
        keys = [a for a in list(self.lit) + list(self.ast) if r1 <= a[0] <= r2 and c1 <= a[1] <= c2]
        return [self._get(a) for a in sorted(keys)]

    def _bare(self, node):
        """Values supplied by a bare reference or range, or None when the argument is not one."""
        if node[0] == "ref":
            return [REF] if node[1] is None else [self._get(node[1])]
        if node[0] == "range":
            return [REF] if node[1] is None else self._box(node[1])
        return None

    def _ev(self, node):
        k = node[0]
        if k == "num":
            return finite(node[1])
        if k == "str":
            return node[1]
        if k == "bool":
            return node[1]
        if k == "ref":
            return REF if node[1] is None else self._get(node[1])
        if k == "range":
            return REF if node[1] is None else VALUE
        if k == "name":
            return NAME
        if k == "paren":
            return self._ev(node[1])
        if k == "un":
            v = to_num(self._ev(node[2]))
            if isinstance(v, SheetError):
                return v
            return -v if node[1] == "-" else v
        if k == "bin":
            return self._bin(node[1], node[2], node[3])
        return self._call(node[1], node[2])

    def _bin(self, op, ln, rn):
        if op == "&":
            a = to_text(self._ev(ln))
            if isinstance(a, SheetError):
                return a
            b = to_text(self._ev(rn))
            return b if isinstance(b, SheetError) else a + b
        if op in ("=", "<>", "<", "<=", ">", ">="):
            a = self._ev(ln)
            if isinstance(a, SheetError):
                return a
            b = self._ev(rn)
            if isinstance(b, SheetError):
                return b
            if a is None and b is None:
                a = b = 0.0
            elif a is None:
                a = 0.0 if isinstance(b, float) else "" if isinstance(b, str) else False
            elif b is None:
                b = 0.0 if isinstance(a, float) else "" if isinstance(a, str) else False
            ra, rb = rank(a), rank(b)
            if ra != rb:
                ka, kb = ra, rb
            elif ra == 1:
                ka, kb = a.lower(), b.lower()
            else:
                ka, kb = a, b
            return {"=": ka == kb, "<>": ka != kb, "<": ka < kb, "<=": ka <= kb, ">": ka > kb, ">=": ka >= kb}[op]
        a = to_num(self._ev(ln))
        if isinstance(a, SheetError):
            return a
        b = to_num(self._ev(rn))
        if isinstance(b, SheetError):
            return b
        if op == "+":
            return finite(a + b)
        if op == "-":
            return finite(a - b)
        if op == "*":
            return finite(a * b)
        if op == "/":
            return DIV0 if b == 0 else finite(a / b)
        if a == 0 and b == 0:
            return NUM
        if a == 0 and b < 0:
            return DIV0
        if a < 0 and b != int(b):
            return NUM
        try:
            r = a ** b
        except OverflowError:
            return NUM
        if isinstance(r, complex):
            return NUM
        return finite(r)

    def _call(self, name, args):
        if name not in ARITY:
            return NAME
        lo, hi = ARITY[name]
        if len(args) < lo or (hi is not None and len(args) > hi):
            return VALUE
        if name in ("SUM", "AVERAGE", "MIN", "MAX", "COUNT"):
            nums, count = [], name == "COUNT"
            for node in args:
                vals = self._bare(node)
                if vals is not None:
                    for v in vals:
                        if isinstance(v, SheetError):
                            if count:
                                continue
                            return v
                        if isinstance(v, float):
                            nums.append(v)
                    continue
                v = self._ev(node)
                if isinstance(v, SheetError):
                    if count:
                        continue
                    return v
                x = to_num(v)
                if isinstance(x, SheetError):
                    if count:
                        continue
                    return VALUE
                nums.append(x)
            if name == "COUNT":
                return float(len(nums))
            if name == "SUM":
                return finite(sum(nums, 0.0))
            if name == "AVERAGE":
                return DIV0 if not nums else finite(sum(nums) / len(nums))
            if not nums:
                return 0.0
            return min(nums) if name == "MIN" else max(nums)
        if name in ("AND", "OR"):
            bools, err = [], None
            for node in args:
                vals = self._bare(node)
                if vals is not None:
                    for v in vals:
                        if isinstance(v, SheetError):
                            err = err or v
                        elif isinstance(v, bool):
                            bools.append(v)
                        elif isinstance(v, float):
                            bools.append(v != 0)
                    continue
                b = to_bool(self._ev(node))
                if isinstance(b, SheetError):
                    err = err or b
                else:
                    bools.append(b)
            if err:
                return err
            if not bools:
                return VALUE
            return all(bools) if name == "AND" else any(bools)
        if name == "IF":
            c = to_bool(self._ev(args[0]))
            if isinstance(c, SheetError):
                return c
            if c:
                return self._ev(args[1])
            return self._ev(args[2]) if len(args) == 3 else False
        if name == "NOT":
            b = to_bool(self._ev(args[0]))
            return b if isinstance(b, SheetError) else not b
        if name == "LEN":
            t = to_text(self._ev(args[0]))
            return t if isinstance(t, SheetError) else float(len(t))
        x = to_num(self._ev(args[0]))
        if isinstance(x, SheetError):
            return x
        n = to_num(self._ev(args[1]))
        if isinstance(n, SheetError):
            return n
        n = int(n)
        if n > 15 or n < -15:
            return NUM
        q = Decimal(fmt(x)).quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP, context=Context(prec=400))
        return finite(float(q))
