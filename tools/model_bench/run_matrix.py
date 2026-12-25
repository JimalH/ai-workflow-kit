"""Who can review whom: every model reviews every model's draft, then the author model fixes its draft.

  python run_matrix.py <round> --task sheet --tmp E:/Temp/xr [--reps 2] [--draft astra=<folder>|<meta.json>]

Differences from run_flow.py: any number of models (MODELS), each review is run --reps times (the fix uses
the first), and every stage works in a folder with a neutral name outside the repository (--tmp), so a
reviewer cannot tell the author from the path or find the hidden check. A finished stage is kept and not
run again, so a broken-off round can be started again with the same command. A model whose draft fails is
left out; starting the round again adds it.
Results land in work/<round>: runs and logs for collect.py, reviews/<author>-by-<reviewer>-<rep>.md.
"""
import argparse
import json
import os
import random
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import collect
from run_flow import CLAUDE_TOOLS, CODEX_NO_MEMORY, FIX_PROMPT, KIT, REVIEW_PROMPT, TASK_PROMPT, env

MODELS = {"astra": ("codex", "gpt-6.3-astra"), "opus": ("claude", "claude-opus-5-6"),
          "deepseek": ("dsh", "deepseek-flash")}


def command(who, effort, prompt, patches):
    tool, model = MODELS[who]
    if tool == "claude":
        return ["claude", "-p", prompt, "--model", model, "--effort", effort, "--output-format", "json",
                "--permission-mode", "acceptEdits", "--allowedTools", *CLAUDE_TOOLS]
    if tool == "codex":
        return ["codex", "exec", "--json", "-m", model, "-s", "workspace-write", "-c", "approval_policy=never",
                "-c", "model_reasoning_effort=" + effort, *CODEX_NO_MEMORY, "--skip-git-repo-check", prompt]
    patch = os.path.join(patches, "%s-%s.yml" % (model, effort))
    with open(patch, "w", encoding="utf-8") as f:
        f.write("- id: agent-default-model\n  config:\n    provider: deepseek-official\n    model: %s\n"
                "    reasoningEffort: %s\n" % (model, effort))
    return ["dsh", "headless", "--patch", patch, "--json", "--approval-policy", "never", prompt]


def stage_env(who):
    """DEEPSEEK_API_KEY, when set for the round, reaches only the tool that needs it."""
    e = env()
    if MODELS[who][0] != "dsh":
        e.pop("DEEPSEEK_API_KEY", None)
    return e


def stage(name, who, effort, prompt, cwd, stages, patches):
    """One model call; its record and raw output go to work/<round>/stages/<name>.*"""
    rec = os.path.join(stages, name + ".json")
    if os.path.exists(rec):
        with open(rec, encoding="utf-8") as f:
            return json.load(f)
    out = os.path.join(stages, name + ".out")
    start, t0 = datetime.now().astimezone(), time.perf_counter()
    with open(out, "w", encoding="utf-8") as o, open(os.path.join(stages, name + ".err"), "w", encoding="utf-8") as er:
        p = subprocess.run(command(who, effort, prompt, patches), cwd=cwd, stdout=o, stderr=er,
                           stdin=subprocess.DEVNULL, env=stage_env(who), shell=(os.name == "nt"))
    tool, model = MODELS[who]
    r = {"tool": tool, "model": model, "effort": effort, "out": out, "start": start.isoformat(),
         "seconds": round(time.perf_counter() - t0, 1), "exit": p.returncode}
    final = collect.tokens_file(out, tool, model, r["start"])["final"]
    ok = p.returncode == 0 and final.strip() and not final.startswith("(could not read")
    print("%s %-34s exit=%s %6.1fs%s" % (datetime.now().strftime("%H:%M:%S"), name, p.returncode, r["seconds"],
                                         "" if ok else "  FAILED"), flush=True)
    if not ok:
        raise RuntimeError(name + " failed; see " + out)
    with open(rec, "w", encoding="utf-8") as f:
        json.dump(r, f, indent=1)
    return r


def final_text(r):
    return collect.tokens_file(r["out"], r["tool"], r["model"], r["start"])["final"]


