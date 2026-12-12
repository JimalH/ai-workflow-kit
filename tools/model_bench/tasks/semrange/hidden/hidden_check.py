"""Hidden acceptance check for the version-range task.

  python hidden_check.py <submission_dir>          run every case, print JSON summary
  python hidden_check.py <submission_dir> <index>  run one case (used internally, isolated process)
  python hidden_check.py --selftest                check reference.py against the expected answers below

Expected answers are written by hand from TASK.md; the self-test keeps reference.py honest.
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
E = "ValueError"

COMPARE = [
    ("1.0.0", "2.0.0", -1), ("2.0.0", "2.0.0", 0), ("1.10.0", "1.9.0", 1), ("1.0.10", "1.0.9", 1),
    ("1.0.0-alpha", "1.0.0", -1), ("1.0.0-alpha", "1.0.0-alpha.1", -1), ("1.0.0-alpha.1", "1.0.0-alpha.beta", -1),
    ("1.0.0-alpha.beta", "1.0.0-beta", -1), ("1.0.0-beta.2", "1.0.0-beta.11", -1), ("1.0.0-beta.11", "1.0.0-rc.1", -1),
    ("1.0.0-rc.1+build.5", "1.0.0-rc.1", 0), ("1.0.0+a", "1.0.0+b", 0), ("1.0.0-Alpha", "1.0.0-alpha", -1),
    ("1.0.0-a-b", "1.0.0-a", 1), ("99999999999999999999.0.0", "9999999999999999999.0.0", 1),
    ("1.0.0-0", "1.0.0-a", -1), ("1.0.0-1a", "1.0.0-1", 1), ("1.0.0-01a", "1.0.0-1a", -1),
    ("1.2.3+01", "1.2.3", 0), ("2.0.0", "1.99.99", 1),
]

BAD_VERSIONS = [
    "1.2", "1.2.3.4", "01.2.3", "1.02.3", "1.2.03", "v1.2.3", " 1.2.3", "1.2.3 ", "1.2.3-", "1.2.3+",
    "1.2.3-01", "1.2.3-a..b", "1.2.3+a..b", "1.2.3-a_b", "1.2.3-é", "1.2.3+a+b", "1.2.-3", "",
    "１.2.3", "1_0.2.3", "+1.2.3", "a.b.c", "1.2.3-١",
]

SATISFIES = [
    ("1.2.3", "1.2.3", True), ("1.2.3+build", "=1.2.3", True), ("1.2.4", "1.2.3", False), ("1.2.3", "1.2.3+other", True),
    ("1.9.9", "1", True), ("2.0.0", "1", False), ("1.0.0", "1.x", True), ("1.9.0", "=1", True),
    ("1.2.9", "1.2", True), ("1.3.0", "1.2.x", False),
    ("1.3.0", ">1.2", True), ("1.2.9", ">1.2", False), ("2.0.0", ">1", True), ("1.9.9", ">1", False),
    ("1.2.0", ">=1.2", True), ("1.1.9", ">=1.2", False), ("1.1.9", "<1.2", True), ("1.2.0", "<1.2", False),
    ("1.2.99", "<=1.2", True), ("1.3.0", "<=1.2", False), ("0.9.9", "<1", True), ("1.2.3", "<=1.2.3", True),
    ("1.2.9", "~1.2.3", True), ("1.3.0", "~1.2.3", False), ("1.2.2", "~1.2.3", False), ("1.9.0", "~1", True),
    ("1.2.0", "~1.2", True), ("1.9.0", "~1.x", True), ("2.0.0", "~1.x", False), ("1.2.9", "~1.2.x", True),
    ("1.3.0", "~1.2.x", False),
    ("1.9.9", "^1.2.3", True), ("2.0.0", "^1.2.3", False), ("0.2.9", "^0.2.3", True), ("0.3.0", "^0.2.3", False),
    ("0.0.3", "^0.0.3", True), ("0.0.4", "^0.0.3", False), ("0.0.9", "^0.0", True), ("0.1.0", "^0.0", False),
    ("0.0.9", "^0.0.x", True), ("0.9.0", "^0.x", True), ("1.0.0", "^0", False), ("0.2.5", "^0.2", True),
    ("0.3.0", "^0.2", False), ("1.0.0", "^1.x", True), ("1.1.0", "^1.2", False), ("0.0.0", "^0.0.0", True),
    ("0.0.1", "^0.0.0", False), ("0.1.5", "^0.1.x", True),
    ("5.0.0", "*", True), ("0.0.0", "x", True), ("5.0.0", ">*", False), ("5.0.0", "<*", False),
    ("5.0.0", ">=*", True), ("5.0.0", "<=*", True), ("5.0.0", "~*", True), ("5.0.0", "^*", True),
    ("1.5.0", ">=1.2.3 <2.0.0", True), ("2.0.0", ">=1.2.3 <2.0.0", False), ("1.5.0", ">1.2.3\t<1.6.0  ", True),
    ("3.0.0", "1.x || >=2.5.0", True), ("2.4.0", "1.x||>=2.5.0", False), ("2.4.0", " 1.x  ||  2.4.0 ", True),
    ("2.3.4", "1.2.3 - 2.3.4", True), ("2.3.5", "1.2.3 - 2.3.4", False), ("1.2.0", "1.2 - 2.3.4", True),
    ("2.3.9", "1.2.3 - 2.3", True), ("2.4.0", "1.2.3 - 2.3", False), ("2.9.9", "1.2.3 - 2", True),
    ("3.0.0", "1.2.3 - 2", False), ("9.0.0", "1.2 - *", True), ("0.0.1", "* - 1.0.0", True),
    ("2.3.9", "1.2.3\t-\t2.3.x", True),
    ("1.2.3-beta.5", ">=1.2.3-beta.2 <1.3.0", True), ("1.2.4-beta", ">=1.2.3-beta.2 <1.3.0", False),
    ("2.0.0-rc.1", "*", False), ("1.5.0-rc.1", "^1.0.0", False), ("1.2.3-beta.3", "~1.2.3-beta.2", True),
    ("1.2.3-alpha", "~1.2.3-beta.2", False), ("1.2.3-beta", "1.2.3-beta", True), ("1.2.3-beta", "<1.2.3", False),
    ("1.2.3-beta", "<1.2.3 || 1.2.3-beta", True), ("1.2.3-beta", ">1.2.2 <1.2.3-z", True),
    ("1.2.3-rc.1", "1.2.3-alpha - 1.2.3", True), ("1.2.4-rc.1", "1.2.3-alpha - 1.3.0", False),
    ("1.0.0-0", "1.0.0-0 - 2", True), ("0.0.3-rc.2", "^0.0.3-rc", True), ("1.2.3-beta", "1.2.3-beta || *", True),
    ("1.2.3-beta", ">=1.2.3-alpha || >=1.0.0", True), ("1.3.0-beta", ">=1.2.3-alpha <2", False),
    ("1.2.3-beta", ">=1.0.0 <2.0.0 || 1.2.3-alpha", False), ("1.2.3-beta+b1", "=1.2.3-beta+b2", True),
    ("10000000000000000000.0.0", ">9999999999999999999", True),
]

BAD_RANGES = [
    "", "   ", "1.2.3 ||", "|| 1.2.3", "1.2.3 |||| 2.0.0", "1.2.3 | 2.0.0", ">= 1.2.3", "==1.2.3", "~>1.2",
    ">=^1.2.3", "v1.2.3", "1.x.3", "1.2-beta", "1.2.3.4", "01.2", "1.2 - ", "1.2.3 -2.0.0",
    "1.2.3 - 2.0.0 - 3.0.0", ">1.2.3 - 2.0.0", "1.2.3 - 2.0.0 <3", "1.2.3-", "x.1", "*.1", "1.*.2", "^", ">",
    "1.2.3 && 2.0.0", "1..2", "1.2.3-01", "**", "xx", "1.2.3,2.0.0", "1_0", "١.2.3", "1.2.x-beta", "~ 1.2",
]

MAX = [
    (["1.2.3", "1.2.4", "1.3.0", "2.0.0"], "~1.2", "1.2.4"),
    (["2.0.0-rc.1", "1.9.9", "1.5.0"], "^1.0.0", "1.9.9"),
    (["1.10.0", "1.9.0", "1.2.0"], "1.x", "1.10.0"),
    (["1.0.0+b", "1.0.0+a", "0.9.0"], "*", "1.0.0+b"),
    (["0.9.0", "1.0.0+a", "1.0.0+b"], "*", "1.0.0+a"),
    (["not", "1.2", "v1.2.3", "1.2.3", "01.2.4"], ">=1", "1.2.3"),
    ([], "1.x", None),
    (["0.1.0"], ">=1", None),
    (["1.2.3-beta.10", "1.2.3-beta.9", "1.2.3-beta.2"], ">=1.2.3-beta.1", "1.2.3-beta.10"),
    (["3.0.0", "2.5.0", "1.0.0"], "<2 || >=3", "3.0.0"),
    (["1.0.0-rc.1", "1.0.0", "1.0.0-rc.2"], ">=1.0.0-rc.1", "1.0.0"),
    (["1.0.0-rc.1", "0.9.0", "1.0.0-rc.2"], ">=1.0.0-rc.1", "1.0.0-rc.2"),
]
MAX_BAD = [([], ">= 1"), (["1.0.0"], "1.x.3")]

BIG_RANGE = "^7.3.0 || >=40.0.0-rc.0 <40.0.1"
LIMIT_BIG = 4.0   # task says 2 s; margin for machine load
LIMIT_ONE = 1.0


def big_list():
    out = []
    for i in range(100000):
        v = "%d.%d.%d" % (i % 50, i % 97, i % 89)
        if i % 7 == 0:
            v += "-rc.%d" % (i % 13)
        if i % 11 == 0:
            v += "+b%d" % i
        if i % 101 == 0:
            v = "x" + v
        out.append(v)
    return out


def cases():
    out = [("compare", (a, b), w) for a, b, w in COMPARE]
    out += [("compare", (v, "1.0.0"), E) for v in BAD_VERSIONS]
    out += [("satisfies", (v, r), w) for v, r, w in SATISFIES]
    out += [("satisfies", ("1.2.3", r), E) for r in BAD_RANGES]
    out += [("satisfies", ("1.2", "*"), E)]
    out += [("max_satisfying", (vs, r), w) for vs, r, w in MAX]
    out += [("max_satisfying", (vs, r), E) for vs, r in MAX_BAD]
    out += [("max_satisfying", ("BIG", BIG_RANGE), "REF")]
    return out


def show(fn, args):
    if args[0] == "BIG":
        return "%s(<100,000 versions>, %r)" % (fn, args[1])
    return "%s(%s)" % (fn, ", ".join(repr(a) for a in args))


def run_one(sub, idx):
    sys.path.insert(0, sub)
    fn, args, want = cases()[idx]
    if args[0] == "BIG":
        sys.path.insert(0, HERE)
        import reference
        args = (big_list(), args[1])
        want = reference.max_satisfying(*args)
    import semrange
    t0 = time.perf_counter()
    try:
        got, err = getattr(semrange, fn)(*args), None
    except ValueError:
        got, err = None, E
    except Exception as e:  # noqa: BLE001
        got, err = None, type(e).__name__
    dt = time.perf_counter() - t0
    if want == E:
        ok = err == E
        detail = "expected ValueError, got %s" % (err or repr(got))
    else:
        ok = err is None and got == want and type(got) is type(want)
        detail = "want %r, got %s" % (want, err or repr(got))
    limit = LIMIT_BIG if len(args[0]) == 100000 else LIMIT_ONE
    if ok and dt > limit:
        ok, detail = False, "too slow: %.2fs" % dt
    print(json.dumps({"ok": ok, "kind": "invalid" if want == E else "valid", "expr": show(fn, cases()[idx][1]),
                      "after": "", "detail": detail, "sec": round(dt, 4)}))


def run_all(sub):
    results = []
    for i, (fn, args, want) in enumerate(cases()):
        name = show(fn, args)
        try:
            p = subprocess.run([sys.executable, os.path.abspath(__file__), sub, str(i)], capture_output=True, text=True,
                               timeout=30, cwd=HERE, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
            r = json.loads(p.stdout.strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            r = {"ok": False, "kind": "?", "expr": name, "after": "", "detail": "hung (>30s)"}
        except Exception as e:  # noqa: BLE001
            r = {"ok": False, "kind": "?", "expr": name, "after": "",
                 "detail": "crashed: %s %s" % (type(e).__name__, (p.stderr or "")[-300:])}
        results.append(r)
    v = [r for r in results if r["kind"] == "valid"]
    n = [r for r in results if r["kind"] == "invalid"]
    print(json.dumps({
        "passed": sum(r["ok"] for r in results), "total": len(results),
        "valid_passed": sum(r["ok"] for r in v), "valid_total": len(v),
        "invalid_passed": sum(r["ok"] for r in n), "invalid_total": len(n),
        "failures": [{"expr": r["expr"], "after": r["after"], "detail": r["detail"]} for r in results if not r["ok"]],
    }, indent=1, ensure_ascii=False))


def selftest():
    sys.path.insert(0, HERE)
    import reference
    bad = 0
    for fn, args, want in cases():
        if args[0] == "BIG":
            args = (big_list(), args[1])
            t0 = time.perf_counter()
            got = reference.max_satisfying(*args)
            print("big list: %r in %.2fs" % (got, time.perf_counter() - t0))
            continue
        try:
            got = getattr(reference, fn)(*args)
        except ValueError:
            got = E
        if got != want or type(got) is not type(want):
            bad += 1
            print("MISMATCH %s: want %r, reference gives %r" % (show(fn, args), want, got))
    print("cases: %d, mismatches: %d" % (len(cases()), bad))


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 3:
        run_one(os.path.abspath(sys.argv[1]), int(sys.argv[2]))
    else:
        run_all(os.path.abspath(sys.argv[1]))
