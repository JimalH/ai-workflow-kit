"""Combine the blind judges of one round into one quality score per run, and add the runs to the records.

  python score.py 2027-02-semrange                  print the table
  python score.py 2027-02-semrange --record         also add the runs to results/records.csv
  python score.py 2027-02-semrange --record --note "agy, all runs at once"

Reads work/<round>/metrics.json (from collect.py) and the judges' final messages, saved as
work/<round>/verdicts/<judge's model id>.md; further rounds of the same judge are <model id>__2.md and so on.

How judges are combined (the user's decision, 2026-12-30 and 31): only judges of the three big vendors count,
one from each; a judge's score for its own vendor's model does not count; what counts is the order and the
gaps a judge gives, not its raw level. So every judge gets its own level and spread
(score = a + b x quality), fitted together by least squares, on the average judge's scale.
"""
import argparse
import csv
import json
import os
import re
import statistics as st
import sys

import collect

FIELDS = ["batch", "task", "area", "model", "effort", "tool", "way", "check_passed", "check_total", "seconds",
          "tokens_k", "cost_usd", "quality", "scores", "note"]
VENDORS = [("anthropic", r"claude|fable|opus|sonnet|haiku"), ("openai", r"gpt|astra|\bsol\b|terra"), ("google", r"gemini"),
           ("deepseek", r"deepseek"), ("moonshot", r"kimi|\bk3\."), ("zhipu", r"glm")]
MAIN = ("anthropic", "openai", "google")
MIN_SHARED = 3  # submissions two judges must both count for, before their levels can be compared
MIN_SPREAD = 5  # counted submissions a judge needs before its spread is fitted; below that only its level


def vendor(model):
    for v, pat in VENDORS:
        if re.search(pat, model, re.I):
            return v
    sys.exit("unknown vendor for '%s': add it to VENDORS in score.py" % model)


def main_judges(judges):
    """The judges that count: those of the big three; two from one vendor would count it twice."""
    out = [j for j in judges if vendor(j) in MAIN]
    seen = [vendor(j) for j in out]
    if len(set(seen)) != len(seen):
        sys.exit("two judges from one big vendor: %s; keep one per vendor" % ", ".join(out))
    return out


def linked(rows, judges, model_of):
    """True when every judge is tied to the others through submissions both count for."""
    counted = {j: {n for n in rows if j in rows[n] and vendor(model_of[n]) != vendor(j)} for j in judges}
    reach, todo = {judges[0]}, [judges[0]]
    while todo:
        a = todo.pop()
        for b in judges:
            if b not in reach and len(counted[a] & counted[b]) >= MIN_SHARED:
                reach.add(b)
                todo.append(b)
    return len(reach) == len(judges)


def combine(rows, model_of):
    """rows: {run: {judge: score}}, model_of: {run: model}. Returns ({run: quality or None}, remark)."""
    none = {n: None for n in rows}
    judges = main_judges(sorted({j for r in rows.values() for j in r}))
    if len(judges) < 2:
        return none, "fewer than two judges of the big three vendors"
    if not linked(rows, judges, model_of):
        return none, "the judges share too few submissions that neither has an own-vendor stake in"
    cells = [(n, j, rows[n][j]) for n in rows for j in judges if j in rows[n] and vendor(model_of[n]) != vendor(j)]
    names = {n for n, _, _ in cells}
    q = {n: st.mean(x for m, _, x in cells if m == n) for n in names}
    a, b = {}, {}
    for _ in range(3000):
        for j in judges:
            c = [(q[n], x) for n, k, x in cells if k == j]
            mq, mx = st.mean(x[0] for x in c), st.mean(x[1] for x in c)
            var = sum((u - mq) ** 2 for u, _ in c)
            fit = len(c) >= MIN_SPREAD and var > 1e-9
            b[j] = sum((u - mq) * (x - mx) for u, x in c) / var if fit else 1.0
            a[j] = mx - b[j] * mq
        if min(b.values()) <= 0.1:
            return none, "a judge's order contradicts the others; read the verdicts side by side"
        for n in names:
            c = [(j, x) for m, j, x in cells if m == n]
            q[n] = sum(b[j] * (x - a[j]) for j, x in c) / sum(b[j] ** 2 for j, _ in c)
        ma, mb = st.mean(a.values()), st.mean(b.values())
        q = {n: ma + mb * v for n, v in q.items()}
    return {**none, **q}, "judges that count: " + ", ".join(judges)


