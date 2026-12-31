"""Check every task before it is used: fields, area, and that the reference passes the hidden check.

  python check_tasks.py            every task in the kit and in MODEL_BENCH_PRIVATE
  python check_tasks.py cron       named tasks only
"""
import json
import os
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import collect

NEED = ["title_zh", "area", "also", "source", "added", "private", "impl", "tests", "hidden_desc", "probe"]


def check(name, areas):
    bad = []
    d = collect.task_dir(name)
    try:
        cfg = collect.task_cfg(name)
    except ValueError as e:
        return ["task.json: %s" % e]
    bad += ["task.json: no '%s'" % k for k in NEED if k not in cfg]
    bad += ["unknown area '%s'" % a for a in [cfg.get("area"), *cfg.get("also", [])] if a not in areas]
    if cfg.get("private") and os.path.dirname(os.path.dirname(d)) == collect.KIT:
        bad.append("marked private but lies in the public kit")
    for f, mark in (("TASK.md", "<short name>"), ("task.json", '"<'), ("task.json", "YYYY-MM-DD"),
                    ("hidden/CRITERIA.md", "<Only for tasks")):
        p = os.path.join(d, f)
        if not os.path.exists(p):
            if not f.startswith("hidden/"):  # which of the hidden files a task needs is checked below
                bad.append(f + " missing")
        elif mark in collect.read(p):
            bad.append(f + ": template text left in")
    hid = os.path.join(d, "hidden")
    has_check = os.path.exists(os.path.join(hid, "hidden_check.py"))
    if not has_check and not os.path.exists(os.path.join(hid, "CRITERIA.md")):
        bad.append("needs hidden/hidden_check.py or hidden/CRITERIA.md")
    if has_check and not bad:
        ref = os.path.join(hid, "reference" + os.path.splitext(cfg["impl"])[1])
        if not os.path.exists(ref):
            return bad + ["no %s to prove the hidden check" % os.path.basename(ref)]
        with tempfile.TemporaryDirectory() as tmp:
            collect.lay_out(name, tmp)
            r = collect.hidden(tmp, cfg)  # nothing delivered yet
            if r.get("total") and r["passed"] == r["total"]:
                bad.append("the hidden check passes with nothing delivered")
            shutil.copy(ref, os.path.join(tmp, cfg["impl"]))
            r = collect.hidden(tmp, cfg)
            if not r.get("total") or r["passed"] != r["total"]:
                bad.append("the reference passes %s of %s: %s" % (
                    r["passed"], r["total"], json.dumps(r.get("failures") or r.get("error"), ensure_ascii=False)[:300]))
            else:
                print("     %s: reference passes %s of %s" % (name, r["passed"], r["total"]))
    return bad


def main():
    with open(os.path.join(collect.KIT, "areas.json"), encoding="utf-8") as f:
        areas = json.load(f)
    names = sys.argv[1:]
    if not names:
        for root in filter(None, (collect.KIT, collect.private_dir())):
            d = os.path.join(root, "tasks")
            names += sorted(t for t in os.listdir(d) if not t.startswith("_")) if os.path.isdir(d) else []
    failed = 0
    with ThreadPoolExecutor(3) as ex:
        found = list(ex.map(lambda n: check(n, areas), names))
    for n, bad in zip(names, found):
        failed += bool(bad)
        print("%-4s %s" % ("BAD" if bad else "ok", n), *("\n       " + b for b in bad))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
