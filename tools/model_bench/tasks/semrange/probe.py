"""Edge probes outside the hidden check: newline as whitespace in a range (want ValueError),
non-breaking space (want ValueError), a 5000-digit major (want ok), non-string entries in
max_satisfying (anything but a crash is fine; reported for information). Usage: python probe.py <submission_dir>; prints JSON."""
import json
import sys

sys.path.insert(0, sys.argv[1])
import semrange as s  # noqa: E402


def t(f, *a):
    try:
        r = f(*a)
        return "ok:%r" % (r,) if not isinstance(r, str) else "ok"
    except Exception as x:  # noqa: BLE001
        return type(x).__name__


big = "9" * 5000
print(json.dumps({"newline_ws": t(s.satisfies, "1.2.3", ">=1.0.0\n<2.0.0"),
                  "nbsp_ws": t(s.satisfies, "1.2.3", ">=1.0.0\u00a0<2.0.0"),
                  "huge_major": t(s.satisfies, big + ".0.0", ">=" + big),
                  "non_string_entry": t(s.max_satisfying, ["1.0.0", None, 3], "*")}))
