# model_bench

A set of tasks from the user's own kinds of work, sorted by the ability they test, and a record of how each
model and way of working did on them. Every model gets the same task through the tools actually used (Claude
Code, Codex CLI, dsh, opencode); time, tokens, cost and a hidden acceptance check are measured, and judges from
the three big vendors score the work blind. When a new model comes out, it gets the same tasks. It feeds `MODEL_MAP.md` (AI rules Section 6). Run it every one to three months, or when a
model is taken into use or retired.

**Results by ability: [`results/SUMMARY.md`](results/SUMMARY.md).** Adding a task from a project:
[`ADD_TASK.md`](ADD_TASK.md).

What it can and cannot tell you: the tasks are small, so they separate models on cost, speed,
edge handling and test depth, not on raw strength. Use public leaderboards for the order of
strength and this test to check it holds in your own tools.

## Ability areas

`areas.json` holds the list; each area names the row of `MODEL_MAP.md` it informs. A task has one main area (`area` in
its `task.json`) and may touch others (`also`).

| Area | Tests | Tasks so far |
|---|---|---|
| `spec-code` | 按明确规格写代码 · new code from an exact spec | `cron`, `semrange` (the two samples) |
| `hard-code` | 高难度、出错代价大的代码 · many interacting rules, state, speed limits | `sheet` |
| `open-build` | 需求没写全，要自己拿主意的开发 · a build with decisions left open | none |
| `existing-code` | 在已有项目里改功能、修 bug · a change inside an existing project | none |
| `review` | 审查代码或文稿 · finding known problems | results only: reviews of four `sheet` drafts, made with `run_matrix.py`; not yet a task folder |
| `data-analysis` | 数据分析、科研计算 | none |
| `ui` | 界面、网页、图表 | none |
| `writing` | 报告、论文、文档写作 | none |
| `design` | 方案设计、项目计划 | none |

The prompt is the same for every task: "Read TASK.md in the current directory and complete the task it describes."
What differs is in `TASK.md`.

## Files

| File | Purpose |
|---|---|
| `tasks/<task>/TASK.md` | The task every model gets. `cron`: next run time of a cron expression (small; did not separate models in 2026-11). `semrange`: version comparison and range matching with many exact rules |
| `tasks/<task>/input/` | Optional: files the model gets besides `TASK.md` (existing code, data, a draft to review) |
| `tasks/<task>/hidden/` | `hidden_check.py` (the hidden cases) and `reference.py`; `semrange` also has `--selftest`, which checks the reference against the hand-written answers. For work that is not code with tests: `CRITERIA.md`, what the judges look at |
| `tasks/<task>/task.json`, `probe.py` | Title, area, source, the deliverable file names, the line describing the hidden check, and edge probes reported to the reviewers |
| `run_one.ps1` | One run: one task, tool, model and effort, in its own folder |
| `run_flow.py`, `run_matrix.py` | Review rounds: a draft alone, self-reviewed or cross-reviewed; every model reviewing every model's draft, blind. Usage at the top of each file |
| `opencode.json` | For `-Tool opencode`: what a run may do, and the `low`/`high`/`max` levels of the `newapi` models. The provider and its key live in the user's own opencode setup. `-Model` is `newapi/<id>` |
| `agy-settings.json` | Permissions for a Gemini run through the Antigravity CLI (`agy`); the command is in `MODEL_MAP.md`. `run_one.ps1` and `collect.py` do not know `agy` yet |
| `collect.py` | Table of time, tokens, cost, hidden check, probes, own tests; `--judge` builds the blind package |
| `JUDGE.md` | The reviewers' brief (the parts in braces are filled in by `collect.py`) |
| `CRITERIA_CODE.md` | What the judges look at in code with tests; filled into `JUDGE.md` unless the task has its own `CRITERIA.md` |
| `tasks/_template/`, `check_tasks.py` | Start of a new task; the check it must pass before use |
| `score.py` | Combines the judges into one quality score and adds the runs to the records |
| `results/records.csv` | Every run: batch, task, area, model, effort, tool, way of working, check, time, tokens, cost, quality, each judge's score |
| `summary.py`, `results/SUMMARY.md` | The records as tables by area; generated |
| `results/<date>*.md` | One dated write-up per test: conditions, findings, limits |
| `work/` | Run folders and logs; not committed |

