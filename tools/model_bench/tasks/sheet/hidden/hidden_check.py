"""Hidden acceptance check for the spreadsheet task.

  python hidden_check.py <submission_dir>          run every case, print JSON summary
  python hidden_check.py <submission_dir> <index>  run one case (used internally, isolated process)
  python hidden_check.py --selftest                check reference.py against the expected answers below

Each case is a list of steps on a fresh Sheet. Expected answers are written by hand from TASK.md.
"""
import json
import math
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


class E:  # expected error value
    def __init__(self, code):
        self.code = code

    def __repr__(self):
        return self.code


DIV0, VAL, REF, NAME, NUM, CYC = (E(c) for c in ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#CYCLE!"))


def f(formula, want, **cells):
    """One formula in ZZ9999 (outside every small range), with optional other cells set first."""
    steps = [("set", k, v) for k, v in cells.items()]
    return steps + [("set", "ZZ9999", formula), ("val", "ZZ9999", want)]


def bad(formula):
    return [("set", "ZZ9999", "keep"), ("raises", "ZZ9999", formula), ("content", "ZZ9999", "keep")]


CASES = [
    # literals and addresses
    [("set", "A1", "12"), ("val", "A1", 12.0), ("set", "A2", "-3.5e2"), ("val", "A2", -350.0),
     ("set", "A3", "true"), ("val", "A3", True), ("set", "A4", "hello"), ("val", "A4", "hello")],
    [("set", "A1", " 12"), ("val", "A1", " 12"), ("set", "A2", "1e999"), ("val", "A2", "1e999"),
     ("set", "A3", "#DIV/0!"), ("val", "A3", "#DIV/0!"), ("set", "A4", "12abc"), ("val", "A4", "12abc")],
    [("set", "A1", ".5"), ("val", "A1", 0.5), ("set", "A2", "5."), ("val", "A2", 5.0), ("set", "A3", "+7"),
     ("val", "A3", 7.0), ("set", "A4", "FaLsE"), ("val", "A4", False)],
    [("set", "A1", "5"), ("set", "A1", ""), ("val", "A1", None), ("content", "A1", ""), ("val", "B7", None)],
    [("set", "bc20", "=1+1"), ("val", "BC20", 2.0), ("content", "Bc20", "=1+1"), ("val", "zz9999", None)],
    [("badaddr", "value", "A0"), ("badaddr", "value", "AAA1"), ("badaddr", "value", "A10000"),
     ("badaddr", "set", "1A"), ("badaddr", "content", ""), ("badaddr", "value", "A01"), ("badaddr", "value", "A 1")],
    # arithmetic and precedence
    f("=1+2*3", 7.0), f("=(1+2)*3", 9.0), f("=-2^2", 4.0), f("=2^3^2", 64.0), f("=2^-1", 0.5),
    f("=1--1", 2.0), f("=10/4", 2.5), f("= 1 +\t2 ", 3.0), f("=8/2/2", 2.0), f("=2*-3", -6.0),
    f("=1/0", DIV0), f("=0^0", NUM), f("=0^-1", DIV0), f("=(-8)^(1/3)", NUM), f("=(-8)^2", 64.0),
    f("=10^400", NUM), f("=1e308*10", NUM), f("=1e999", NUM), f("=1.5e1", 15.0), f("=.5+1.", 1.5),
    # conversions
    f('="3"+1', 4.0), f('="abc"+1', VAL), f("=TRUE+1", 2.0), f("=A1+1", 1.0), f("=A1*2", VAL, A1="x"),
    f('=" 3"+1', VAL), f('="1e999"+0', VAL), f('=-"2"', -2.0), f('=+"abc"', VAL), f('="-.5e1"*2', -10.0),
    f("=A1", 0.0), f("=A1", "x", A1="x"), f("=A1", True, A1="TRUE"), f("=-A1", 0.0),
    # text
    f('="a"&"b"', "ab"), f("=1&2", "12"), f('=0.1+0.2&""', "0.3"), f('=1/3&""', "0.333333333333333"),
    f('=1e20&""', "1e+20"), f("=TRUE&1", "TRUE1"), f('=A1&"x"', "x"), f('=-0&""', "0"),
    f('="say ""hi"""', 'say "hi"'), f("=1+2&3", "33"), f('="a"&1+1', "a2"), f('=2^0.5&""', "1.4142135623731"),
    # comparisons
    f("=1<2", True), f("=1<2<3", False), f('="abc"="ABC"', True), f('="a"<"B"', True), f('=1<"a"', True),
    f('="z"<TRUE', True), f("=FALSE<TRUE", True), f("=A1=0", True), f('=A1=""', True), f("=A1=FALSE", True),
    f("=2<>2", False), f('="1"=1', False), f("=1+1=2", True), f("=1/0=1", DIV0), f("=1=1/0", DIV0),
    f("=A1=B1", True), f('="b">"A"', True), f("=TRUE>=1", True),
    # error order
    f('=1/0+"a"*1', DIV0), f('="a"*1+1/0', VAL), f("=foo+1/0", NAME), f("=1/0+foo", DIV0), f("=foo&1/0", NAME),
    # names and references
    f("=foo", NAME), f("=SUM", NAME), f("=ZZZ1", REF), f("=A0", REF), f("=A01", REF), f("=A10000", REF),
    f("=a1", 5.0, A1="5"), f("=true", True), f("=A1B", NAME), f("=A1_", NAME), f("=ZZ9998", 0.0),
    f("=SUM(A1:ZZZ2)", REF), f("=COUNT(A1:A0,1)", 1.0), f("=LOG10+1", REF),
    # syntax errors
    bad("="), bad("=  "), bad("=1+"), bad("=(1"), bad("=1)"), bad('="abc'), bad("=SUM (1)"), bad("=SUM(1,)"),
    bad("=SUM(,1)"), bad("=$A$1"), bad("=1 2"), bad("=A1:"), bad("=A1:B"), bad("=SUM(1)(2)"), bad("=10%"),
    bad("==1"), bad("=A1 : B2"), bad("=1..2"), bad("={1}"), bad("=1e"), bad("=A1(1)"), bad("=foo:A1"),
    bad("=LOG10(2)"), bad("=1+*2"), bad("=é"), bad("=A1:B2:C3"),
    f("=A1:A0", REF), f("=IF(TRUE,A1:A0)", REF), f("=" + "+".join(["1"] * 101), 101.0), f("=COUNT(1,2)+LEN(1)", 3.0),
    # functions: arity and names
    f("=SUM(1,2,3)", 6.0), f("=sum(1,2)", 3.0), f("=SUM()", VAL), f("=SUMX(1)", NAME), f("=SUMX(1/0)", NAME),
    f("=IF(1)", VAL), f("=IF(1,2,3,4)", VAL), f("=NOT(1,2)", VAL), f("=ROUND(1)", VAL), f("=TRUE(1)", NAME),
    f("=SUM(1/0,2,3,4,5,6)", DIV0), f("=IF(1/0)", VAL), f("=NOT(1,1/0)", VAL),
    # aggregates over ranges
    f("=SUM(A1:A5)", 5.0, A1="1", A2="x", A3="TRUE", A5="4"),
    f("=COUNT(A1:A5)", 2.0, A1="1", A2="x", A3="TRUE", A5="4"),
    f("=AVERAGE(A1:A5)", 2.5, A1="1", A2="x", A3="TRUE", A5="4"),
    f("=MIN(A1:A5)", 1.0, A1="1", A2="x", A3="TRUE", A5="4"),
    f("=MAX(A5:A1)", 4.0, A1="1", A2="x", A3="TRUE", A5="4"),
    f("=SUM(B2:A1)", 10.0, A1="1", A2="2", B1="3", B2="4"),
    f("=SUM(A2)", 0.0, A2="x"), f("=SUM((A2))", VAL, A2="x"), f("=SUM(A3)", 0.0, A3="TRUE"),
    f("=SUM((A3))", 1.0, A3="TRUE"), f("=SUM((A4))", 0.0), f('=SUM(TRUE,"2")', 3.0), f('=SUM("x")', VAL),
    f('=COUNT("x",1,"2")', 2.0), f("=COUNT(1/0,1)", 1.0), f("=SUM(1/0,1)", DIV0), f("=AVERAGE(A2:A4)", DIV0, A2="x"),
    f("=MIN(A2:A4)", 0.0, A2="x"), f('=MAX("x")', VAL), f("=AVERAGE(1,2,A1)", 1.5, A1="hi"),
    f("=SUM(B1:B2)", DIV0, B1="=1/0", B2="=foo"), f("=SUM(B2,B1)", NAME, B1="=1/0", B2="=foo"),
    f("=COUNT(B1:B2,5)", 1.0, B1="=1/0", B2="=foo"), f("=SUM(B1:C2)", NAME, C1="=foo", B2="=1/0"),
    f("=SUM(A1:A3)", 3.0, A1="=1", A2="=A1+1"), f("=MAX(A1:B2)", -1.0, A1="-5", B2="-1"),
    # ranges outside arguments
    f("=A1:A2", VAL), f("=A1:A2+1", VAL), f("=IF(TRUE,A1:A2)", VAL), f("=LEN(A1:A2)", VAL), f("=SUM((A1:A2))", VAL),
    f("=NOT(A1:A2)", VAL),
    # IF
    f('=IF(1,"y","n")', "y"), f('=IF(0,"y")', False), f('=IF("true",1,2)', 1.0), f('=IF("yes",1,2)', VAL),
    f("=IF(TRUE,1,1/0)", 1.0), f("=IF(1/0,1,2)", DIV0), f("=IF(A1,1,2)", 2.0), f("=IF(TRUE,A1)", 0.0),
    f('=IF(TRUE,A1)&"x"', "x"), f("=if(FALSE,foo,3)", 3.0), f("=IF(2>1,A1:A3,0)", VAL),
    # AND, OR, NOT
    f("=AND(TRUE,1)", True), f("=AND(TRUE,0)", False), f('=OR(0,"FALSE")', False), f('=AND("x")', VAL),
    f("=AND(A2:A4)", True, A2="x", A3="TRUE"), f("=OR(A2)", VAL, A2="x"), f("=AND(FALSE,1/0)", DIV0),
    f("=OR(TRUE,foo)", NAME), f("=AND(B1:B2)", DIV0, B1="=1/0", B2="=foo"), f("=OR(A1:A2,0)", True, A2="3"),
    f("=NOT(0)", True), f("=NOT(A1)", True), f('=NOT("x")', VAL), f('=NOT("False")', True),
    # LEN, ROUND
    f('=LEN("abc")', 3.0), f("=LEN(1/3)", 17.0), f("=LEN(A1)", 0.0), f("=LEN(TRUE)", 4.0), f("=LEN(1/0)", DIV0),
    f("=ROUND(2.5,0)", 3.0), f("=ROUND(-2.5,0)", -3.0), f("=ROUND(1.005,2)", 1.01), f("=ROUND(1234.5,-2)", 1200.0),
    f("=ROUND(2.345,1.9)", 2.3), f("=ROUND(2.5,-0.5)", 3.0), f("=ROUND(1,16)", NUM), f('=ROUND("x",1)', VAL),
    f("=ROUND(0.125,2)", 0.13), f("=ROUND(-0.5,0)", -1.0), f("=ROUND(1e20,2)", 1e20), f("=ROUND(1,-16)", NUM),
    f("=ROUND(1/3,15)", 0.333333333333333),
    # cycles
    [("set", "A1", "=A1"), ("val", "A1", CYC)],
    [("set", "A1", "=B1"), ("set", "B1", "=A1"), ("set", "C1", "=A1+1"), ("val", "A1", CYC), ("val", "B1", CYC),
     ("val", "C1", CYC)],
    [("set", "A1", "=IF(TRUE,1,B1)"), ("set", "B1", "=A1"), ("set", "D1", "=IF(FALSE,A1,5)"), ("val", "A1", CYC),
     ("val", "B1", CYC), ("val", "D1", 5.0)],
    [("set", "A2", "=SUM(A1:A3)"), ("val", "A2", CYC)],
    [("set", "A1", "=B1"), ("set", "B1", "=A1"), ("set", "B1", "3"), ("val", "A1", 3.0)],
    [("set", "A1", "=SUM(B1:B5)"), ("val", "A1", 0.0), ("set", "B3", "=A1"), ("val", "A1", CYC), ("val", "B3", CYC),
     ("set", "B3", "7"), ("val", "A1", 7.0)],
    [("set", "A1", "=COUNT(B1:B2)"), ("set", "B1", "=A1"), ("val", "A1", CYC), ("set", "C1", "=COUNT(A1)"),
     ("val", "C1", 0.0)],
    # recalculation
    [("set", "A1", "1"), ("set", "B1", "=A1*2"), ("val", "B1", 2.0), ("set", "A1", "5"), ("val", "B1", 10.0),
     ("set", "A1", ""), ("val", "B1", 0.0), ("set", "A1", "x"), ("val", "B1", VAL), ("set", "A1", "=3"),
     ("val", "B1", 6.0)],
    [("set", "A1", "1"), ("set", "A1", "=1+"), ("ignore",), ("content", "A1", "1"), ("val", "A1", 1.0)],
    [("set", "A1", "=B1+C1"), ("set", "B1", "=C1*2"), ("set", "C1", "4"), ("val", "A1", 12.0), ("set", "C1", "=1/0"),
     ("val", "A1", DIV0)],
    # size and speed
    [("perf", "chain")], [("perf", "diamond")], [("perf", "wide")], [("perf", "bigcycle")],
]

LIMIT = 4.0  # seconds per call; TASK.md says 2, margin for machine load


def col_name(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def chain_cells(n):
    cells = []
    for i in range(n):
        cells.append("%s%d" % (col_name(i // 9999 + 1), i % 9999 + 1))
    return cells


def perf(mod, kind, timed):
    s = mod.Sheet()
    if kind == "chain":
        cells = chain_cells(20000)
        timed(s.set, cells[0], "1")
        for a, b in zip(cells, cells[1:]):
            s.set(b, "=%s+1" % a)
        r1 = timed(s.value, cells[-1])
        timed(s.set, cells[0], "2")
        r2 = timed(s.value, cells[-1])
        return [(r1, 20000.0), (r2, 20001.0)]
    if kind == "diamond":
        s.set("A1", "1")
        for i in range(2, 201):
            s.set("A%d" % i, "=A%d+A%d" % (i - 1, i - 1))
        return [(timed(s.value, "A200"), 2.0 ** 199)]
    if kind == "wide":
        total = 0.0
        for c in range(1, 4):
            for r in range(1, 6666):
                s.set("%s%d" % (col_name(c), r), str(r % 10))
                total += r % 10
        for r in range(1, 6):
            s.set("ZZ%d" % r, "=SUM(A1:ZY9999)+%d" % r)
        out = [(timed(s.value, "ZZ%d" % r), total + r) for r in range(1, 6)]
        timed(s.set, "B5", "100")
        out.append((timed(s.value, "ZZ5"), total - 5 + 100 + 5))
        return out
    if kind == "bigcycle":
        cells = chain_cells(20000)
        for a, b in zip(cells, cells[1:] + cells[:1]):
            s.set(a, "=%s" % b)
        return [(timed(s.value, cells[0]), CYC), (timed(s.value, cells[12345]), CYC)]
    raise AssertionError(kind)


def same(got, want):
    if isinstance(want, E):
        return type(got).__name__ == "SheetError" and getattr(got, "code", None) == want.code
    if want is None or isinstance(want, bool):
        return got is want
    if isinstance(want, float):
        return type(got) is float and math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-12)
    return type(got) is str and got == want


def run_case(mod, steps):
    """Returns (ok, detail, slowest call seconds)."""
    s = mod.Sheet()
    slow = [0.0]

    def timed(fn, *a):
        t0 = time.perf_counter()
        try:
            return fn(*a)
        finally:
            slow[0] = max(slow[0], time.perf_counter() - t0)

    for st in steps:
        op = st[0]
        try:
            if op == "set":
                timed(s.set, st[1], st[2])
            elif op == "ignore":
                pass
            elif op == "val":
                got = timed(s.value, st[1])
                if not same(got, st[2]):
                    return False, "value(%r) want %r, got %r" % (st[1], st[2], got), slow[0]
            elif op == "content":
                got = s.content(st[1])
                if got != st[2]:
                    return False, "content(%r) want %r, got %r" % (st[1], st[2], got), slow[0]
            elif op == "raises":
                try:
                    timed(s.set, st[1], st[2])
                except ValueError:
                    continue
                return False, "set(%r, %r) should raise ValueError" % (st[1], st[2]), slow[0]
            elif op == "badaddr":
                try:
                    getattr(s, st[1])(*((st[2], "1") if st[1] == "set" else (st[2],)))
                except ValueError:
                    continue
                return False, "%s(%r) should raise ValueError" % (st[1], st[2]), slow[0]
            elif op == "perf":
                for got, want in perf(mod, st[1], timed):
                    if not same(got, want):
                        return False, "%s: want %r, got %r" % (st[1], want, got), slow[0]
        except Exception as e:  # noqa: BLE001
            if op == "set" and steps[steps.index(st) + 1:steps.index(st) + 2] == [("ignore",)]:
                continue
            return False, "%r raised %s: %s" % (st, type(e).__name__, str(e)[:120]), slow[0]
    if slow[0] > LIMIT:
        return False, "too slow: %.2fs in one call" % slow[0], slow[0]
    return True, "", slow[0]


def describe(steps):
    if steps[0][0] == "perf":
        return "perf:" + steps[0][1]
    if steps[-1][0] == "content" and steps[-2][0] == "raises":
        return "syntax error: " + steps[-2][2]
    if steps[-1][0] == "val" and steps[-2][:2] == ("set", "ZZ9999"):
        pre = ", ".join("%s=%s" % (s[1], s[2]) for s in steps[:-2])
        return steps[-2][2] + ("  [" + pre + "]" if pre else "")
    return "; ".join(" ".join(str(x) for x in s[1:]) for s in steps)[:160]


def run_one(sub, idx):
    sys.path.insert(0, sub)
    import sheet
    steps = CASES[idx]
    ok, detail, sec = run_case(sheet, steps)
    print(json.dumps({"ok": ok, "kind": "perf" if steps[0][0] == "perf" else "invalid" if steps[-1][0] == "content" and
                      steps[-2][0] == "raises" else "valid", "expr": describe(steps), "after": "", "detail": detail,
                      "sec": round(sec, 3)}, ensure_ascii=False))


def run_all(sub):
    results = []
    for i, steps in enumerate(CASES):
        name = describe(steps)
        try:
            p = subprocess.run([sys.executable, os.path.abspath(__file__), sub, str(i)], capture_output=True,
                               text=True, timeout=120, cwd=HERE, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            r = json.loads(p.stdout.strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            r = {"ok": False, "kind": "?", "expr": name, "after": "", "detail": "hung (>120s)"}
        except Exception as e:  # noqa: BLE001
            r = {"ok": False, "kind": "?", "expr": name, "after": "",
                 "detail": "crashed: %s %s" % (type(e).__name__, (p.stderr or "")[-300:])}
        results.append(r)
    groups = {}
    for r in results:
        g = groups.setdefault(r["kind"], [0, 0])
        g[0] += r["ok"]
        g[1] += 1
    print(json.dumps({
        "passed": sum(r["ok"] for r in results), "total": len(results),
        "by_kind": {k: "%d/%d" % tuple(v) for k, v in groups.items()},
        "failures": [{"expr": r["expr"], "after": r["after"], "detail": r["detail"]} for r in results if not r["ok"]],
    }, indent=1, ensure_ascii=False))


def selftest():
    sys.path.insert(0, HERE)
    import reference
    bad_n = 0
    for steps in CASES:
        ok, detail, sec = run_case(reference, steps)
        if not ok:
            bad_n += 1
            print("MISMATCH %s: %s" % (describe(steps), detail))
        elif sec > 0.5:
            print("slow (%.2fs): %s" % (sec, describe(steps)))
    print("cases: %d, mismatches: %d" % (len(CASES), bad_n))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 3:
        run_one(os.path.abspath(sys.argv[1]), int(sys.argv[2]))
    else:
        run_all(os.path.abspath(sys.argv[1]))
