# model_bench

A small, repeatable test that gives the same coding task to several models through the
tools actually used (Claude Code, Codex CLI, dsh, opencode), measures time, tokens, cost and a hidden
acceptance check, and has two reviewers from different vendors score the work blind. It
feeds `MODEL_MAP.md` (AI rules Section 6). Run it every one to three months, or when a
model is taken into use or retired.

What it can and cannot tell you: the task is small, so it separates models on cost, speed,
edge handling and test depth, not on raw strength. Use public leaderboards for the order of
strength and this test to check it holds in your own tools.

## Files

| File | Purpose |
|---|---|
| `tasks/<task>/TASK.md` | The task every model gets. `cron`: next run time of a cron expression (small; did not separate models in 2026-11). `semrange`: version comparison and range matching with many exact rules |
| `tasks/<task>/hidden/` | `hidden_check.py` (the hidden cases) and `reference.py`; `semrange` also has `--selftest`, which checks the reference against the hand-written answers |
| `tasks/<task>/task.json`, `probe.py` | The deliverable file names, the line describing the hidden check, and edge probes reported to the reviewers |
| `run_one.ps1` | One run: one task, tool, model and effort, in its own folder |
| `run_flow.py`, `run_matrix.py` | Review rounds: a draft alone, self-reviewed or cross-reviewed; every model reviewing every model's draft, blind. Usage at the top of each file |
| `opencode.json` | For `-Tool opencode`: what a run may do, and the `low`/`high`/`max` levels of the `newapi` models. The provider and its key live in the user's own opencode setup. `-Model` is `newapi/<id>` |
| `agy-settings.json` | Permissions for a Gemini run through the Antigravity CLI (`agy`); the command is in `MODEL_MAP.md`. `run_one.ps1` and `collect.py` do not know `agy` yet |
| `collect.py` | Table of time, tokens, cost, hidden check, probes, own tests; `--judge` builds the blind package |
| `JUDGE.md` | The reviewers' brief (`{N}`, `{LAST}`, `{IMPL}`, `{TESTS}` are filled in by `collect.py`) |
| `results/` | One dated summary per test |
| `work/` | Run folders and logs; not committed |

## Steps

Windows, PowerShell 7. The Coordinator sets up one conda env for every run (AI rules
Section 2); the task needs only the standard library.

```bash
conda create -n model-bench python=3.13 -y
```

1. Start the runs, in parallel or one after another. One line per configuration; `-Effort`
   takes the tool's own level name (DeepSeek has no `medium`: `off`, `low`, `high`, `max`).
   `-Task` names a folder under `tasks/` (default `cron`); use one round per task.

```bash
pwsh -File run_one.ps1 -Name codex-terra -Tool codex -Model gpt-6.1-terra -Effort medium -Task semrange -Round 2027-02-semrange
```

2. Collect the measurements and build the blind package.

```bash
conda run -n model-bench python collect.py 2027-02-semrange --judge
```

   It must print `identity words in the blind package: 0`. If not, remove what it lists
   from `work/<round>/judge` before judging.

3. Give `work/<round>/judge-a` to a reviewer from one vendor and `judge-b` to a reviewer
   from another, each with the prompt "Read JUDGE.md in the current directory and do what
   it says." The reviewer must not see `work/<round>/runs` or `logs`: the names there are
   the models. Example for Codex, started inside `judge-a`:

```bash
codex exec -m gpt-6.1-sol -c model_reasoning_effort=medium -c approval_policy=never -s workspace-write --skip-git-repo-check -o ../verdict-a.md "Read JUDGE.md in the current directory and do what it says."
```

4. Check the reviewers' findings yourself before using them (a probe that reproduces each
   claimed bug), then write `results/<date>.md` and update `MODEL_MAP.md`.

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
