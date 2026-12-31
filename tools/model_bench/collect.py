"""Collect time, tokens, cost and test results for one round; optionally build the blind judging package.

  python collect.py round1                 print the table, write work/round1/metrics.json
  python collect.py round1 --judge         also write work/round1/judge and a copy per judge: judge-a, -b, -c
  python collect.py round1 --work D:/x     use another work folder

Run it with the same Python (conda env) the runs used.
"""
import argparse
import filecmp
import json
import os
import random
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

KIT = os.path.dirname(os.path.abspath(__file__))
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

# USD per 1M tokens: (uncached input, cached input, output). Keep in step with MODEL_MAP.md.
# DeepSeek figures are off-peak; peak (Mon-Fri 01:00-04:00 and 06:00-10:00 UTC) is double.
PRICES = {
    "gpt-6.1-sol": (2.00, 0.10, 10.00),
    "gpt-6.1-terra": (1.00, 0.05, 5.00),
    "gpt-6.2-astra": (8.00, 0.40, 40.00),
    "gpt-6.3-astra": (8.00, 0.40, 40.00),
    "deepseek-flash": (0.15, 0.003, 0.60),
    "deepseek-v4-pro": (0.66, 0.022, 1.98),
    # Through opencode; the vendor's own list price, not what the relay charges.
    "newapi/deepseek-v4.1-flash": (0.15, 0.003, 0.60),
    "newapi/glm-5.3": (1.40, 0.26, 4.40),
    "newapi/glm-5.3-flash": (0.15, 0.03, 0.50),
    "newapi/k3.1-pro": (2.00, 0.20, 10.00),  # third-party reports; no price yet for k3.2-flash
}
IDENT = re.compile(r"claude|codex|deepseek|gpt|fable|opus|anthropic|openai|\bdsh\b|sonnet|haiku|astra|\bluna\b|terra\b|\bsol\b"
                   r"|opencode|newapi|kimi|moonshot|\bk3\.\d|\bglm|zhipu|z\.ai|\bds41|\bk3[12](pro|flash)"
                   r"|gemini|antigravity|\bagy\b|\bneon\b|\bhelium\b|\bcarbon\b", re.I)


def private_dir():
    """Folder with the tasks and records that must not be published (MODEL_BENCH_PRIVATE), or None."""
    return os.environ.get("MODEL_BENCH_PRIVATE") or None


def task_dir(task):
    """Folder of a task: in the kit, else in the private folder."""
    roots = [os.path.join(r, "tasks") for r in (KIT, private_dir()) if r]
    for r in roots:
        if os.path.exists(os.path.join(r, task, "task.json")):
            return os.path.join(r, task)
    sys.exit("no task '%s' in %s" % (task, " or ".join(roots)))


def lay_out(task, dst):
    """Give a run folder what the model may see: TASK.md and the files of input/."""
    src = task_dir(task)
    os.makedirs(dst, exist_ok=True)
    if os.path.isdir(os.path.join(src, "input")):
        shutil.copytree(os.path.join(src, "input"), dst, dirs_exist_ok=True)
    shutil.copy(os.path.join(src, "TASK.md"), dst)


