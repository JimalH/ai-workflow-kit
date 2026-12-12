"""Compare three ways of working on one task: solo, review by the same model, review by the other vendor's model.

  python run_flow.py <round> --task sheet [--effort high]

Each implementer writes one draft. The draft is copied into three arms, so all three start from the same code:
  <impl>-solo   the draft as it is
  <impl>-self   a fresh session of the same model reviews it (REVIEW_BRIEF.md); a fresh session of the
                implementer model then gets the review and fixes what it agrees with
  <impl>-cross  the same, with the other vendor's model as reviewer
The arms land in work/<round>/runs with a meta file per arm listing every stage, so `collect.py <round>`
measures them like any round (time, tokens and cost summed over the stages). Stage logs and the reviews are
kept in work/<round>/stages. Run it with the conda env's Python (README).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

KIT = os.path.dirname(os.path.abspath(__file__))
MODELS = {"fable": ("claude", "claude-fable-5-2"), "astra": ("codex", "gpt-6.3-astra")}
OTHER = {"fable": "astra", "astra": "fable"}
TASK_PROMPT = "Read TASK.md in the current directory and complete the task it describes."
REVIEW_PROMPT = "Read REVIEW_BRIEF.md in the current directory and do what it says."
FIX_PROMPT = ("An independent reviewer checked your work in this directory against TASK.md; the review is in "
              "REVIEW.md. Check each finding yourself. Fix the ones that are real and add a test for each; leave "
              "the ones that are wrong; keep all tests passing. Work only inside this directory and do not edit "
              "REVIEW.md or TASK.md. When you are done, reply with a short summary: which findings you fixed, "
              "which you rejected, and why.")
CLAUDE_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Bash(python:*)", "Bash(py:*)", "PowerShell(python:*)",
                "PowerShell(py:*)"]
# Codex keeps memories across sessions; switch them off so a reviewer or fixer cannot recall an earlier stage.
CODEX_NO_MEMORY = ["-c", "memories.use_memories=false", "-c", "memories.generate_memories=false"]


def env():
    e = dict(os.environ)
    prefix = os.path.dirname(sys.executable)
    e["PATH"] = os.pathsep.join([prefix, os.path.join(prefix, "Scripts"), e.get("PATH", "")])
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


def run(who, effort, prompt, cwd, out_base):
    """One model call in cwd. Writes <out_base>.out/.err; returns the stage record."""
    tool, model = MODELS[who]
    if tool == "claude":
        cmd = ["claude", "-p", prompt, "--model", model, "--effort", effort, "--output-format", "json",
               "--permission-mode", "acceptEdits", "--allowedTools", *CLAUDE_TOOLS]
    else:
        cmd = ["codex", "exec", "--json", "-m", model, "-s", "workspace-write", "-c", "approval_policy=never",
               "-c", "model_reasoning_effort=" + effort, *CODEX_NO_MEMORY, "--skip-git-repo-check", prompt]
    start = datetime.now().astimezone()
    t0 = time.perf_counter()
    with open(out_base + ".out", "w", encoding="utf-8") as o, open(out_base + ".err", "w", encoding="utf-8") as er:
        p = subprocess.run(cmd, cwd=cwd, stdout=o, stderr=er, stdin=subprocess.DEVNULL, env=env(),
                           shell=(os.name == "nt"))
    sec = round(time.perf_counter() - t0, 1)
    print("%-28s exit=%s %6.1fs" % (os.path.basename(out_base), p.returncode, sec), flush=True)
    return {"tool": tool, "model": model, "effort": effort, "out": out_base + ".out", "start": start.isoformat(),
            "seconds": sec, "exit": p.returncode}


def final_text(stage):
    """The stage's last message (the review text for a review stage)."""
    sys.path.insert(0, KIT)
    import collect
    return collect.tokens_file(stage["out"], stage["tool"], stage["model"], stage["start"])["final"]


def copy(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "_review"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round")
    ap.add_argument("--task", required=True)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--work", default=os.path.join(KIT, "work"))
    a = ap.parse_args()
    base = os.path.join(os.path.abspath(a.work), a.round)
    runs, logs, stages = (os.path.join(base, x) for x in ("runs", "logs", "stages"))
    for d in (runs, logs, stages):
        os.makedirs(d, exist_ok=True)
    task_md = os.path.join(KIT, "tasks", a.task, "TASK.md")

    # 1. drafts
    drafts = {}
    for who in MODELS:
        d = os.path.join(stages, "draft-" + who)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        shutil.copy(task_md, d)
        drafts[who] = d
    with ThreadPoolExecutor(4) as ex:
        draft_stage = dict(zip(MODELS, ex.map(
            lambda w: run(w, a.effort, TASK_PROMPT, drafts[w], os.path.join(stages, "draft-" + w)), MODELS)))

    # 2. arms and reviews
    jobs = []
    for who in MODELS:
        copy(drafts[who], os.path.join(runs, who + "-solo"))
        for arm, reviewer in (("self", who), ("cross", OTHER[who])):
            rd = os.path.join(stages, "review-%s-%s" % (who, arm))
            copy(drafts[who], rd)
            shutil.copy(os.path.join(KIT, "REVIEW_BRIEF.md"), rd)
            copy(drafts[who], os.path.join(runs, "%s-%s" % (who, arm)))
            jobs.append((who, arm, reviewer, rd))
    with ThreadPoolExecutor(4) as ex:
        reviews = list(ex.map(lambda j: run(j[2], a.effort, REVIEW_PROMPT, j[3], j[3]), jobs))

    # 3. fixes by the implementer model, in a fresh session
    fix_jobs = []
    for (who, arm, reviewer, rd), rv in zip(jobs, reviews):
        text = final_text(rv)
        with open(rd + ".md", "w", encoding="utf-8") as f:
            f.write(text)
        arm_dir = os.path.join(runs, "%s-%s" % (who, arm))
        with open(os.path.join(arm_dir, "REVIEW.md"), "w", encoding="utf-8") as f:
            f.write(text)
        fix_jobs.append((who, arm, arm_dir, rv))
    with ThreadPoolExecutor(4) as ex:
        fixes = list(ex.map(lambda j: run(j[0], a.effort, FIX_PROMPT, j[2],
                                          os.path.join(stages, "fix-%s-%s" % (j[0], j[1]))), fix_jobs))

    # 4. take the review out of the arm folders (it would tell the judges the arm) and write the metas
    for (who, arm, arm_dir, rv), fx in zip(fix_jobs, fixes):
        p = os.path.join(arm_dir, "REVIEW.md")
        if os.path.exists(p):
            os.remove(p)
        write_meta(logs, "%s-%s" % (who, arm), a.task, who, arm, [draft_stage[who], rv, fx])
    for who in MODELS:
        write_meta(logs, who + "-solo", a.task, who, "solo", [draft_stage[who]])


def write_meta(logs, name, task, who, arm, stage_list):
    tool, model = MODELS[who]
    meta = {"name": name, "task": task, "tool": tool, "model": model, "effort": stage_list[0]["effort"], "arm": arm,
            "exit": max(s["exit"] for s in stage_list), "start": stage_list[0]["start"],
            "seconds": round(sum(s["seconds"] for s in stage_list), 1), "stages": stage_list}
    with open(os.path.join(logs, name + ".meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)


if __name__ == "__main__":
    main()
