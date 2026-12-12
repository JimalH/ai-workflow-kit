"""Reference implementation of TASK.md (version ranges). Used only to compute expected answers."""
import re
import sys

if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(0)  # TASK.md: numbers have no upper limit

_NUM = re.compile(r"(?:0|[1-9][0-9]*)\Z")
_IDENT = re.compile(r"[0-9A-Za-z-]+\Z")
_DIGITS = re.compile(r"[0-9]+\Z")
_WILD = ("*", "x", "X")
_OP = re.compile(r"(<=|>=|<|>|=|~|\^)?")
_WS = re.compile(r"[ \t]+")


def _key(M, m, p, pre=None):
    # release sorts above any prerelease of the same core; prerelease ids: numeric (0, n) < alphanumeric (1, s)
    return (M, m, p, 0, pre) if pre is not None else (M, m, p, 1, ())


def _floor(M, m, p):
    """The X-0 bound: the lowest prerelease of M.m.p."""
    return _key(M, m, p, ((0, 0),))


def parse_version(s):
    if not isinstance(s, str):
        raise ValueError("not a string")
    main, plus, build = s.partition("+")
    if plus:
        for i in build.split("."):
            if not _IDENT.match(i):
                raise ValueError("bad build")
    core, dash, pre = main.partition("-")
    parts = core.split(".")
    if len(parts) != 3 or not all(_NUM.match(x) for x in parts):
        raise ValueError("bad core")
    M, m, p = (int(x) for x in parts)
    if not dash:
        return _key(M, m, p)
    ids = []
    for i in pre.split("."):
        if not _IDENT.match(i):
            raise ValueError("bad prerelease")
        if _DIGITS.match(i):
            if not _NUM.match(i):
                raise ValueError("leading zero")
            ids.append((0, int(i)))
        else:
            ids.append((1, i))
    return _key(M, m, p, tuple(ids))


def _partial(s):
    """('full', key) or ('partial', [numbers written before the first wildcard or the end])."""
    if s == "":
        raise ValueError("empty version")
    if "-" in s or "+" in s:
        return "full", parse_version(s)
    parts = s.split(".")
    if len(parts) > 3:
        raise ValueError("too many parts")
    nums, wild = [], False
    for x in parts:
        if x in _WILD:
            wild = True
        elif wild or not _NUM.match(x):
            raise ValueError("bad part")
        else:
            nums.append(int(x))
    if len(nums) == 3:
        return "full", _key(*nums)
    return "partial", nums


NEVER = ("never", None)


def _comparator(tok):
    op = _OP.match(tok).group(1) or ""
    kind, v = _partial(tok[len(op):])
    pre_core = None
    if kind == "full":
        M, m, p = v[0], v[1], v[2]
        if v[3] == 0:
            pre_core = (M, m, p)
        if op in ("", "="):
            prims = [("=", v)]
        elif op == "~":
            prims = [(">=", v), ("<", _floor(M, m + 1, 0))]
        elif op == "^":
            up = _floor(M + 1, 0, 0) if M else _floor(0, m + 1, 0) if m else _floor(0, 0, p + 1)
            prims = [(">=", v), ("<", up)]
        else:
            prims = [(op, v)]
        return prims, pre_core
    n = v
    if not n:
        return ([NEVER] if op in ("<", ">") else []), None
    if len(n) == 1:
        M = n[0]
        lo, nxt, low = _key(M, 0, 0), _key(M + 1, 0, 0), _floor(M, 0, 0)
        up = _floor(M + 1, 0, 0)
    else:
        M, m = n
        lo, nxt, low = _key(M, m, 0), _key(M, m + 1, 0), _floor(M, m, 0)
        up = _floor(M, m + 1, 0)
        if op == "^":
            up = _floor(M + 1, 0, 0) if M else _floor(0, m + 1, 0)
    if op in ("", "=", "~", "^"):
        return [(">=", lo), ("<", up)], None
    if op == ">":
        return [(">=", nxt)], None
    if op == ">=":
        return [(">=", lo)], None
    if op == "<":
        return [("<", low)], None
    return [("<", up)], None  # <=


def _hyphen(a, b):
    prims, pres = [], set()
    ka, va = _partial(a)
    if ka == "full":
        prims.append((">=", va))
        if va[3] == 0:
            pres.add(va[:3])
    elif va:
        prims.append((">=", _key(*(va + [0] * (3 - len(va))))))
    kb, vb = _partial(b)
    if kb == "full":
        prims.append(("<=", vb))
        if vb[3] == 0:
            pres.add(vb[:3])
    elif len(vb) == 1:
        prims.append(("<", _floor(vb[0] + 1, 0, 0)))
    elif len(vb) == 2:
        prims.append(("<", _floor(vb[0], vb[1] + 1, 0)))
    return prims, pres


def parse_range(expr):
    if not isinstance(expr, str):
        raise ValueError("not a string")
    sets = []
    for raw in expr.split("||"):
        s = raw.strip(" \t")
        if not s:
            raise ValueError("empty set")
        toks = _WS.split(s)
        if "-" in toks:
            if len(toks) != 3 or toks[1] != "-":
                raise ValueError("bad hyphen range")
            sets.append(_hyphen(toks[0], toks[2]))
            continue
        prims, pres = [], set()
        for t in toks:
            p, c = _comparator(t)
            prims += p
            if c:
                pres.add(c)
        sets.append((prims, pres))
    return sets


def _holds(v, op, k):
    if op == "never":
        return False
    return {"=": v == k, ">": v > k, ">=": v >= k, "<": v < k, "<=": v <= k}[op]


def _match(v, sets):
    for prims, pres in sets:
        if all(_holds(v, op, k) for op, k in prims) and (v[3] == 1 or v[:3] in pres):
            return True
    return False


def compare(a, b):
    ka, kb = parse_version(a), parse_version(b)
    return (ka > kb) - (ka < kb)


def satisfies(version, range_expr):
    v = parse_version(version)
    return _match(v, parse_range(range_expr))


def max_satisfying(versions, range_expr):
    sets = parse_range(range_expr)
    best, best_key = None, None
    for s in versions:
        try:
            k = parse_version(s)
        except ValueError:
            continue
        if (best_key is None or k > best_key) and _match(k, sets):
            best, best_key = s, k
    return best