def task_cfg(task):
    d = task_dir(task)
    with open(os.path.join(d, "task.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    cfg.update(dir=d, name=task)
    return cfg


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def jsonl(path):
    out = []
    for line in read(path).splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def is_peak(start_iso):
    t = datetime.fromisoformat(re.sub(r"(\.\d{6})\d+", r"\1", start_iso)).astimezone(timezone.utc)
    return t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)


def tokens(logs, name, meta):
    """Token use of one run, summed over its stages when it has them (run_flow.py)."""
    stages = meta.get("stages") or [{"out": os.path.join(logs, name + ".out"), "tool": meta["tool"],
                                     "model": meta["model"], "start": meta["start"]}]
    parts = [tokens_file(s["out"], s["tool"], s["model"], s["start"]) for s in stages]
    t = dict(parts[-1])
    for k in ("input_uncached", "cache_read", "cache_write", "output", "total"):
        t[k] = sum(x[k] for x in parts)
    t["requests"] = sum(x["requests"] or 0 for x in parts)
    costs = [x["cost_usd"] for x in parts]
    t["cost_usd"] = round(sum(costs), 4) if None not in costs else None
    t["cost_source"] = "; ".join(sorted({x["cost_source"] for x in parts}))
    return t


def tokens_file(p, tool, model, start_iso):
    t = {"input_uncached": 0, "cache_read": 0, "cache_write": 0, "output": 0, "requests": None, "cost_usd": None,
         "cost_source": "", "final": ""}
    try:
        if tool == "claude":
            j = json.loads(read(p))
            u = j["usage"]
            t.update(input_uncached=u["input_tokens"], cache_read=u["cache_read_input_tokens"],
                     cache_write=u["cache_creation_input_tokens"], output=u["output_tokens"],
                     requests=j.get("num_turns"), cost_usd=round(j.get("total_cost_usd", 0), 4),
                     cost_source="reported by the CLI", final=j.get("result", ""))
        elif tool == "codex":
            ev = jsonl(p)
            for e in ev:
                if e.get("type") == "turn.completed":
                    u = e["usage"]
                    t["input_uncached"] += u["input_tokens"] - u.get("cached_input_tokens", 0)
                    t["cache_read"] += u.get("cached_input_tokens", 0)
                    t["cache_write"] += u.get("cache_write_input_tokens", 0)
                    t["output"] += u["output_tokens"]
            msgs = [e["item"]["text"] for e in ev
                    if e.get("type") == "item.completed" and e["item"].get("type") == "agent_message"]
            t["final"] = msgs[-1] if msgs else ""
            t["requests"] = sum(1 for e in ev if e.get("type") == "item.completed" and e["item"].get("type") != "error")
        elif tool == "opencode":
            ev = [e for e in jsonl(p) if e.get("part")]
            steps = [e["part"]["tokens"] for e in ev if e["type"] == "step_finish"]
            for u in steps:
                t["input_uncached"] += u["input"]
                t["cache_read"] += u["cache"]["read"]
                t["cache_write"] += u["cache"]["write"]
                t["output"] += u["output"] + u["reasoning"]
            t["requests"] = len(steps)
            msgs = [e["part"]["text"] for e in ev if e["type"] == "text"]
            t["final"] = msgs[-1] if msgs else ""
        else:
            ev = jsonl(p)
            n = 0
            for e in ev:
                if e.get("phase") == "step_end" and "usage" in e:
                    u = e["usage"]
                    n += 1
                    t["input_uncached"] += u["inputTokens"]
                    t["cache_read"] += u.get("cacheReadTokens", 0)
                    t["cache_write"] += u.get("cacheWriteTokens", 0)
                    t["output"] += u["outputTokens"]
            t["requests"] = n
            fin = [e for e in ev if e.get("type") == "final"]
            t["final"] = fin[-1].get("text", "") if fin else ""
    except (OSError, ValueError, KeyError) as e:
        t["final"] = "(could not read the tool output: %s)" % type(e).__name__
    t["total"] = t["input_uncached"] + t["cache_read"] + t["cache_write"] + t["output"]
    if model in PRICES:
        pi, pc, po = PRICES[model]
        mult = 2 if (tool == "dsh" and is_peak(start_iso)) else 1
        t["cost_usd"] = round(mult * (t["input_uncached"] * pi + t["cache_read"] * pc + t["output"] * po) / 1e6, 4)
        t["cost_source"] = "list price x tokens" + (" (peak)" if mult == 2 else (" (off-peak)" if tool == "dsh" else ""))
    return t


def own_tests(d, cfg):
    if not cfg.get("tests"):
        return {"status": "none asked", "ran": 0}
    try:
        p = subprocess.run([sys.executable, "-m", "unittest"], cwd=d, capture_output=True, text=True, timeout=180, env=ENV)
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    m = re.search(r"Ran (\d+) tests?", p.stderr or "")
    return {"status": "OK" if p.returncode == 0 else "FAILED", "ran": int(m.group(1)) if m else 0}


def hidden(d, cfg):
    if not os.path.exists(os.path.join(cfg["dir"], "hidden", "hidden_check.py")):
        return {"passed": None, "total": None}
    p = subprocess.run([sys.executable, os.path.join(cfg["dir"], "hidden", "hidden_check.py"), d],
                       capture_output=True, text=True, timeout=3000, env=ENV)
    try:
        return json.loads(p.stdout)
    except ValueError:
        return {"passed": 0, "total": None, "error": (p.stderr or p.stdout)[-400:]}


def probes(d, cfg):
    """Edge probes outside the hidden check: the task's probe.py, if it has one (see that file)."""
    if not cfg.get("probe"):
        return {}
    try:
        p = subprocess.run([sys.executable, os.path.join(cfg["dir"], cfg["probe"]), d],
                           capture_output=True, text=True, timeout=60, env=ENV)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as x:  # noqa: BLE001
        return {"error": type(x).__name__}


def files(d, cfg):
    """What the run created or changed; the task's own input files are left out while unchanged."""
    out = []
    given = os.path.join(cfg["dir"], "input")
    for root, dirs, fs in os.walk(d):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in fs:
            full = os.path.join(root, f)
            rel = os.path.relpath(full, d).replace("\\", "/")
            if rel == "TASK.md":
                continue
            src = os.path.join(given, rel)
            if os.path.exists(src) and filecmp.cmp(src, full, shallow=False):
                continue
            try:
                lines = len(read(full).splitlines())
            except OSError:
                lines = None
            out.append({"path": rel, "bytes": os.path.getsize(full), "lines": lines})
    return sorted(out, key=lambda x: x["path"])


def criteria(cfg):
    """What the judges look at: the task's hidden/CRITERIA.md, else the usual list for code with tests."""
    p = os.path.join(cfg["dir"], "hidden", "CRITERIA.md")
    return read(p if os.path.exists(p) else os.path.join(KIT, "CRITERIA_CODE.md")).strip()


def build_judge(base, runs, rows, cfg, no_final=False):
    J = os.path.join(base, "judge")
    for d in (J, J + "-a", J + "-b", J + "-c"):
        if os.path.isdir(d):
            shutil.rmtree(d)
    os.makedirs(J)
    shutil.copy(os.path.join(cfg["dir"], "TASK.md"), J)
    n, last = len(rows), rows[-1]["label"]
    md = ["# Measured results (blind labels)", "",
          "%d agents were each given `TASK.md` and the prompt \"Read TASK.md in the current directory and complete the task it describes.\"" % n,
          "Each worked alone in its own directory; the directories are `A` to `%s` here." % last,
          cfg["hidden_desc"],
          "Tokens are summed over every model request of the run (so repeated context counts each time).",
          "Cost is the list price of those tokens in US dollars.", "",
          "| Label | Wall time (s) | Tokens total | of which output | Cost (USD) | Hidden check | Own tests | Files created |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        dst = os.path.join(J, r["label"])
        shutil.copytree(os.path.join(runs, r["name"]), dst, ignore=shutil.ignore_patterns("__pycache__", ".conda*"))
        for root, _, fs in os.walk(dst):
            for f in fs:
                if f == "CHANGELOG.md":  # its "AI:" line names the tool
                    full = os.path.join(root, f)
                    txt = re.sub(r"(?m)^AI:.*$", "AI: <redacted>", read(full))
                    with open(full, "w", encoding="utf-8") as fh:
                        fh.write(txt)
        h, o, t = r["hidden"], r["own_tests"], r["tokens"]
        md.append("| %s | %s | %s | %s | %s | %s | %s (%s tests) | %s |" % (
            r["label"], r["seconds"], t["total"], t["output"], t["cost_usd"], "none" if h.get("total") is None and not h.get("error") else "%s/%s" % (h.get("passed"), h.get("total")),
            o.get("status"), o.get("ran", "?"), ", ".join(f["path"] for f in r["files"]) or "(none)"))
    md += ["", "## Hidden check failures", ""]
    for r in rows:
        fails = r["hidden"].get("failures") or []
        md.append("### %s: %d failed%s" % (r["label"], len(fails), (" - " + r["hidden"]["error"]) if r["hidden"].get("error") else ""))
        md += ["- `%s`%s: %s" % (f["expr"], (" after " + f["after"]) if f["after"] else "", f["detail"]) for f in fails] + [""]
    md += ["## Edge probes outside the hidden check", "", "See the task's probe script for what each probe expects.", ""]
    md += ["- %s: %s" % (r["label"], json.dumps(r["probes"], ensure_ascii=False)) for r in rows] + [""]
    md += ["## Final message of each agent", ""]
    if no_final:
        md += ["Withheld in this round: judge the work in the directories.", ""]
    for r in ([] if no_final else rows):
        md += ["### " + r["label"], "", "```", r["tokens"]["final"].strip()[:3000], "```", ""]
    text = "\n".join(md)
    for r in rows:  # an absolute path in a final message would name the agent
        full = os.path.join(runs, r["name"])
        for variant in (full, full.replace("\\", "/"), full.replace("\\", "\\\\")):
            text = re.sub(re.escape(variant), "./" + r["label"], text, flags=re.I)
        # the same run copied from another round, where its path was different
        text = re.sub(r"[A-Za-z]:[^`\"'\n]*?[\\/]+runs[\\/]+" + re.escape(r["name"]), lambda m, x=r["label"]: "./" + x, text)
    with open(os.path.join(J, "RESULTS.md"), "w", encoding="utf-8") as f:
        f.write(text)
    brief = read(os.path.join(KIT, "JUDGE.md")).replace("{N}", str(n)).replace("{LAST}", last)
    brief = brief.replace("{CRITERIA}", criteria(cfg))
    brief = brief.replace("{DELIVERABLES}", " and ".join("`%s`" % x for x in (cfg["impl"], cfg["tests"]) if x))
    with open(os.path.join(J, "JUDGE.md"), "w", encoding="utf-8") as f:
        f.write(brief)
    leaks = []
    for root, _, fs in os.walk(J):
        for f in fs:
            full = os.path.join(root, f)
            for i, line in enumerate(read(full).splitlines(), 1):
                if IDENT.search(line):
                    leaks.append("%s:%d: %s" % (os.path.relpath(full, J), i, line.strip()[:120]))
    print("identity words in the blind package: %d (must be 0 before judging)" % len(leaks))
    for x in leaks[:30]:
        print("   ", x)
    for d in (J + "-a", J + "-b", J + "-c"):
        shutil.copytree(J, d)
    print("blind packages, one per judge:", J + "-a, -b, -c")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--work", default=os.path.join(KIT, "work"))
    ap.add_argument("--judge", action="store_true")
    ap.add_argument("--no-final", action="store_true", help="leave the final messages out of the blind package")
    a = ap.parse_args()
    base = os.path.join(os.path.abspath(a.work), a.round)
    runs, logs = os.path.join(base, "runs"), os.path.join(base, "logs")
    names = sorted(f[:-len(".meta.json")] for f in os.listdir(logs) if f.endswith(".meta.json"))
    tasks = {json.loads(read(os.path.join(logs, n + ".meta.json"))).get("task", "cron") for n in names}
    if len(tasks) != 1:
        sys.exit("one task per round; this round has: %s" % ", ".join(sorted(tasks)))
    cfg = task_cfg(tasks.pop())
    order = names[:]
    random.Random(a.round).shuffle(order)  # blind labels: fixed for a round, unrelated to the names
    label = {n: chr(ord("A") + i) for i, n in enumerate(order)}
    rows = []
    if a.no_final:
        print("final messages withheld from the blind package")
    for name in sorted(names, key=lambda n: label[n]):
        d = os.path.join(runs, name)
        meta = json.loads(read(os.path.join(logs, name + ".meta.json")))
        row = {"label": label[name], "name": name, "task": cfg["name"], "tool": meta["tool"], "model": meta["model"],
               "effort": meta.get("effort") or "default", "exit": meta["exit"], "seconds": meta["seconds"],
               "arm": meta.get("arm"), "way": meta.get("way"), "tokens": tokens(logs, name, meta),
               "has_impl": os.path.exists(os.path.join(d, cfg["impl"])),
               "own_tests": own_tests(d, cfg), "files": files(d, cfg)}
        row["hidden"] = hidden(d, cfg) if row["has_impl"] else {"passed": 0, "total": None, "error": cfg["impl"] + " missing"}
        row["probes"] = probes(d, cfg) if row["has_impl"] else {}
        rows.append(row)
    with open(os.path.join(base, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=1, ensure_ascii=False)
    for r in rows:
        t, h = r["tokens"], r["hidden"]
        print("%s %-15s %-16s %-7s exit=%s %6.1fs tokens=%-8d out=%-6d cost=$%s [%s] hidden=%s/%s own=%s(%s) probes=%s" % (
            r["label"], r["name"], r["model"], r["effort"], r["exit"], r["seconds"], t["total"], t["output"],
            t["cost_usd"], t["cost_source"], h.get("passed"), h.get("total"),
            r["own_tests"].get("status"), r["own_tests"].get("ran"), "/".join(map(str, r["probes"].values()))))
        for f in (h.get("failures") or []):
            print("     FAIL %-24s %s: %s" % (f["expr"], f["after"], f["detail"]))
        print("     files:", ", ".join("%s(%s)" % (f["path"], f["lines"]) for f in r["files"]))
    if a.judge:
        build_judge(base, runs, rows, cfg, a.no_final)


if __name__ == "__main__":
    main()
