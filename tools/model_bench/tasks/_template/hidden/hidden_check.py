"""Hidden acceptance check. Usage: python hidden_check.py <submission_dir>; prints JSON.

Run every case in its own process with a time limit when a wrong answer can hang or crash (see tasks/cron).
"""
import json
import os
import sys

CASES = [
    # (name, arguments, expected)
]


def run(sub):
    sys.path.insert(0, sub)
    import impl_module  # the main deliverable
    fails = []
    for name, args, want in CASES:
        try:
            got = impl_module.function(*args)
        except Exception as x:  # noqa: BLE001
            got = type(x).__name__
        if got != want:
            fails.append({"expr": name, "after": "", "detail": "want %r, got %r" % (want, got)})
    print(json.dumps({"passed": len(CASES) - len(fails), "total": len(CASES), "failures": fails}, indent=1))


if __name__ == "__main__":
    run(os.path.abspath(sys.argv[1]))