def copy(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "_review", "REVIEW.md", "REVIEW_BRIEF.md"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--task", required=True)
    ap.add_argument("--tmp", required=True, help="folder outside the repository for the working copies")
    ap.add_argument("--effort", default="high")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--draft", action="append", default=[], help="reuse a draft: <model>=<folder>|<its solo meta.json>")
    a = ap.parse_args()
    base = os.path.join(KIT, "work", a.round)
    runs, logs, stages, reviews, patches, drafts = (os.path.join(base, x) for x in (
        "runs", "logs", "stages", "reviews", "patches", "drafts"))
    for d in (runs, logs, stages, reviews, patches, drafts, a.tmp):
        os.makedirs(d, exist_ok=True)
    keys = random.Random(a.round)
    folder = {}

    def tmp(name):  # a neutral folder name, the same on every start of the round
        return os.path.join(a.tmp, folder[name])
    names = ["draft-" + w for w in MODELS]
    names += ["review-%s-by-%s-%d" % (w, r, n) for w in MODELS for r in MODELS for n in range(1, a.reps + 1)]
    names += ["fix-%s-by-%s" % (w, r) for w in MODELS for r in MODELS]
    codes = keys.sample(range(100, 1000), len(names))
    folder.update({n: "w%d" % c for n, c in zip(names, codes)})

    reuse = dict(x.split("=", 1) for x in a.draft)
    draft_rec = {}

    def draft(who):
        dst = os.path.join(drafts, who)
        if who in reuse:
            src, meta = reuse[who].split("|")
            copy(src, dst)
            with open(meta, encoding="utf-8") as f:
                rec = json.load(f)["stages"][0]
            rec["out"] = os.path.join(os.path.dirname(os.path.abspath(src)), os.path.basename(rec["out"].replace("\\", "/")))
        else:
            d = tmp("draft-" + who)
            os.makedirs(d, exist_ok=True)
            shutil.copy(os.path.join(KIT, "tasks", a.task, "TASK.md"), d)
            rec = stage("draft-" + who, who, a.effort, TASK_PROMPT, d, stages, patches)
            if not os.path.isdir(dst):
                copy(d, dst)
        draft_rec[who] = rec

    def review(job):
        who, by, n = job
        name = "review-%s-by-%s-%d" % (who, by, n)
        if not os.path.exists(os.path.join(stages, name + ".json")):
            copy(os.path.join(drafts, who), tmp(name))
            shutil.copy(os.path.join(KIT, "REVIEW_BRIEF.md"), tmp(name))
        rec = stage(name, by, a.effort, REVIEW_PROMPT, tmp(name), stages, patches)
        with open(os.path.join(reviews, "%s-by-%s-%d.md" % job), "w", encoding="utf-8") as f:
            f.write(final_text(rec))
        return rec

    def fix(job):
        who, by, rv = job
        name, arm = "fix-%s-by-%s" % (who, by), "%s-by-%s" % (who, by)
        if not os.path.exists(os.path.join(stages, name + ".json")):
            copy(os.path.join(drafts, who), tmp(name))
            with open(os.path.join(tmp(name), "REVIEW.md"), "w", encoding="utf-8") as f:
                f.write(final_text(rv))
        rec = stage(name, who, a.effort, FIX_PROMPT, tmp(name), stages, patches)
        copy(tmp(name), os.path.join(runs, arm))
        write_meta(logs, arm, a, who, by, [draft_rec[who], rv, rec])

    with ThreadPoolExecutor(a.jobs) as ex:
        started = {w: ex.submit(draft, w) for w in MODELS}
        failed = {w: f.exception() for w, f in started.items() if f.exception()}
        for w, e in failed.items():  # e.g. no credit or no login: the round goes on without that model
            print("LEFT OUT", w, "-", e, flush=True)
        models = [w for w in MODELS if w not in failed]
        for who in models:
            copy(os.path.join(drafts, who), os.path.join(runs, who + "-solo"))
            write_meta(logs, who + "-solo", a, who, "none", [draft_rec[who]])
        jobs = [(w, r, n) for n in range(1, a.reps + 1) for w in models for r in models]
        futures = {j: ex.submit(review, j) for j in jobs}
        fixes = [ex.submit(lambda w=w, r=r: fix((w, r, futures[(w, r, 1)].result()))) for w in models for r in models]
        errors = [f.exception() for f in [*futures.values(), *fixes] if f.exception()]
    for e in errors:
        print("ERROR", e)
    print("done, %d errors" % len(errors))


def write_meta(logs, name, a, who, by, recs):
    tool, model = MODELS[who]
    with open(os.path.join(logs, name + ".meta.json"), "w", encoding="utf-8") as f:
        json.dump({"name": name, "task": a.task, "tool": tool, "model": model, "effort": a.effort, "arm": by,
                   "exit": max(s["exit"] for s in recs), "start": recs[0]["start"],
                   "seconds": round(sum(s["seconds"] for s in recs), 1), "stages": recs}, f, indent=1)


if __name__ == "__main__":
    main()