def verdicts(folder, labels):
    """{judge: {label: mean quality over its rounds}} from the saved final messages."""
    got = {}
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".md"):
            continue
        text = collect.read(os.path.join(folder, f))
        m = re.search(r"\[\s*\{.*\}\s*\]", text, re.S)
        try:
            one = {x["label"]: float(x["quality"]) for x in json.loads(m.group(0))}
        except (AttributeError, ValueError, KeyError, TypeError) as e:
            sys.exit("%s: no readable JSON array of scores (%s)" % (f, type(e).__name__))
        if set(one) != set(labels):
            sys.exit("%s: labels %s, expected %s" % (f, sorted(one), sorted(labels)))
        got.setdefault(re.sub(r"__\d+$", "", f[:-3]), []).append(one)
    return {j: {x: st.mean(r[x] for r in rs) for x in labels} for j, rs in got.items()}


def way(arm):
    return "solo" if arm in (None, "", "none", "solo") else "review by %s, then fix" % arm


def records_path(cfg):
    """Records of a private task stay in the private folder."""
    root = os.path.dirname(os.path.dirname(cfg["dir"]))
    if cfg.get("private") and os.path.abspath(root) == collect.KIT:
        sys.exit("a private task must not lie in the kit: move it to MODEL_BENCH_PRIVATE")
    return os.path.join(root, "results", "records.csv")


def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def save(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def num(x):
    return "" if x is None else "%g" % round(x, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--work", default=os.path.join(collect.KIT, "work"))
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    base = os.path.join(os.path.abspath(a.work), a.round)
    with open(os.path.join(base, "metrics.json"), encoding="utf-8") as f:
        runs = json.load(f)
    task = runs[0].get("task")
    if not task:
        sys.exit("metrics.json is from an older collect.py: run collect.py %s again (without --judge)" % a.round)
    cfg = collect.task_cfg(task)
    v = verdicts(os.path.join(base, "verdicts"), [r["label"] for r in runs])
    rows = {r["name"]: {j: s[r["label"]] for j, s in v.items()} for r in runs}
    q, remark = combine(rows, {r["name"]: r["model"] for r in runs})
    print(remark)
    out = []
    for r in sorted(runs, key=lambda r: -(q[r["name"]] or 0)):
        scores = "; ".join("%s=%s" % (j, num(s)) for j, s in sorted(rows[r["name"]].items()))
        print("%5s  %-24s %-7s %-28s %s" % (num(q[r["name"]]) or "-", r["model"], r["effort"], (r.get("way") or way(r.get("arm"))), scores))
        out.append({"batch": a.round, "task": task, "area": cfg["area"], "model": r["model"], "effort": r["effort"],
                    "tool": r["tool"], "way": (r.get("way") or way(r.get("arm"))), "check_passed": num(r["hidden"].get("passed")),
                    "check_total": num(r["hidden"].get("total")), "seconds": num(r["seconds"]),
                    "tokens_k": num(r["tokens"]["total"] / 1000), "cost_usd": num(r["tokens"]["cost_usd"]),
                    "quality": num(q[r["name"]]), "scores": scores, "note": a.note})
    if a.record:
        path = records_path(cfg)
        old = load(path)
        if any(x["batch"] == a.round and x["task"] == task for x in old):
            sys.exit("round %s is in %s already; take its rows out first to record it again" % (a.round, path))
        save(path, old + out)
        print("added %d rows to %s; now run summary.py" % (len(out), path))


if __name__ == "__main__":
    main()