## Steps

Windows, PowerShell 7. The Coordinator sets up one conda env for every run (AI rules
Section 2); the task needs only the standard library.

```bash
conda create -n model-bench python=3.13 -y
```

1. Start the runs, in parallel or one after another. One line per configuration; `-Effort`
   takes the tool's own level name (DeepSeek has no `medium`: `off`, `low`, `high`, `max`).
   `-Task` names a folder under `tasks/` (default `cron`); use one round per task. To test a way of working rather
   than a model, change `-Prompt` and name it with `-Way "plan first"`; `run_flow.py` and `run_matrix.py` test review and fix.

```bash
pwsh -File run_one.ps1 -Name codex-terra -Tool codex -Model gpt-6.1-terra -Effort medium -Task semrange -Round 2027-02-semrange
```

2. Collect the measurements and build the blind package.

```bash
conda run -n model-bench python collect.py 2027-02-semrange --judge
```

   It must print `identity words in the blind package: 0`. If not, remove what it lists
   from `work/<round>/judge` before judging.

   Scores from two judgings do not compare. So when a new model is added to a task, copy the `runs` and `logs`
   of the earlier submissions into the new round, and have all of them judged afresh together.

3. Give `judge-a`, `judge-b` and `judge-c` of `work/<round>` to one judge from each of the three big vendors
   (now `gpt-6.3-astra`, Claude Fable 5.2 and Gemini 4 Neon, all at `high`), each with the prompt "Read JUDGE.md in the current directory and do what
   it says." The reviewer must not see `work/<round>/runs` or `logs`: the names there are
   the models. Example for Codex, started inside `judge-a`:

```bash
codex exec -m gpt-6.3-astra -c model_reasoning_effort=high -c approval_policy=never -s workspace-write --skip-git-repo-check -o ../verdicts/gpt-6.3-astra.md "Read JUDGE.md in the current directory and do what it says."
```

   Create `work/<round>/verdicts` first, and save each judge's final message there as `<model id>.md`; further
   rounds of the same judge as `<model id>__2.md`. Judges of other vendors may be added for reference.

4. Check the judges' findings yourself before using them (a probe that reproduces each claimed bug). Then combine
   the scores, add them to the records and rewrite the summary:

```bash
conda run -n model-bench python score.py 2027-02-semrange --record
```

```bash
conda run -n model-bench python summary.py
```

   A judge's score for its own vendor's models does not count, and the judges are combined by the order and gaps
   they give, not by raw averages (`score.py`). Where the judges share too few submissions, there is no
   combined score, only the raw ones.

5. Write `results/<date>.md` (conditions, findings, limits) and update `MODEL_MAP.md`.

## Private tasks and answers

This repository is public. A task that shows anything of a private project (code, data, names, how it works) never
goes here, nor do its results. It goes in a private folder with the same layout (`tasks/`, `results/`), named in
the environment variable `MODEL_BENCH_PRIVATE`; every script then reads both and writes the task's records there.
`run_one.ps1` refuses to send a task marked `private` through a relay.

A public task and its hidden answers can end up in the training data of later models, which would lift their scores.
So a task meant to serve for years is better kept private even when nothing in it is secret.

`work/` is not committed, and the earlier submissions in it are needed for every later judging: keep a copy.

## Notes

- Prices in `collect.py` (`PRICES`) are list prices per 1M tokens; keep them in step with
  `MODEL_MAP.md`. Claude's cost is the figure the CLI reports.
- Every run loads the user's global instruction file, so it also shows which models follow
  the standing rules.
- A reviewer tends to score its own vendor's work higher; read the two verdicts side by side.
- Claude Code has no sandbox on Windows; `run_one.ps1` allows it only file tools and
  `python`. Codex and dsh run in `workspace-write`.
- opencode has no sandbox either; `opencode.json` limits file tools to the run folder and the shell
  to `python` and read-only commands. A relay can break off a run (an `error` event in the `.out`
  file, exit code 1): repeat it, it says nothing about the model.
