# Model Map

Last updated: 2026-12-31
Next re-test due: by 2027-03 (every one to three months, or when a model is taken into use or retired)

Which tool, model and reasoning effort fills each tier of the AI rules (Section 6, Model
Assignment). The rules hold the principles; this file holds the names. Edit it whenever
needed; it does not change the rules version. A project's own mapping in
`PROJECT_MEMORY.md` wins over this file.

**Always the newest version of a model** (the user's decision, 2026-12-22): when a newer
version of a model named here is available in the tool (Opus 5.5 -> 5.6, `gpt-6.1-sol` ->
`gpt-6.2-sol`), use the newer one at once, in the same row and at the same effort.

- Do not stay on an older version because it is the one that was tested or written down, here
  or in a project's own mapping. The test and the update of this file follow afterwards.
- This is about versions of the same model. Moving work to another model (Opus to Fable, sol to
  astra) is a change of the map, not an update.
- An older version is used only when the newer one is not available in that tool, when the user
  asks for it, or when this file records a problem found with the newer one.

## Levels

Set by the user, 2026-12-23; DeepSeek `high` moved from level 2 to 3 on 2026-12-26; Gemini added
on 2026-12-31. Models on one level stand in for each other when a quota runs
out; which of them goes first for a kind of work is in the Map below.

| Level | Models | Work |
|---|---|---|
| 1 | Claude Fable 5.2 `high`; `gpt-6.3-astra` `high` | Hard design; code where a mistake is costly; review (not Fable, see Who reviews) |
| 2 | Claude Opus 5.6; `gpt-6.2-sol`; Gemini 4 Neon `high`; Gemini Helium `high` | Coordination (Opus); implementation with open decisions; a share of the ordinary work (Helium); review (not Helium, see Who reviews) |
| 3 | Claude Sonnet 5.6; `gpt-6.1-terra`; DeepSeek V4.1 Flash `high`; Gemini 4 Carbon `high` | Research, reading code, documents; implementation with a pinned spec (DeepSeek takes the bulk of all execution) |
| 4 | Claude Haiku 5.5; DeepSeek V4.1 Flash `low` | Mechanical and bulk work |

- How a level is set (the user's decisions, 2026-12-30 and 31): mainly by quality, not by the overall
  score, which also counts time, tokens and cost. Quality is the blind score of the judges of the
  three big vendors (`gpt-6.3-astra`, Claude Fable 5.2, Gemini 4 Neon), each without its own vendor's
  models, combined by the order and gaps each judge gives. Scores a judge gives its own vendor, and
  those of weaker judges (DeepSeek, Kimi), are shown for reference only. The review test and public
  leaderboards are read beside it, because the coding tasks are small.
- By coding quality alone Gemini 4 Neon would be on level 3 (7.9); it is on level 2 for its reviewing and
  its public scores. Carbon is no better than Neon in anything tested here, and slower and dearer, so
  take Neon first.
- `gpt-6.2-sol`, Sonnet 5.6, terra and Haiku were not in the December tests; their level is a
  placing, not a measurement.
- Not placed: Kimi K3.1 Pro and K3.2 Flash `high` tested close to DeepSeek `high`, but are only
  reachable through a third-party relay. Not used: GLM 5.3, GLM 5.3 Flash, K3.2 Flash `low`.
- Private code goes to DeepSeek through the OpenCode Go subscription or through dsh (the vendor's own
  API), never through another relay. OpenCode's documentation (read 2026-12-30) gives 0 days of
  retention for the DeepSeek V4 family, with a footnote not checked here, and blocks paid endpoints
  that train on requests unless the workspace allows them; leave that setting off.

## Who reviews

Set by the user, 2026-12-26; Gemini added 2026-12-31. Any model of level 1 or 2 may review any work,
as long as it is from another vendor than the author. The levels of author and reviewer are not compared, and there is
no order among those that qualify: take the one with quota to spare. All work by DeepSeek is reviewed
this way before it is accepted.

| Author | Reviewer |
|---|---|
| A Claude model | `gpt-6.3-astra`, `gpt-6.2-sol` or Gemini 4 Neon |
| An OpenAI model | Claude Opus 5.6 or Gemini 4 Neon |
| A DeepSeek model | `gpt-6.3-astra`, `gpt-6.2-sol`, Claude Opus 5.6 or Gemini 4 Neon |
| A Gemini model | `gpt-6.3-astra`, `gpt-6.2-sol` or Claude Opus 5.6 |

- The effort is not fixed: it is chosen for each review by the weight of the work, as for any other
  work (AI rules, Model Assignment). The review tests under Evidence were run at `high`.
- **Claude Fable 5.2 is the exception: it does not review**, only because of its price ($4 to $7 a
  review against $1 to $1.50 for Astra or Opus). When its price comes down, it reviews like the others.
- DeepSeek V4.1 Flash `high` is on level 3, so it does not review: on two drafts it found 2 of the
  known causes a review on average against 3.3 for Opus, and it missed a wrong result twice. What
  it reports is real, so it may be asked for an extra review beside one of the above.
- **Gemini Helium does not review either**: it found 2 of 7 and 2 of 11 known causes, like DeepSeek.
  Gemini 4 Neon found 5 and 5 of 7, 4 and 2 of 11, no fewer than Opus 5.6, in 11 to 13 minutes a
  review; `xhigh` is its strongest level, tested as a judge only.
- When none of them has quota left: wait, or ask the user; a review by the author's own vendor
  is not an independent one, and the report says so.

## Strengths by kind of work

Only what was measured. "Not tested" means no claim either way.

| Kind of work | Best shown so far | Evidence |
|---|---|---|
| New code from an exact spec | Fable `high` for quality; Opus 5.6 `low` for quality, time and cost together; DeepSeek `high` for cost | 2026-12-22, second round |
| Reviewing code | `gpt-6.3-astra` `high` | 2026-12-12 flow test; 2026-12-25 and 26 |
| Work in an existing project, pinned brief | Sonnet 5.5 ahead of DeepSeek `low` by 5 to 8 points of 100; both accepted. DeepSeek `high` not tested | 2026-11-18 trial |
| Noticing a contradiction in the brief | DeepSeek `low` did not; others not tested | 2026-11-18 trial |
| Finding bugs in an existing project | Not tested | |

### Which model for which kind of task

One small table instead of a leaderboard per kind (the user's decision, 2026-12-31). From public
benchmarks read on 2026-12-30, except where it says the kit's own tests. Update it when a new model is
taken into use. Where nothing reliable was found it says "by level".

| Kind of task | First choice | Second choice | Basis |
|---|---|---|---|
| UI, web pages | `gpt-6.3-astra` | Claude Opus 5.6 | First and second in two user-vote rankings. [Arena WebDev](https://arena.ai/leaderboard/code/webdev/pareto): Astra 1938 at $9.49 a task, Opus 1853 at $3.64 |
| 3D scenes in a web page | `gpt-6.3-astra` | Claude Opus 5.6; `gpt-6.2-sol` to save cost | Astra is first in [Arena 3D](https://arena.ai/leaderboard/code/webdev/3d) and [AA-3D](https://www.benchleader.com/benchmarks/aa_3d) |
| Writing code | by level | | The top of the public rankings is close; Fable 5.2 `high` is first in the kit's blind scores |
| Reviewing code | `gpt-6.3-astra` | `gpt-6.2-sol` | The kit's own review tests; the author's vendor is left out (Who reviews) |
| Creative writing | `gpt-6.3-astra` | Claude Opus 5.6 | Astra is level with the first in [Arena](https://arena.ai/leaderboard/chat/text/creative-writing) and second in an [AI-judged test](https://www.benchmarkalmanac.com/benchmarks/lech-mazur-creative-writing/), where Opus is first |
| Reports, spreadsheets, office documents | Claude Opus 5.6 | Claude Fable 5.2 | Level at `high` in [AA-Briefcase](https://artificialanalysis.ai/evaluations/aa-briefcase); Fable slightly ahead at the highest effort |
| Factual questions | Claude Opus 5.6 | check with Gemini 4 Neon | Best combined score in AA-Omniscience ([reprint](https://hwbusters.com/systems/claude-opus-5-6-sonnet-5-6-benchmarks-vs-gpt-6-3-gemini-local-ai/5/)); hallucination rate Neon 14 %, Opus 31 %, Astra 64 % |
| Project plans, writing in Chinese | by level | | No reliable public data found |

- Public rankings mostly test the highest effort; Astra's UI, 3D and Arena writing scores are at `max`. At
  `high`, the usual level here, its lead may be smaller.
- The 3D rankings cover scenes in a browser only. For modelling in Blender, CAD or 3D printing no data was
  found: try it before relying on any model.
- Art and 3D: try Astra first. Whether Claude takes a part of them is not decided.
- User votes show which result people like better, not which is correct.

## Map

Division of work (the user's decision, 2026-12-31): the work that uses the most tokens goes to the models
that cost least, and a stronger model reviews it.

- **DeepSeek** (OpenCode Go subscription, `high`) does the bulk of the execution.
- **Gemini** takes a further share: Helium writes code and does research, Neon does the cross-review.
- **Claude** is mainly for design, review and the hard problems.
- **Codex** reviews, stands in for the others, and is tried first for art and 3D.

The rows for research, mechanical and bulk work were filled in from this division by the Coordinator.
Research that needs the web goes to Claude Sonnet 5.6: `agy-settings.json` blocks web access.

| Work | Tool | Model | Effort | When the first choice is short of quota |
|---|---|---|---|---|
| Coordination: talking to the user, briefs, checking results | Claude Code (main session) | the session's default model (Claude Fable 5.2 today) | default | Claude Opus 5.6, when Fable's limit keeps cutting work short; the user decides the switch |
| Hard design; code where a mistake is costly | Claude Code (subagent) | Claude Fable 5.2 | high | Codex CLI, gpt-6.3-astra, high (same level); then Claude Opus 5.6 at high and tell the user |
| Implementation with a pinned spec (interfaces, allowed files and acceptance commands written in the brief): most ordinary work | opencode (OpenCode Go) | DeepSeek V4.1 Flash | high | agy, Gemini Helium, high; then Codex CLI, gpt-6.2-sol, medium; then Claude Sonnet 5.6, medium |
| Implementation with open decisions, or that needs judgement about intent: settle the decisions first where possible, then use the row above | Claude Code (subagent) | Claude Opus 5.6 | medium | Codex CLI, gpt-6.2-sol, high |
| Research, reading code, documents (a finished report: see the table above) | agy | Gemini Helium | high | Claude Sonnet 5.6, medium; then Codex CLI, gpt-6.1-terra, medium |
| Mechanical work: scaffolding, config, running tests and reporting | opencode (OpenCode Go) | DeepSeek V4.1 Flash | high | Claude Haiku 5.5, low |
| Token-heavy bulk work; long unattended runs | opencode (OpenCode Go) | DeepSeek V4.1 Flash | high; low only for work without code | dsh, deepseek-flash, same effort; then Claude Haiku 5.5 |
| Review | see Who reviews above | Gemini 4 Neon takes the ordinary cross-reviews; `gpt-6.3-astra` or Claude Opus 5.6 where a mistake is costly | by the weight of the work | see Who reviews above |

DeepSeek as implementer (the user's decisions: 2026-11-18, in use next to Sonnet; 2026-12-23,
first choice for ordinary work; 2026-12-26, level 3 after the review test, still first choice for
pinned work; 2026-12-31, the worker for the bulk of the execution). The terms:

- Write code with it at `high`. `low` had real bugs in both December tasks (quality 6.0
  against 7.8; one judge gave it 3 of 10 on one of them) and is for bulk work without code only.
- The brief pins everything: interfaces, the files it may touch, the acceptance commands.
  Where a brief was ambiguous or contradicted itself, it followed the letter or its own
  reading, did not check the stated goal, and did not report the conflict (both 2026-11-18
  tasks). Open decisions go to Opus.
- Its report is checked ("Verify always" below), and its work is reviewed by a model from
  another vendor ("Who reviews" above).
- A change so small that the brief and the check cost more than the work is made by the
  Coordinator itself (AI rules, Section 6).
- Through dsh it took 97 and 176 seconds on the two December tasks; Opus 5.6 `low` took 52 and 87.

Review, then fix (2026-12-12 trial under Evidence):

- The fix is made by a fresh session of the Implementer, given the review and the work, not
  by continuing the session that wrote it. Every reviewed line in the trial ended better than
  the unreviewed draft, and nothing that passed broke.
- `gpt-6.3-astra` at `high` was the stronger reviewer: about 4 minutes and $1 a review, with
  11 to 12 findings each carrying an input that reproduces it. Claude Fable 5.2 took 11 to
  23 minutes and about $4.50 for 5 findings each.
- On Codex work an extra review by a fresh Codex session is cheap and found the most in the
  trial; it is in addition to the cross-vendor review, not in place of it (Section 6).

Not used:

- `deepseek-v4-pro`: last in both public leaderboards below and in both rounds of the kit's
  test; slower and no better than `deepseek-flash`.
- DeepSeek has no `medium`; its levels are `off`, `low`, `high`, `max`. `max` is not tested.

Verify always (the report is never accepted without the Coordinator's own checks):

- DeepSeek models. In the test their final messages claimed coverage the tests did not have.
- Any model's claim of "independent review passed" inside its own run.

## Quota

| Plan | Kind | What runs out first | Ceiling for delegated work |
|---|---|---|---|
| Claude | subscription | Claude Fable has its own limit and is cut off while the weekly window still has most of its room | Fable: coordination (the user's choice, 2026-11-18), the "hard design" row, no reviews, nothing routine. Window: routine and mechanical work goes to DeepSeek and Gemini from the start; stop at about 90 % |
| Codex | subscription, shared with the user's own assistant use | the weekly window | about 80 %; usage cannot be read from the CLI, so ask the user before a batch the size of a milestone |
| Gemini | subscription, through the Antigravity CLI's login; one quota for all machines | the five-hour window; on 2026-12-30, 6 small coding runs and 6 reviews (2 cut off) used one up and 26 points of the week | read `agy usage` before a batch; paid credits stay off |
| OpenCode Go | subscription, one quota for every tool that uses it | the five-hour window (20 % of the month), then the weekly one (50 %) | none set; "Use balance" stays off, so it stops when the quota is used up |
| DeepSeek, own API (dsh) | pay per token, prepaid | the balance | none set; a small task costs a few cents |

## How to call each tool without a user

`<DIR>` is the folder the model may write to; it is also the folder the command starts in.

| Tool | Command |
|---|---|
| Claude Code | `claude -p "<task>" --model <id> --effort <level> --output-format json --permission-mode acceptEdits --allowedTools ...` (allow only the tools the task needs) |
| Codex CLI | `codex exec --json -m <id> -c model_reasoning_effort=<level> -c approval_policy=never -s workspace-write -C <DIR> "<task>"`; a review uses `-s read-only`; add `-c memories.use_memories=false -c memories.generate_memories=false` when the run must not recall earlier sessions (reviews, fixes) |
| dsh | `dsh headless --json --approval-policy never --patch <patch.yml> "<task>"`, started in `<DIR>`; the patch sets `model` and `reasoningEffort` on the `agent-default-model` entry; continue a session with `--session-id <id>` |
| opencode (OpenCode Go) | `opencode run --standalone --auto --archived --format json --model "opencode-go/<id>#<level>" "<task>"`, started in `<DIR>`; see the section on OpenCode Go below |
| Antigravity CLI (Gemini) | `agy -p "<task>" --model <id> --mode accept-edits --settings <kit>/tools/model_bench/agy-settings.json --output-format stream-json --print-timeout 3000s`, started in `<DIR>` with stdin closed; see the section on `agy` below |

- Model ids: `claude-fable-5-2`, `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`,
  `gpt-6.3-astra`, `gpt-6.2-sol`, `gpt-6.1-terra`, `deepseek-flash` (the newest found on
  2026-12-22; `deepseek-flash` ran on 2026-12-23, its exact version was not checked).
- Claude Code, Codex and dsh read a global instruction file that points to the AI rules: `~/.claude/CLAUDE.md`,
  `~/.codex/AGENTS.md`, `~/.dsh/AGENTS.md`. Project rules go in `AGENTS.md` at the project
  root (dsh also reads `CLAUDE.md`; Codex does not by default).
- Write limits: Codex and dsh write only inside `<DIR>` in `workspace-write` (add folders
  with `--add-dir`). Neither limits reading, and dsh does not limit the network.
- dsh argument order: the profile name comes first (`dsh headless --patch ...`);
  `dsh --patch <file> headless ...` fails with "--profile <name> is required".
- dsh token use: sum the `usage` of every `{"type":"status","phase":"step_end"}` event in
  the `--json` output.

### OpenCode Go

From its documentation, read 2026-12-30, and one round of judging runs that day. The command above is the
one `tools/model_bench/run_one.ps1` uses, with the provider name changed; **this exact form has not been
run yet**, so try it on a small task first.

- Model ids: `https://opencode.ai/inference/go/v1/models`. DeepSeek V4.1 Flash has to be allowed once in the
  workspace's privacy settings (region "Global").
- `--auto` approves whatever the configuration does not deny, and opencode has no sandbox. Use a
  configuration like `tools/model_bench/opencode.json`: file tools in the run folder only, `python` and
  read-only commands. The effort levels (`#high`) are variants defined there for another provider name; copy
  them to `opencode-go`.
- Use opencode for it, not dsh: OpenCode lists dsh as a tool with problems (partial session support).
- Quota: `https://opencode.ai/inference/go/v1/usage` gives the percentage used of the five-hour, weekly and
  monthly windows.
- The key stays out of repositories, chats and logs. Each tool sends its own User-Agent, to tell who used what.

### agy (Gemini through the Antigravity CLI)

Used on Windows, 2026-12-30 and 31, agy 1.6.4 and 1.6.6.

- Model ids carry the level: `gemini-4-neon-high`, `gemini-helium-high`, `gemini-4-carbon-high`
  (`agy models` lists them; Neon and Helium also have `-xhigh`, Carbon stops at `-high`).
- It uses the existing sign-in. Take `GEMINI_API_KEY` and `GOOGLE_API_KEY` out of the environment for
  the run and keep `useG1Credits` false in the settings file, so nothing is billed.
- Quota: `agy usage` prints the percentage left of the five-hour and the weekly window. With none left a run
  stops with code 429 and exit code 3.
- **A refused command looks like success**: exit code 0, status `SUCCESS`, but the answer is empty or cut
  short. Read `denied_actions` in the last (`result`) line and the answer itself; continue with
  `--conversation <id>` (the id is in the first line), giving `--model` and `--settings` again. 5 of the first
  11 judge and review runs had one refusal each, for `$` or escaped quotes in a `python -c`: tell the model to
  put such code in a file.
- **The settings are not a sandbox.** They keep the file tools in `<DIR>` (the user's temp folder stays open) and
  the shell to single `python` commands, but python itself reads and writes anywhere. `--sandbox` exists
  and was not tested. Never use `--dangerously-skip-permissions`, though the error text suggests it.
- Set `--print-timeout`: the default waits without limit.
- `agy` may not be on PATH: `%LOCALAPPDATA%\agy\bin`.

### dsh on Windows: where `<DIR>` may be

Found and tested on PC1, 2026-11-18, dsh 0.2.2-rc.1; not re-tested on the other machines.

- In some folders every shell call inside dsh fails with
  `SetNamedSecurityInfoW failed (Win32 5): grantWrite(<DIR>)`: before each shell command the
  sandbox adds its own permission entry to the folder, and the folder refuses it. File tools
  still work, so the model writes code but never runs it, and the run still exits 0: check
  that the tests ran, not just the exit code.
- Which folders are affected cannot be told from the permission list (on PC1 `C:\tmp\...`
  failed, `C:\MetaTrader 5\MQL5` and folders under the user profile worked). Test the folder
  before real work: start in it and run
  `dsh headless --json --approval-policy never "Run the shell command Get-Location once and reply with exactly what it printed. Do nothing else."`,
  then look for a `tool_result` with `"status":"completed"`.
- An affected folder: work in another folder. That needs no permission change and is the
  first choice.
- Only when the work must happen in the affected folder: dsh's bundled repair script
  (`...\@deepseek-ai\dsh-sandbox-windows-acl\assets\diagnose-windows-sandbox-acl\scripts\diagnose-windows-sandbox-acl.ps1 -Path <DIR> -AllowRoot <DIR or allowed parent> -Out <backup folder under the user profile>`),
  run once in a normal, never elevated, PowerShell outside dsh. It adds a Full Control entry
  for the signed-in user on that one folder, backs up first and prints the restore command;
  read its `SUMMARY` and `VERDICT` lines. It changes Windows file permissions, so it needs
  the user's approval. As PC1 relayed the user's instruction for the backtest machines:
  allowed under `C:\MetaTrader 5`, never for system files or folders, anything else ask first.
- Git Bash does not start inside the sandbox. Give acceptance commands as direct interpreter
  calls (`python -m pytest ...`), not as `bash script.sh`.
- `dsh headless` has no approval channel: the model inside dsh cannot get an escalation
  approved. The session that starts dsh does the test and, where approved, the repair.
- `--permission-mode danger-full-access` is not the default: credentials and running
  processes (backtests, MT5) are within its reach. Only for a named task, after telling the
  user.
- dsh leaves two permission entries on any folder it works in (a deny on
  delete-subfolders-and-files for Everyone, and a grant for its sandbox identity). Do not
  point it at a synced project folder without the user knowing that.

## Prices (USD per 1M tokens)

Read 2026-11-17 (Astra rows 2026-12-12). Subscriptions are not billed this way; the figures show what the same
tokens would cost through the API.

| Model | Input | Cached input | Output | Source |
|---|---|---|---|---|
| gpt-6.3-astra | 8.00 | 0.40 | 40.00 | https://developers.openai.com/api/docs/pricing |
| gpt-6.2-astra | 8.00 | 0.40 | 40.00 | same |
| gpt-6.1-sol | 2.00 | 0.10 | 10.00 | https://developers.openai.com/api/docs/pricing (standard tier, up to 272K input) |
| gpt-6.1-terra | 1.00 | 0.05 | 5.00 | same |
| deepseek-flash | 0.15 | 0.003 | 0.60 | https://api-docs.deepseek.com/quick_start/pricing (off-peak; peak is double, Mon-Fri 01:00-04:00 and 06:00-10:00 UTC) |
| deepseek-v4-pro | 0.66 | 0.022 | 1.98 | same |
| Gemini 4 Carbon | 4.00 | 0.20 | 20.00 | https://aistudio.google.com/docs/pricing (read 2026-12-30) |
| Gemini 4 Neon | 3.00 | 0.15 | 15.00 | same |
| Gemini Helium | 1.50 | 0.075 | 7.50 | same |
| Claude models | - | - | - | cost is reported by `claude -p --output-format json` (`total_cost_usd`) |

## Evidence

Order of strength, from public leaderboards (read 2026-11-17; scores at the highest effort):

| Model | Artificial Analysis Intelligence Index | Snorkel coding leaderboard (of 16) |
|---|---|---|
| Claude Fable 5.2 | 65 | not listed (Fable 5.1: 3rd) |
| Claude Opus 5.5 | 59 | 1st |
| gpt-6.1-sol | 55 | 7th |
| gpt-6.1-terra | 51 | not listed |
| DeepSeek V4.1 Flash | 33 | not listed |
| DeepSeek V4 Pro | 23 | 14th |

- https://artificialanalysis.ai/leaderboards/models
- https://snorkel.ai/leaderboard/swe-bench-cli/
- Reasoning effort: https://www.vals.ai/blogs/reasoning-effort (lower effort cuts cost much
  more than score), https://www.emergentmind.com/papers/2610.34491 (every model tested
  regressed somewhere between its lowest and highest effort).

The kit's own test (`tools/model_bench/`, results in `tools/model_bench/results/`):

- 2026-11-17, one small coding task, one run per configuration, two blind reviewers. Every
  model passed the hidden check except `deepseek-v4-pro` at `high` (78/80). On a task this
  small `deepseek-flash` at `low` (about $0.02) matched the quality scores of the Claude and
  Codex models; the leaderboards separate them on harder work.
- The Codex reviewer ranked the Codex submissions first in both rounds and gave its own
  model's work 9 and 10 where the other reviewer gave 7. Hence "review crosses vendors".
- Limits of this evidence: one task, one run each; the same model's score moved by one to
  two points between rounds.

- 2026-12-12, two harder tasks (`cron`, `semrange`), Fable 5.2, Opus 5.5, `gpt-6.3-astra` and
  `gpt-6.2-astra` at `low` and `high` (`results/2026-12-12.md`). All passed the hidden checks.
  Average quality: Fable `high` 9.7, `gpt-6.3-astra` `high` 8.7, `gpt-6.2-astra` `high` 8.4,
  Opus `high` 8.1; Opus `low` last (4.4) with real bugs. Fable `high` cost about four times
  `gpt-6.3-astra` `high`. The Astra reviewer again scored Codex work 1 to 3 points higher
  than the Fable reviewer did.
- 2026-12-12, solo vs self-review vs cross-review (`results/2026-12-12-flow.md`): one harder
  task (spreadsheet formula engine), Fable 5.2 and `gpt-6.3-astra` at `high`, each draft
  delivered as is, reviewed by the same model, or reviewed by the other, then fixed by a fresh
  session. All six passed the hidden check; review-derived stress cases and two blind judges
  separated them. Both judges ranked Astra reviewed by Astra first ($3.36 in all, no call over
  the time limit); the Astra-reviewed lines were the two most robust; the Fable lines cost $9
  to $21. One task, one run per line.

- 2026-12-22, Claude Opus 5.6 on `cron` and `semrange`, judged blind together with the
  2026-12-12 submissions of the other models (`results/2026-12-22.md`). All passed the hidden
  checks. Both tasks, average of the two reviewers:

  | Model | Effort | Quality | Overall | Time (s) | Cost (USD) |
  |---|---|---|---|---|---|
  | Claude Fable 5.2 | high | 9.7 | 7.6 | 469 | 4.18 |
  | Claude Opus 5.6 | high | 9.0 | 8.7 | 191 | 1.75 |
  | Claude Opus 5.6 | low | 8.6 | 8.6 | 139 | 1.56 |
  | Claude Opus 5.5 | high | 8.5 | 7.0 | 412 | 1.82 |
  | gpt-6.3-astra | high | 8.2 | 8.1 | 305 | 0.98 |
  | Claude Fable 5.2 | low | 8.2 | 7.4 | 202 | 2.47 |
  | gpt-6.3-astra | low | 7.6 | 8.1 | 158 | 0.59 |
  | Claude Opus 5.5 | low | 4.6 | 5.1 | 148 | 0.73 |

  Opus 5.6 replaces 5.5 everywhere. At `low` it no longer has the bugs 5.5 had there; at `high`
  the quality gap to 5.5 is within the noise, for about half the tokens. `low` is enough for a
  small task with an exact spec. `medium` was not tested, nor was long or open design work. Its
  lead over Astra on quality rests mostly on the Fable reviewer. One run per configuration.
- 2026-12-22, second round: DeepSeek V4.1 Flash, Kimi K3.1 Pro and K3.2 Flash, GLM 5.3 and 5.3
  Flash through a relay and opencode, judged afresh together with the eight above
  (`results/2026-12-22-cn.md`, score table `2026-12-22-cn-table.png`). DeepSeek `high`: quality
  7.8, overall 7.8, $0.06 for both tasks; `low`: 6.0, 6.5, $0.03. Opus 5.6 in the same round:
  9.3 at both levels. DeepSeek was put on level 2 for its cost and its results on pinned work, by the
  user's decision, not because the quality is equal (level 3 since 2026-12-26).
- 2026-12-23, `deepseek-flash` at `high` through dsh, the same two tasks, one run each, to check
  the official API after the relay round; not judged blind, no quality score. Hidden checks 80/80
  and 188/188, 97 and 176 seconds, $0.05 in all. One known bug found with the earlier probes: it
  rejects a valid version whose number has 5,000 digits.
- 2026-12-25, who can review whom (`results/2026-12-25-review-matrix.md`): `gpt-6.3-astra`, Opus
  5.6 and DeepSeek V4.1 Flash at `high`, each reviewing every draft of the spreadsheet task
  twice, without knowing the author. No false alarm: all 41 bug claims with a concrete input
  reproduced. Share of the known causes found per review: Astra 88 %, Opus 40 %, DeepSeek 28 %.
  On Astra's own draft Opus found the most serious bug both times and one that Astra missed;
  DeepSeek missed the serious one both times. So a review from a weaker model adds to a strong
  one and does not replace it. One task, mostly about speed limits.
- 2026-12-26, Fable 5.2 against Opus 5.6 as reviewer of the same Astra draft, two reviews each
  (same results file): of 7 known causes Fable found 2 and 3, Opus 3 and 4; Fable found none
  that Opus missed. After Astra's fix both lines pass 33 of 45 cases. Fable took 23 minutes and
  $5.86 a review, Opus 6 minutes and $1.23. One draft; the count is within the noise.
- 2026-12-26, who can review Fable's draft of the same task (same results file): of 10 known
  causes Astra found 9 and 7, Opus 5.6 3 and 3, Fable itself 3 (one review). Only Astra found
  the most serious one, an edit that takes over 20 s. This supports Astra as reviewer of
  Claude's work; Opus is a weak stand-in there. One draft.
- 2026-12-26, `gpt-6.2-sol` at `high` as reviewer of Fable's and Opus 5.6's drafts of the same
  task (same results file): 7 and 6 of 11 known causes in Fable's, 3 and 3 of 6 in Opus's;
  Astra 9 and 7, 5 and 5; Opus 3 and 3, 2 and 2. No false alarm, the most serious bug found both
  times, 2 to 4 minutes a review. Between Astra and Opus, nearer to Astra. One draft each.
- 2026-12-26, DeepSeek V4.1 Flash at `high` as reviewer of Fable's draft (same results file): 2
  and 3 of 11 known causes, the most serious bug in one review of two, no false alarm, 7 to 9
  minutes and $0.07 a review off-peak. The bar set before the run (3 a review, as Opus; the most
  serious bug at least once; no false alarm) was missed on the first point.
- 2026-12-30, public benchmarks by kind of task: the sources are linked in the table under Strengths. Read
  from the pages, some of them reprints or stored copies; not re-tested here. Research with Gemini
  Helium rests on AA-Briefcase at `high` (Helium 1654, Sonnet 5.6 1604) and its lower hallucination rate
  (18 % against 35 %), not on a test in the kit.
- 2026-12-30 and 31, Gemini 4 Carbon, Gemini 4 Neon and Gemini Helium at `high`
  (`results/2026-12-30-gemini.md`, score table `2026-12-30-gemini-table.png`). All pass the hidden
  checks of `cron` and `semrange`. All 21 submissions were judged afresh. Quality by the three main
  judges: Fable `high` 9.5, Opus 5.6 `high` 8.7, Helium 8.5, Astra `high` 8.1, Neon 7.9, DeepSeek
  `high` 7.7, Carbon 7.5; half a point is within the noise. By this score alone Astra would be on
  level 2; it stays on level 1 for its reviewing. Artificial Analysis Intelligence Index at `high`
  the same day: Opus 5.6 61, Fable 58, Astra 58, Neon 57, Carbon 55, Helium 50, DeepSeek 37.
- Claude Sonnet 5.6 is in use under the newest-version rule, not yet tested with the kit;
  `gpt-6.2-sol` was tested as a reviewer only.

Trial on real work (2026-11-18, the MQL5 project; run and reported by the PC1 session, not
part of `tools/model_bench/`):

- Two tasks from the project's to-do list (a port of chart functions from a prototype; a
  backend split of a catalogue with a new CLI option), each given as one written brief to
  `deepseek-flash` at `low` and to Claude Sonnet 5.5 at `medium` in separate copies. Two
  reviewers scored both blind (Codex `gpt-6.1-sol` and Claude Fable 5.2), out of 100.

  | Task | deepseek-flash (Codex / Fable) | Sonnet 5.5 (Codex / Fable) |
  |---|---|---|
  | Chart-function port | 79.5 / 73.5 | 85.0 / 81.5 |
  | Catalogue split | 80.5 / 75.8 | 88.25 / 83.0 |

- Both passed the acceptance commands and the coordinator's own spot check on both tasks.
  DeepSeek: 3.3 M and 3.9 M tokens (almost all cache reads), about $0.10 and $0.09 at peak
  rates, 5 and 8 minutes. Sonnet: about 0.1 M tokens as reported by the tool, 4 and 5 minutes.
- In both merges the Sonnet version was the base and parts of the DeepSeek version were
  taken (input guards, cleaner row construction, several tests).
- Limits: two tasks, one run each. In the first task DeepSeek could not run any command
  (the Windows sandbox point above) and wrote blind; in the second it could not use the
  bash wrappers. The Sonnet token figure has no input / output breakdown.

## Refreshing this file

1. A model is taken into use or retired, or the re-test date has passed. A newer version of a
   model already in the map is used at once; these steps follow when there is time.
2. Check the leaderboards above for the new model and effort level; note score and date.
3. Run `tools/model_bench/` for the models in the map (its README has the steps) and add the
   results file. Quality comes from judges of the three big vendors, set as under Levels.
4. Update the rows, the prices, "Last updated" and "Next re-test due"; commit.
