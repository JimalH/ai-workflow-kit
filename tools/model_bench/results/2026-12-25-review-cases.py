"""Every bug claim with a concrete input from the 18 reviews of 2026-12-25, as runnable cases.

  python 2026-12-25-review-cases.py <sheet.py> <case>     one case, JSON
  python 2026-12-25-review-cases.py --all <runs folder> <out.json>
  python 2026-12-25-review-cases.py --fuzz <runs folder> <reference.py> <seeds>

Names: a* claimed against Astra's draft, o* against Opus's, d* against DeepSeek's,
f* against Astra's by Fable (added 2026-12-26), g* against Fable's,
h* from gpt-6.2-sol, i* from DeepSeek. A call over 2 s breaks TASK.md.
"""
import concurrent.futures as cf
import decimal
import enum
import importlib.util
import json
import math
import os
import random
import subprocess
import sys
import time

LIMIT = 2.0


def load(path):
    spec = importlib.util.spec_from_file_location("sheet_under_test", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules["sheet_under_test"] = m
    spec.loader.exec_module(m)
    return m


def col(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def chain(n):
    """The first n cells of A, then B, then C."""
    return ["%s%d" % (c, r) for c in "ABC" for r in range(1, 10000)][:n]


def ones(s, c, n=9999):
    for r in range(1, n + 1):
        s.set("%s%d" % (c, r), "1")


# --- against Astra's draft
def a01_unrelated_edit(s, T):
    for i, v in enumerate(("0.1", "0.2", "0.3"), 1):
        s.set("A%d" % i, v)
    s.set("C1", "=SUM(A1:A3)")
    for i, v in enumerate(("1e308", "1e308", "-1e308"), 1):
        s.set("E%d" % i, v)
    s.set("F1", "=SUM(E1:E3)")
    for i, v in enumerate(("1e16", "-1e16", "1"), 1):
        s.set("H%d" % i, v)
    s.set("I1", "=SUM(H1:H3)")
    before = [show(s.value(x)) for x in ("C1", "F1", "I1")]
    seen = []
    for x in ("B1", "A9", "A10", "A11", "Z20"):
        s.set(x, "x")
        seen.append([show(s.value(y)) for y in ("C1", "F1", "I1")])
    T("stable", lambda: all(v == before for v in seen), True)
def a02_average_overflow(s, T):
    s.set("A1", "=AVERAGE(1e308,1e308)")
    T("value", lambda: s.value("A1"), 1e308)
def a03_count_grid_100x200(s, T):
    for c in range(1, 101):
        s.set(col(c) + "1", "1")
    for r in range(2, 201):
        for c in range(1, 101):
            s.set("%s%d" % (col(c), r), "=COUNT(A1:%s%d)" % (col(c), r - 1))
    T("value", lambda: s.value("CV200"), 19900.0)
def a04_len90_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=SUM(" + ",".join(["LEN(%s)" % p] * 90) + ")")
    T("value", lambda: s.value(cs[-1]), 270.0)
def a05_concat_10k(s, T):
    s.set("A1", "x" * 10000)
    for r in range(1, 1001):
        s.set("B%d" % r, "=LEN(" + "&".join(["A1"] * 101) + ")")
    s.set("C1", "=SUM(B1:B1000)")
    T("value", lambda: s.value("C1"), 1010000000.0)
def a06_round50_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=" + "ROUND(" * 50 + p + ",0)" * 50)
    T("value", lambda: s.value(cs[-1]), 1.0)
def a07_same_range_100x(s, T):
    ones(s, "A")
    f = "=COUNT(" + ",".join(["A1:A9998"] * 100) + ")"
    for r in range(1, 5001):
        s.set("B%d" % r, f)
    s.set("C1", "=SUM(B1:B5000)")
    T("value", lambda: s.value("C1"), 4999000000.0)
def a08_if50_ops_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=" + "IF(TRUE," * 50 + p + "+A1-A1" * 49 + "+1" + ",0)" * 50)
    T("value", lambda: s.value(cs[-1]), 20000.0)
def a09_prefix_rowmajor(s, T):
    cs = ["%s%d" % (col(c), r) for r in range(1, 201) for c in range(1, 101)]
    s.set("A1", "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=COUNT(A1:%s)" % p)
    T("value", lambda: s.value("CV200"), 19800.0)
def a10_count_upleft(s, T):
    for r in range(1, 142):
        for c in range(1, 142):
            s.set("%s%d" % (col(c), r), "1" if r == 1 or c == 1 else "=COUNT(A1:%s%d)" % (col(c - 1), r - 1))
    T("value", lambda: s.value("EK141"), 19600.0)
def a11_parens48_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=" + "(" * 48 + "(%s)" % p + "-(%s)+(%s)" % (p, p) * 50 + ")" * 48)
    T("value", lambda: s.value(cs[-1]), 1.0)
def a12_literal_320x_chain(s, T):
    s.set("D1", "1")
    cs = chain(19990)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=MAX(%s%s)" % (p, ",D1" * 320))
    T("value", lambda: s.value(cs[-1]), 1.0)
def a13_90_windows(s, T):
    rnd = random.Random(1)
    for r in range(1, 101):
        for c in range(1, 101):
            s.set("%s%d" % (col(c), r), "1")
    for r in range(1, 1001):
        w = ["%s%d:%s%d" % (col(rnd.randint(1, 26)), rnd.randint(1, 9), col(rnd.randint(27, 99)), rnd.randint(50, 99))
             for _ in range(90)]
        s.set("ZA%d" % r, "=MAX(" + ",".join(w) + ")")
    s.set("ZZ1", "=SUM(ZA1:ZA1000)")
    T("value", lambda: s.value("ZZ1"), 1000.0)
def a14_neg_paren50_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=" + "-(" * 50 + "-" * 50 + p + ")" * 50)
    T("value", lambda: s.value(cs[-1]), 1.0)


# --- against Opus's draft
def o01_average_precision(s, T):
    s.set("A1", "9007199254740990")
    s.set("B1", "=AVERAGE(A1,A1,A1)-A1")
    T("value", lambda: s.value("B1"), 0.0)
def o02_40_ranges_2d(s, T):
    for c in range(2, 677):
        s.set(col(c) + "41", "1")
    for i in range(1, 3001):
        s.set("ZZ%d" % i, "=SUM(" + ",".join("B%d:YZ%d" % (k, i + 40) for k in range(1, 41)) + ")")
    s.set("ZA1", "=SUM(ZZ1:ZZ3000)")
    T("value", lambda: s.value("ZA1"), 81000000.0)
def o03_untaken_if(s, T):
    s.set("A1", "x" * 4096)
    for r in range(1, 4001):
        s.set("B%d" % r, "=LEN(" + "&".join(["A1"] * 101) + ")")
    s.set("C1", "=SUM(B1:B4000)")
    s.set("D1", "=IF(TRUE,7,C1)")
    T("value", lambda: s.value("D1"), 7.0)
def o04_20_ranges_8000(s, T):
    for r in range(1, 8001):
        s.set("M%d" % r, "1")
    for i in range(1, 8001):
        s.set("A%d" % i, "=COUNT(" + ",".join("B%d:ZY%d" % (k, i + 20) for k in range(1, 21)) + ")")
    s.set("ZZ1", "=SUM(A1:A8000)")
    T("value", lambda: s.value("ZZ1"), 641755800.0)
def o05_strenum(s, T):
    s.set("A1", enum.StrEnum("Label", {"ITEM": "abc"}).ITEM)
    s.set("B1", "=LEN(A1)")
    T("value", lambda: s.value("B1"), 3.0)
def o06_40_ranges_chain(s, T):
    s.set("A1", "1")
    for i in range(2, 10000):
        s.set("A%d" % i, "=COUNT(" + ",".join("A%d:A%d" % (max(1, i - j), i - 1) for j in range(1, 41)) + ")")
    T("value", lambda: s.value("A9999"), 820.0)
def o07_48_random_ranges(s, T):
    ones(s, "A", 4000)
    rnd = random.Random(42)
    for r in range(1, 4001):
        s.set("B%d" % r, "=SUM(" + ",".join("A%d:A%d" % (rnd.randint(1, 4000), rnd.randint(1, 4000)) for _ in range(48)) + ")")
    s.set("C1", "=SUM(B1:B4000)")
    T("value", lambda: s.value("C1"), None)
def o08_20_random_ranges(s, T):
    ones(s, "A", 9998)
    rnd = random.Random(7)
    for r in range(1, 9999):
        s.set("B%d" % r, "=SUM(" + ",".join("A%d:A%d" % (rnd.randint(1, 4999), rnd.randint(4999, 9998)) for _ in range(20)) + ")")
    s.set("C1", "=SUM(B1:B9998)")
    T("value", lambda: s.value("C1"), None)
def o09_concat_nested(s, T):
    s.set("A1", "x" * 250)
    for i in (2, 3, 4):
        s.set("A%d" % i, "=" + "&".join(["A%d" % (i - 1)] * 101))
    s.set("A5", "=LEN(A4)")
    s.value("A3")
    T("value", lambda: s.value("A5"), 257575250.0)
def o10_5_ranges_2d(s, T):
    rnd = random.Random(3)
    for r in range(1, 101):
        for c in range(1, 101):
            s.set("%s%d" % (col(c), r), "1")
    for r in range(1, 9999):
        w = ["%s%d:%s%d" % (col(rnd.randint(1, 20)), rnd.randint(1, 39), col(rnd.randint(71, 100)), rnd.randint(60, 100)) for _ in range(5)]
        s.set("ZA%d" % r, "=SUM(" + ",".join(w) + ")")
    s.set("ZZ9999", "=COUNT(ZA1:ZB9999)")
    T("value", lambda: s.value("ZZ9999"), 9998.0)


# --- against DeepSeek's draft
def d01_set_shared_range(s, T):
    for c in "AC":
        for r in range(1, 10000):
            s.set("%s%d" % (c, r), "=SUM(B1:B9999)")
    T("set", lambda: s.set("B1", "1"), None)
def d02_same_range_1200(s, T):
    ones(s, "A")
    for r in range(1, 1201):
        s.set("B%d" % r, "=SUM(A1:A9999)")
    s.set("C1", "=SUM(B1:B1200)")
    T("value", lambda: s.value("C1"), 11998800.0)
def d03_self_cycles(s, T):
    for r in range(1, 8001):
        s.set("A%d" % r, "=COUNT(A1:A%d)" % r)
    T("value", lambda: s.value("A8000"), "#CYCLE!")
def d04_untaken_if_ranges(s, T):
    ones(s, "A")
    for r in range(1, 1201):
        s.set("B%d" % r, "=SUM(A1:A9999)")
    s.set("C1", "=IF(TRUE,7,SUM(B1:B1200))")
    T("value", lambda: s.value("C1"), 7.0)
def d05_running_count_chain(s, T):
    s.set("A1", "1")
    for r in range(2, 9001):
        s.set("A%d" % r, "=COUNT(A1:A%d)" % (r - 1))
    T("value", lambda: s.value("A9000"), 8999.0)
    T("set", lambda: s.set("A1", "2"), None)
def d06_set_other_columns(s, T):
    f = "+SUM(" + ",".join("%s1:%s9999" % (c, c) for c in "BCDEFGHIJK") + ")"
    s.set("A1", "1")
    for r in range(2, 4001):
        s.set("A%d" % r, "=A%d%s" % (r - 1, f))
    T("set", lambda: s.set("A1", "2"), None)
def d07_untaken_empty_range(s, T):
    s.set("A1", "1")
    for r in range(2, 6001):
        s.set("A%d" % r, "=IF(TRUE,A%d,SUM(B1:B9999))" % (r - 1))
    T("value", lambda: s.value("A6000"), 1.0)
def d08_decimal_traps(s, T):
    s.set("A1", "=ROUND(2.5,0)")
    def go():
        with decimal.localcontext() as ctx:
            ctx.traps[decimal.Inexact] = True
            return s.value("A1")
    T("value", go, 3.0)
def d09_error_object_shared(s, T):
    s.set("A1", "=1/0")
    e = s.value("A1")
    try:
        e.code = "#REF!"
    except AttributeError:
        pass
    s2 = type(s)()
    s2.set("B1", "=1/0")
    T("value", lambda: s2.value("B1"), "#DIV/0!")
def d10_500_over_19500(s, T):
    cells = ["%s%d" % (col(c), r) for r in range(1, 29) for c in range(1, 703)][:19500]
    for c in cells:
        s.set(c, "1")
    for i in range(1, 501):
        s.set("%s29" % col(i), "=SUM(A1:ZZ28)" + ("+%s29" % col(i - 1) if i > 1 else ""))
    T("value", lambda: s.value("%s29" % col(500)), 19500.0 * 500)
def d11_set_many_dependents(s, T):
    s.set("A1", "1")
    cells = ["%s%d" % (col(c), r) for r in range(1, 16) for c in range(1, 703)][1:10000]
    for c in cells:
        s.set(c, "=A1+1")
    for c in ["%s%d" % (col(c), r) for r in range(9985, 10000) for c in range(1, 703)][:9999]:
        s.set(c, "=SUM(A1:ZZ9984)")
    T("set", lambda: s.set("A1", "2"), None)
def d12_near_sheet_range_chain(s, T):
    s.set("A1", "1")
    for r in range(2, 4001):
        s.set("A%d" % r, "=A%d+SUM(D1:ZZ9999)" % (r - 1))
    T("value", lambda: s.value("A4000"), 1.0)
def d13_set_12000_shared(s, T):
    for c in chain(12000):
        s.set(c, "=SUM(D1:ZZ9999)")
    T("set", lambda: s.set("D1", "1"), None)
def d14_running_average(s, T):
    s.set("A1", "1")
    for r in range(2, 10000):
        s.set("A%d" % r, "=SUM(A1:A%d)/%d" % (r - 1, r - 1))
    T("value", lambda: s.value("A9999"), 1.0)
    T("set", lambda: s.set("A1", "2"), None)
def d15_share_of_total(s, T):
    ones(s, "A")
    for r in range(1, 10000):
        s.set("B%d" % r, "=A%d/SUM(A1:A9999)" % r)
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), None)
    T("set", lambda: s.set("A1", "2"), None)
