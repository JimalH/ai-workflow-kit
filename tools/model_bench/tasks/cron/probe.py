"""Edge probes outside the hidden check: year 9999 (want ok), newline as separator (want ValueError),
5000-digit step (want ok), N/S step (want ok). Usage: python probe.py <submission_dir>; prints JSON."""
import json
import sys
from datetime import datetime as D

sys.path.insert(0, sys.argv[1])
import cronnext as c  # noqa: E402


def t(e, a):
    try:
        return "ok" if c.next_run(e, a) is not None else "None"
    except Exception as x:  # noqa: BLE001
        return type(x).__name__


def step():
    try:
        return "ok" if c.next_run("5/10 * * * *", D(2026, 3, 10, 0, 5)) == D(2026, 3, 10, 0, 15) else "wrong"
    except Exception as x:  # noqa: BLE001
        return type(x).__name__


print(json.dumps({"year9999": t("* * * * *", D(9999, 1, 1)), "newline_separator": t("0 0\n* * *", D(2026, 3, 10)),
                  "huge_step": t("0 0 1 1/" + "9" * 5000 + " *", D(2026, 3, 10)), "n_slash_s": step()}))
