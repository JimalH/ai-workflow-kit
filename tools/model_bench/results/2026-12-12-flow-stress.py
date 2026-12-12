"""Stress cases taken from the four reviews; run one case on one implementation, print JSON."""
import importlib.util, json, sys, time

def load(path):
    spec = importlib.util.spec_from_file_location("sheet_under_test", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def col(n):  # 1-based
    s = ""
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

def fill_ones(s):
    for r in range(1, 10000): s.set(f"A{r}", "1")

def c01(s, T):
    fill_ones(s)
    for r in range(1, 10000): s.set(f"B{r}", f"=SUM(A1:A{r})")
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 49995000.0); T("set", lambda: s.set("A1", "2"), None)
    T("value2", lambda: s.value("C1"), 50004999.0)
def c02(s, T):
    fill_ones(s); s.set("B1", "1")
    for r in range(2, 10000): s.set(f"B{r}", f"=SUM(B{r-1},A1:A9999)")
    T("value", lambda: s.value("B9999"), 1 + 9998 * 9999.0)
def c03(s, T):
    fill_ones(s)
    for r in range(1, 10000): s.set(f"B{r}", "=SUM(1,A1:A9999)")
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 99990000.0); T("set", lambda: s.set("A1", "2"), None)
    T("value2", lambda: s.value("C1"), 99999999.0)
def c04(s, T):
    fill_ones(s)
    for r in range(1, 10000): s.set(f"B{r}", "=AVERAGE(A1:A9999,A1:A9999)")
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 9999.0)
def c05(s, T):
    fill_ones(s)
    f = "=SUM(" + ",".join(["A1:A9999"] * 100) + ")"
    for r in range(1, 61): s.set(f"B{r}", f)
    s.set("C1", "=SUM(B1:B60)")
    T("value", lambda: s.value("C1"), 60 * 999900.0)
def c06(s, T):
    for c in "AB":
        for r in range(1, 10000): s.set(f"{c}{r}", "=SUM(A1:ZZ9999)")
    s.set("C1", "=SUM(A1:ZZ9999)"); s.set("C2", "=SUM(A1:ZZ9999)")
    T("value", lambda: s.value("A1"), "#CYCLE!"); T("set", lambda: s.set("A1", "1"), None)
    T("value2", lambda: s.value("B1"), "#CYCLE!")
def c07(s, T):
    for i in range(1, 5001): s.set(f"A{i}", f"=SUM(A1:A{i+4999})")
    T("value", lambda: s.value("A1"), "#CYCLE!")
def c08(s, T):
    for c in range(1, 142): s.set(f"{col(c)}1", "1")
    for r in range(2, 142):
        for c in range(1, 142): s.set(f"{col(c)}{r}", f"=COUNT(A1:{col(c)}{r-1})")
    s.set("ZZ1", "=COUNT(A1:EK141)")
    T("value", lambda: s.value("ZZ1"), 19881.0); T("set", lambda: s.set("A1", "2"), None)
    T("value2", lambda: s.value("ZZ1"), 19881.0)
def c09(s, T):
    s.set("A1", "1"); f = "=SUM(" + ",".join(["A1"] * 331) + ")"
    for c in "BC":
        for r in range(1, 8001): s.set(f"{c}{r}", f)
    s.set("D1", "=SUM(B1:C8000)")
    T("value", lambda: s.value("D1"), 5296000.0); T("set", lambda: s.set("A1", "2"), None)
    T("value2", lambda: s.value("D1"), 10592000.0)
def c10(s, T):
    s.set("A1", "2.5"); f = "=SUM(" + ",".join(["ROUND(A1,0)"] * 82) + ")"
    for r in range(1, 10000): s.set(f"B{r}", f)
    s.set("C1", "=SUM(B1:B9999)")
    T("value", lambda: s.value("C1"), 2459754.0)
def c11(s, T):
    s.set("A1", "x" * 1000); s.set("A2", "=" + "&".join(["A1"] * 100))
    for r in range(1, 31): s.set(f"B{r}", "=LEN(" + "&".join(["A2"] * 100) + ")")
    s.set("C1", "=SUM(B1:B30)")
    T("value", lambda: s.value("C1"), 300000000.0)
def c12(s, T):
    s.set("A1", "x" * 1000); s.set("A2", "=" + "&".join(["A1"] * 10))
    for r in range(1, 1501): s.set(f"B{r}", "=LEN(" + "&".join(["A2"] * 101) + ")")
    s.set("C1", "=SUM(B1:B1500)")
    T("value", lambda: s.value("C1"), 1515000000.0)
def c13(s, T):
    s.set("A1", "x" * 1000); s.set("A2", "=" + "&".join(["A1"] * 100)); s.set("A3", "=" + "&".join(["A2"] * 20))
    for r in range(1, 8001): s.set(f"B{r}", '=A3="y"')
    s.set("C1", "=OR(B1:B8000)")
    T("value", lambda: s.value("C1"), False)
# floating-point order: informational only (TASK.md does not state a summation order)
def f1(s, T):
    s.set("A1", "=SUM(1e16,1,-1e16)"); T("value", lambda: s.value("A1"), None, check=False)
def f2(s, T):
    for i, v in enumerate(["-1e308", "1e308", "1e308", "-1e308"], 1): s.set(f"A{i}", v)
    s.set("A5", "=SUM(A1:A4)"); T("value", lambda: s.value("A5"), None, check=False)
    s.set("A6", "x"); T("value2", lambda: s.value("A5"), None, check=False)
def f3(s, T):
    s.set("A1", "=AVERAGE(1e308,1e308)"); T("value", lambda: s.value("A1"), None, check=False)

def show(v):
    code = getattr(v, "code", None)
    return code if code is not None else v

def main():
    path, case = sys.argv[1], sys.argv[2]
    m = load(path); s = m.Sheet(); out = []
    def T(name, fn, want, check=True):
        t = time.perf_counter(); v = fn(); dt = time.perf_counter() - t
        got = show(v)
        ok = (got == want) if check else None
        out.append({"step": name, "sec": round(dt, 3), "got": repr(got), "ok": ok})
    globals()[case](s, T)
    print(json.dumps(out))

if __name__ == "__main__":
    main()