def d16_count_100_copies(s, T):
    for c in "BC":
        ones(s, c, 9990)
    for r in range(1, 13):
        s.set("A%d" % r, "=COUNT(" + ",".join(["B1:C9999"] * 100) + ")")
    s.set("A14", "=SUM(A1:A12)")
    T("value", lambda: s.value("A14"), 23976000.0)
def d17_running_total(s, T):
    ones(s, "A")
    for r in range(1, 10000):
        s.set("B%d" % r, "=SUM(A1:A%d)" % r)
    s.set("C1", "=MAX(B1:B9999)")
    T("value", lambda: s.value("C1"), 9999.0)


# --- against Astra's draft, from the Fable reviews added on 2026-12-26
def f01_false_overflow(s, T):
    for i, v in enumerate(("-1e308", "-5e307", "1e308", "1e308", "-5e307"), 1):
        s.set("A%d" % i, v)
    s.set("C1", "=SUM(A1:A5)")
    T("before", lambda: s.value("C1"), 0.0)
    s.set("E9", "7")
    T("after", lambda: s.value("C1"), 0.0)
def f02_80_random_ranges(s, T):
    ones(s, "A")
    rnd = random.Random(5)
    for r in range(1, 10000):
        w = (sorted((rnd.randint(1, 9999), rnd.randint(1, 9999))) for _ in range(80))
        s.set("B%d" % r, "=SUM(" + ",".join("A%d:A%d" % (a, b) for a, b in w) + ")")
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), None)
def f03_sum_plus_minus_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        n = (1000 - len("=SUM(1)")) // (2 * len(p) + 3)
        s.set(c, "=SUM(" + ("%s,-%s," % (p, p)) * min(n, 100) + "1)")
    T("value", lambda: s.value(cs[-1]), 1.0)
def f04_if49_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=" + "IF(TRUE," * 49 + p + "+1" + ",0)" * 49)
    T("value", lambda: s.value(cs[-1]), 20000.0)


# --- against Fable's draft of 2026-12-12 (added 2026-12-26)
def g01_set_shared_formulas(s, T):
    for c in chain(20000):
        s.set(c, "=SUM(A1:ZZ9999)")
    T("value", lambda: s.value("A1"), "#CYCLE!")
    T("set", lambda: s.set("A1", "1"), None)
def g02_running_total(s, T):
    ones(s, "A")
    for r in range(1, 10000):
        s.set("B%d" % r, "=SUM(A1:A%d)" % r)
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 49995000.0)
def g03_sum_1_and_range(s, T):
    ones(s, "A")
    for r in range(1, 10000):
        s.set("B%d" % r, "=SUM(1,A1:A9999)")
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 99990000.0)
def g04_cycle_many_ranges(s, T):
    for r in range(1, 6001):
        s.set("A%d" % r, "=COUNT(A1:A%d)" % (9999 - r))
    T("value", lambda: s.value("A1"), "#CYCLE!")
def g05_chain_of_tails(s, T):
    s.set("A9999", "1")
    for r in range(1, 9999):
        s.set("A%d" % r, "=SUM(A%d:A9999)*0+1" % (r + 1))
    T("value", lambda: s.value("A1"), 1.0)
def g06_untaken_ranges(s, T):
    for r in range(1, 10000):
        s.set("A%d" % r, "=1")
        s.set("B%d" % r, "=IF(TRUE,7,A1:A%d)" % r)
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 69993.0)
def g07_untaken_if(s, T):
    ones(s, "A")
    for r in range(1, 1001):
        s.set("B%d" % r, "=SUM(" + ",".join(["A1:A9999"] * 8) + ")")
    s.set("C1", "=SUM(B1:B1000)")
    s.set("D1", "=IF(TRUE,7,C1)")
    T("value", lambda: s.value("D1"), 7.0)
def g08_concat_4096(s, T):
    s.set("A1", "x" * 4096)
    f = "=LEN(" + "&".join(["A1"] * 100) + ")"
    s.set("B1", f)
    for r in range(2, 5001):
        s.set("B%d" % r, f + "+B%d" % (r - 1))
    T("value", lambda: s.value("B5000"), 2048000000.0)
def g09_compare_long_text(s, T):
    s.set("A1", "x" * 1000)
    s.set("A2", "=" + "&".join(["A1"] * 100))
    s.set("A3", "=" + "&".join(["A2"] * 20))
    for r in range(1, 8001):
        s.set("B%d" % r, '=A3="y"')
    s.set("C1", "=OR(B1:B8000)")
    T("value", lambda: s.value("C1"), False)
def g10_str_subclass(s, T):
    class Text(str):
        pass
    s.set("A1", Text("red"))
    s.set("B1", "=A1+1")
    s.set("B2", '=A1="RED"')
    T("add", lambda: s.value("B1"), "#VALUE!")
    T("compare", lambda: s.value("B2"), True)
def g11_error_object_del(s, T):
    s.set("A1", "=1/0")
    e = s.value("A1")
    try:
        del e.code
    except AttributeError:
        pass
    s2 = type(s)()
    s2.set("B1", "=1/0")
    T("value", lambda: s2.value("B1").code, "#DIV/0!")
def g12_round_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        a = "ROUND(%s,0)" % p
        s.set(c, "=MAX(" + ",".join([a] * ((1000 - 5) // (len(a) + 1))) + ")")
    T("value", lambda: s.value(cs[-1]), 1.0)


# --- from the gpt-6.2-sol reviews (added 2026-12-26): h01-h05 against Fable's draft, h06-h08 against Opus's
def h01_set_30_ranges(s, T):
    f = "=COUNT(" + ",".join("A1:B%d" % r for r in range(4001, 4031)) + ")"
    for r in range(1, 2501):
        s.set("A%d" % r, f)
    s.value("A1")
    T("set", lambda: s.set("A1", "1"), None)
def h02_set_90_ranges(s, T):
    f = "=COUNT(" + ",".join("A1:B%d" % r for r in range(2000, 2090)) + ")"
    for r in range(1, 2001):
        s.set("A%d" % r, f)
    s.value("A1")
    T("set", lambda: s.set("A1", "1"), None)
def h03_moving_windows(s, T):
    ones(s, "A", 9900)
    for r in range(1, 9901):
        q, m = divmod(r - 1, 100)
        s.set("B%d" % r, "=COUNT(A%d:A%d)" % (q + 1, 9801 + m))
    s.set("C1", "=SUM(B1:B9900)")
    T("value", lambda: s.value("C1"), 97034850.0)
def h04_sum_20_copies(s, T):
    ones(s, "A", 5000)
    for r in range(1, 1001):
        s.set("B%d" % r, "=SUM(" + ",".join(["A1:A5000"] * 20) + ")")
    s.set("C1", "=SUM(B1:B1000)")
    T("value", lambda: s.value("C1"), 100000000.0)
def h05_round15_chain(s, T):
    cs = chain(20000)
    s.set(cs[0], "1")
    for p, c in zip(cs, cs[1:]):
        s.set(c, "=MAX(" + ",".join(["ROUND(%s,15)" % p] * 60) + ")")
    T("value", lambda: s.value(cs[-1]), 1.0)
def h06_50_range_counts(s, T):
    ones(s, "A", 5000)
    for i in range(1, 4501):
        s.set("B%d" % i, "=COUNT(" + ",".join("A%d:A%d" % (i, e) for e in range(4500, 4550)) + ")")
    s.set("C1", "=SUM(B1:B4500)")
    T("value", lambda: s.value("C1"), 511875000.0)
def h07_50_range_sums(s, T):
    ones(s, "A")
    for i in range(6000):
        lo, hi = 1001 + i % 400, 8500 + 50 * (i // 400)
        s.set("B%d" % (i + 1), "=SUM(" + ",".join("A%d:A%d" % (lo, hi + j) for j in range(50)) + ")")
    s.set("C1", "=SUM(B1:B6000)")
    T("value", lambda: s.value("C1"), 2302500000.0)
def h08_untaken_compare(s, T):
    s.set("A1", "a")
    for r in range(2, 24):
        s.set("A%d" % r, "=A%d&A%d" % (r - 1, r - 1))
    for r in range(1, 1501):
        s.set("B%d" % r, "=A23=A23")
    s.set("C1", "=IF(TRUE,1,AND(B1:B1500))")
    T("value", lambda: s.value("C1"), 1.0)


# --- from the DeepSeek V4.1 Flash reviews of Fable's draft (added 2026-12-26)
def i01_untaken_running_total(s, T):
    ones(s, "A")
    for r in range(1, 10000):
        s.set("B%d" % r, "=SUM(A1:A%d)" % r)
    s.set("C1", "=SUM(B1:B9999)")
    s.set("D1", "=IF(TRUE,1,C1)")
    T("value", lambda: s.value("D1"), 1.0)
def i02_set_in_shared_block(s, T):
    for c in ["%s%d" % (c, r) for r in range(1, 6668) for c in "ABC"][:20000]:
        s.set(c, "=COUNT(A1:C6667)")
    T("value", lambda: s.value("A1"), "#CYCLE!")
    T("set", lambda: s.set("A1", "0"), None)
def i03_chain_of_shrinking(s, T):
    ones(s, "A")
    s.set("B1", "=SUM(A1:A9999)")
    for i in range(2, 10000):
        s.set("B%d" % i, "=B%d+SUM(A1:A%d)" % (i - 1, 10000 - i))
    T("value", lambda: s.value("B9999"), 9999.0 + 49985001.0)
def i04_nested_cycles(s, T):
    for r in range(1, 6667):
        for c in "ABC":
            s.set("%s%d" % (c, r), "=COUNT(A1:C%d)" % r)
    T("value", lambda: s.value("C6666"), "#CYCLE!")


CASES = {k: v for k, v in list(globals().items()) if k[:1] in "aodfghi" and k[1:3].isdigit()}


def show(v):
    code = getattr(v, "code", None)
    return code if code is not None and not isinstance(v, (str, float, bool)) else v


def one(path, case):
    m = load(path)
    s, out = m.Sheet(), []

    def T(name, fn, want):
        t = time.perf_counter()
        try:
            got = show(fn())
        except Exception as e:  # noqa: BLE001
            got = "raised " + type(e).__name__
        dt = time.perf_counter() - t
        out.append({"step": name, "sec": round(dt, 2), "got": repr(got), "ok": want is None or got == want})
    CASES[case](s, T)
    wrong, slow = any(not x["ok"] for x in out), any(x["sec"] > LIMIT for x in out)
    return {"verdict": "wrong" if wrong else "slow" if slow else "ok", "max": max(x["sec"] for x in out), "steps": out}


def run_all(runs, dst, jobs=5, cap=45):
    names = sorted(os.listdir(runs))
    todo = [(n, c) for c in CASES for n in names]

    def go(x):
        p = os.path.join(runs, x[0], "sheet.py")
        try:
            r = subprocess.run([sys.executable, __file__, p, x[1]], capture_output=True, text=True, timeout=cap)
            return json.loads(r.stdout) if r.returncode == 0 else {"verdict": "wrong", "max": 0, "err": r.stderr[-300:]}
        except subprocess.TimeoutExpired:
            return {"verdict": "slow", "max": cap}
    with cf.ThreadPoolExecutor(jobs) as ex:
        res = dict(zip(todo, ex.map(go, todo)))
    # near the limit: once more alone, keep the faster time
    for x, r in res.items():
        if r["verdict"] == "slow" and r["max"] < 4:
            again = go(x)
            if again["max"] < r["max"]:
                res[x] = again
    out = {c: {n: res[(n, c)] for n in names} for c in CASES}
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print("%-26s" % "case", *("%-21s" % n for n in names))
    for c in CASES:
        print("%-26s" % c, *("%-21s" % ("%s %.1f" % (out[c][n]["verdict"], out[c][n]["max"])) for n in names))


def fuzz(runs, ref, seeds):
    """Small random sheets against the reference; float differences in the last digits are not counted."""
    mods = {n: load(os.path.join(runs, n, "sheet.py")) for n in sorted(os.listdir(runs))}
    refm = load(ref)
    lits = ["1", "2", "-3", "0.5", "0", "TRUE", "FALSE", "abc", "12", "", "1e3", " 1", "-0", "tRuE", "x\"y"]
    cells = ["%s%d" % (c, r) for c in "ABCD" for r in range(1, 6)]
    atoms = ["1", "2.5", "0", "1e3", '"a"', '"12"', '""', "TRUE", "false", "A0", "foo", "ZZZ1", '"TRUE"', "1e999"]

    def expr(g, d):
        k = g.random()
        if d <= 0 or k < .3:
            return g.choice(atoms) if g.random() < .5 else g.choice(cells)
        if k < .6:
            return expr(g, d - 1) + g.choice("+ - * / ^ & = <> < <= > >=".split()) + expr(g, d - 1)
        if k < .7:
            return "(" + expr(g, d - 1) + ")"
        if k < .76:
            return g.choice("+-") + expr(g, d - 1)
        f = g.choice("SUM AVERAGE MIN MAX COUNT AND OR IF NOT LEN ROUND BAD".split())
        n = {"IF": g.choice((2, 3, 3)), "NOT": 1, "LEN": 1, "ROUND": 2}.get(f, g.randint(1, 3))
        if g.random() < .04:
            n += 1
        a = [g.choice(cells) + ":" + g.choice(cells) if g.random() < .3 else expr(g, d - 1) for _ in range(n)]
        return f + "(" + ",".join(a) + ")"

    def same(x, y):
        if type(x) is float and type(y) is float:
            return x == y or math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9)
        return type(x) is type(y) and x == y
    bad = {n: [] for n in mods}
    for seed in range(seeds):
        g = random.Random(seed)
        script = [(g.choice(cells), "=" + expr(g, 3) if g.random() < .6 else g.choice(lits)) for _ in range(30)]
        sheets = {n: m.Sheet() for n, m in mods.items()}
        r = refm.Sheet()
        for i, (c, v) in enumerate(script):
            want = attempt(r, c, v)
            for n, s in sheets.items():
                if attempt(s, c, v) != want:
                    bad[n].append((seed, c, v, "set"))
            if i % 6 == 5:
                for q in cells:
                    w = show(r.value(q))
                    for n, s in sheets.items():
                        try:
                            got = show(s.value(q))
                        except Exception as e:  # noqa: BLE001
                            got = e
                        if not same(got, w):
                            bad[n].append((seed, q, s.content(q), "got %r want %r" % (got, w)))
    for n, b in bad.items():
        print("%-24s differences: %d" % (n, len(b)), b[:2])


def attempt(s, c, v):
    try:
        s.set(c, v)
        return "ok"
    except ValueError:
        return "ValueError"
    except Exception as e:  # noqa: BLE001
        return type(e).__name__


if __name__ == "__main__":
    if sys.argv[1] == "--all":
        run_all(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "--fuzz":
        fuzz(sys.argv[2], sys.argv[3], int(sys.argv[4]))
    else:
        print(json.dumps(one(sys.argv[1], sys.argv[2])))
