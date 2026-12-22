# jimal-session

A Claude Code mod: one band above the prompt with the session's clock and limits, the switches that are on, a `Handoff all` button and a `Details` fold with every switch; plus two prompt features, Fix English and Shape prompt.

- **Cache**: `● cache cold` before the first answer, `● cache warm`, then `● cache warm 24m` in the last half hour of the main conversation's 1-hour prompt cache (whole minutes), `● cache expired` after. Grey before the first answer and once expired; green above 20 minutes, amber from 20, red from 10. The band is one line of plain figures separated by `|`.
- **Usage**: `3h 62% · 4d 80%` (or `4d 80%` on a plan with the weekly limit alone): hours left in the 5-hour window and its usage left, then days left in the weekly window (hours once less than a day is left) and its usage left. Amber from 75% used, red from 90%. Shown once a reading comes in (on a subscription, after the first answer); left out until then.
- **Middle of the row**: the switches that are on (`● Auto-handoff  ● Fix English  ● In pane`), scrolled one cell a second when they do not fit the 36 cells; while a feature works, its own line stands there instead, amber and counted (`◷ Fix English · checking… 3s`, `◷ Shape prompt · 整理中… 2s`, `◷ Handoff · writing note…`). When the row is short, the figures give way one at a time (the middle, the week, the 5-hour window, then the cache line shrinks to its minutes); the buttons keep their place.
- **Details**: a plain button at the right end that unfolds the switches under the row, one bordered box a group, each switch a row one cell high with its name at the left and, at the right, a dot (green while on) and a plain `on` / `off` button that toggles it; Session and Plugins stand in a column, Prompt beside them, the gap the same across and down (the desktop's `xs` step; one cell on the terminal), and the column and Prompt wrap when the row is short. `Session`: Keep warm, Auto-handoff (they exclude each other: turning one on turns the other off), Auto-compact with its status row under it. `Prompt`: Fix English with In reply and In pane under it (dim and inert while Fix English is off), then Shape prompt. `Plugins`: Auto-update with a Scope row under it whose button switches between `this mod` and `all installed`, and a status row (`not checked yet`, `◷ updating…`, `checked 2h ago · up to date`, `… 0.8.1 ready · /reload-plugins`, `check failed · see debug log`). The fold, the prompt switches and Auto-update are kept across sessions.
- **Auto-update** (off by default): at the session's start, once a day per machine, the mod runs `claude plugin marketplace update` and `claude plugin update` in the background: with `this mod`, the `ai-workflow-kit` marketplace and jimal-session; with `all installed`, every marketplace and every plugin `claude plugin list --json` reports. An update shows a toast (`Plugins updated: jimal-session 0.8.0 → 0.8.1. /reload-plugins to apply.`) and the status row; nothing new changes the status row alone; a failure is written to the debug log. Turned on with a check due, it runs at once.
- **Fix English** (off by default): a draft written in English (four words or more, no CJK script) is proofread by a small model (`haiku`, low effort) 0.9 s after you stop typing, and, while In pane is on, the result is drawn under the band's row before Enter: `Fix English: checking…`, `no issues` in green, or the text with removed words red and struck through and added words green. Enter reuses that check (no wait); the line goes dim once sent, and the next keystroke starts over. What changed is marked word by word; a prompt that was already right changes nothing. `In reply`: the corrections ride beside the prompt as context, with the instruction to open the reply with a `**Prompt check**` block (`~~teh~~ **the**`), a `---` rule, and only then the answer, for a remote screen that shows the transcript alone. `In pane`: a `Prompt check` pane opens with the corrected prompt, removed words red and struck through, added ones green.
- **Shape prompt** (off by default; or per prompt, by ending it in `++`, which is dropped): the small model arranges the prompt into sections (Tasks or Questions / Context / Constraints / Deliverable / Verification; in Chinese, 任务 或 问题 / 背景 / 约束 / 产出 / 验证), moving the words as typed and adding none; a short follow-up, an aside or an already organised prompt is left alone. The prompt goes to the main model as typed, so the transcript shows it on every surface, and the arranged version rides beside it as context, the original winning where they differ. The rules and their sources are in [SHAPE_PROMPT.md](SHAPE_PROMPT.md). A shaped prompt is not proofread again. A failed call sends the prompt as typed, with a toast. Slash commands, meta prompts, prompts another plugin submits and a loaded handover note are never touched.
- **Handoff all**: a plain button before `Details`. One press, and every open session on this machine (this one too) writes its own handover note and lets it replace its context, as the auto-handoff does, once its current turn is over: press it before closing the app, wait for each band to show `note applied`, then close. It works through a request file (`~/.claude/handoffs/handoff-all.request`, holding the time of the press) that each session checks every 5 seconds; a request older than a session's start, or older than 10 minutes, is left alone, and a session whose note is already applied and not yet used does not write another. Sessions that have no answer yet have nothing to write from and stay quiet.
- **Idle compaction**: Claude Code's own idle compaction (`idleCompaction` in settings.json) fires at 90% of the cache's life, about 54 minutes after the last turn, before this mod's last minute; in its `compact_on_return` mode it writes a summary while you are away and swaps it in at your next prompt, over the handover note. The band asks once per machine, in an amber line above the figures, `Keep on` or `Turn off`: `Turn off` writes `"idleCompaction": false` into `~/.claude/settings.json` (new sessions use it); either answer is kept in the plugin store and the question is not asked again. A setting already off is not asked about.
- **Keep warm** (off by default): when the cache has one minute left (59 minutes after the last request) and nothing is running, the mod sends one hidden forked request over the conversation, which reads it from the cache and refreshes it for another hour. Nothing is added to the transcript, but each refresh costs a cache read of the whole context and counts toward usage limits. It turns itself off after 3 hours, and at once when a ping finds the cache cold (under 1,000 cached tokens read: the ping paid for the whole context), with a toast either way.
- **Auto-handoff** (off by default on your computer, on in a cloud session: the `autoHandoff` option; the switch you set is kept across sessions, per machine; Keep warm turning it off holds for that session only): in the cache's last minute, the mod asks a hidden forked request to write a handover note with the `handoff` skill, and saves it to `~/.claude/handoffs/<project-key>/<YYYYMMDD-HHMMSS>-<session>.md` (`<project-key>`: the project root with every non-alphanumeric character replaced by `-`, e.g. `E--AI-workflow`).
  - Right after it is saved, still in the cache's last minute, the note replaces the old context as a compaction that the mod answers itself: no model request reads the transcript again, and the old messages stay on screen.
  - The next prompt in this session starts from the note, and uses it up (the file is deleted automatically).
  - If the compaction is refused, a toast says why and the band shows `note not applied`: the session keeps its own context, and the note file is kept for a new conversation in the project.
  - The first prompt of a new conversation in the same project starts from the newest note left there (prepended to the prompt), and deletes it.
  - Notes older than 30 days are deleted when a session starts. No note found: everything works as without the mod.
  - Closing the app: the host does not wait for a mod's `session.end` hook (not even a few seconds), so no note can be written on the way out. Press `Handoff all` first.
- **Auto-compact** (off by default on your computer, on in a cloud session: the `autoCompact` option; the switch you set is kept across sessions, per machine): the session itself decides when its context is replaced by a handover note; the mod only gives it the means (the `compact_context` tool) and does not judge the moment. While the switch is on, each prompt you type carries a line only the model sees, saying how full the context is (the session cannot see that itself). The band's middle shows `◷ Auto-compact · writing note… 9s` while a note is written and nothing after; the Details row under the switch says `last compacted 14:02` (or `not compacted yet`).
  - **After the reply**: when a stretch of work is finished, the model calls `compact_context`, finishes its reply, and once the reply ends the note is written and applied.
  - **Before the answer**: when your prompt starts work unrelated to the conversation so far, the model calls `compact_context` with `resend_prompt`, says in a line that it compacts first and ends its reply without answering. The note is applied, then your prompt is sent again as your own words (marked as from jimal-session), so the answer starts from the note. The words alone go again: not the desktop's leading reminder, not a trailing `++`. A prompt with images, or one typed over a running turn, cannot go again: the model is told to answer it as usual, and the context is compacted after. If the note cannot be written, your prompt still goes again; if it cannot be sent again, it is put back into the prompt box beside what you have typed since, or, where the box cannot take it, given in full in a toast.
  - The mod refuses only what would go wrong: the switch off, a subagent (the engine compacts a subagent's own context when it fills; a plugin cannot), a note already being written, and a compaction with nothing new since the last one. There is no minimum context size and no gap between compactions. Work still running is no bar: the note gains a `Still running` section (each background task, subagent and awaited session, with its output and what to do when it reports).
  - An Auto-compact note is deleted once used: it was written for this session in the middle of its work, and a new conversation in the project must not start from it.
  - With Auto-handoff on as well, one note is written at a time, and the auto-handoff passes a cache deadline without a note when nothing is new since a compaction or the context is under 20%. Keep warm and Auto-compact can both be on.

## Tool

`usage` (`mcp__jimal-session__usage`, no input): the band's figures as text for the model, so Claude can answer "how much of my limit is left?" in the CLI too, where it cannot see the band: each rate-limit window with its percent used, percent left and time until it resets; the prompt cache (cold, warm with the time left, or expired); the context window fill; the session's cost where the host keeps one; and whether Keep warm and Auto-handoff are on. A fresh reading is taken from the host; the band's last one stands in where there is none.

`compact_context` (`mcp__jimal-session__compact_context`, optional `resend_prompt`): the model replaces the context with a handover note at a moment it chooses, once its reply ends; with `resend_prompt` true, before answering your latest prompt, which is then sent again. Registered whether Auto-compact is on or not (a tool list that changes mid-session would cost the prompt cache); off, a call changes nothing and says so.

## Commands

`/prompt-check`: open the Prompt check pane with the last corrections Fix English found.

`/english-review`: summarise the Fix English mistake log (`~/.claude/jimal-session/english-log.md`): the mistakes that recur most, with examples and a tip for each, in Chinese.

`/handoff-now`: write a handover note now and let it replace this conversation's context (old messages stay on screen); the reply says whether it worked and, if not, why. Try it first in a conversation you do not need.

## Skill

`handoff` (`/jimal-session:handoff`): writes a handover note on demand and saves it to the same folder.

## Install

```bash
claude plugin install jimal-session --marketplace JimalH/ai-workflow-kit
```

## Notes

- The plugin API cannot delete files, so used and expired notes are deleted with the host's own command (`del` on Windows, `rm` elsewhere).
- Cache lifetime is assumed to be 1 hour (what Claude Code writes on a subscription). The cache countdown idea follows [session-band](https://github.com/JohnnyVizz/claude-kit/tree/main/plugins/session-band) by johnnyvizz (MIT); no code was copied.

## Changes (0.2.0)

- One line of plain figures between bars: `● cache warm 24m | 1h 95% · 13h 18%`; the cache minutes show only in the last half hour.
- Usage as time left and usage left per window; the week in hours once less than a day is left.
- Switches as a coloured dot and a plain label; exclusive, Auto-handoff fixed at the right end, a hidden switch's room given to the figures.
- A short row drops the figures one at a time instead of moving the switches.
- Auto-handoff compacts with the note right after writing it, in the cache's last minute.

## Changes (0.2.1)

- An empty usage reading (before the first answer, a reload) no longer wipes the figures.
- No reading yet: the usage is left out instead of shown as dashes; the cache line reads `cache cold`, in grey.

## Changes (0.3.0)

- A refused compaction is reported (toast, `note not applied` in the band, the reason in the debug log) instead of being silent, and the note is no longer deleted as if it had been used.
- `/handoff-now`: the auto-handoff on demand, with its outcome.

## Changes (0.3.1)

- `/handoff-now` applies its note from a timer once the command has ended (the host refuses a compaction under the command that asks for it); a toast says whether it worked.
- The note prompt leaves out the handoff skill's saving step: the fork has no tools, and its notes ended with a request to save them by hand.
- In a resumed conversation before its first message, `/handoff-now` says it needs one message first instead of `nothing-to-fork`.

## Changes (0.3.2)

- In a headless or SDK session (the desktop app runs as one) the engine refuses a mod's compaction; the note is then applied through a `/compact` prompt, which this mod answers with the note.

## Changes (0.3.3)

- The fallback runs `/compact` with `$.command.run` (the engine refuses a mod's prompt that starts with `/`).

## Changes (0.3.4)

- Quiet handoff: `/compact` carries only the short mark `jimal-session handoff`; the note waits in the mod and is not shown in the chat.
- What the mod says around a note follows the note's language (a Chinese note gets a Chinese frame, reply and toasts), so the conversation does not drift back to English.

## Changes (0.4.0)

- `Handoff all` button: one press, and every open session on this machine writes and applies its own handover note (through a request file each session polls), for use before closing the app.
- Asks once, in the band, whether to turn Claude Code's idle compaction off: it fires before the auto-handoff and its summary overrides the note on return. `Turn off` writes `"idleCompaction": false` to `~/.claude/settings.json`.
- The band says `note applied` once a note has replaced the context.

## Changes (0.4.1)

- A new note deletes every older note this session wrote (by the session id in the file name), not only the one remembered in memory: a plugin reload forgot it, and the stale note was left for the next conversation to load.

## Changes (0.5.0)

- jimal-prompt folded in: Fix English (In reply / In pane) and Shape prompt, with the `Prompt check` pane and `/prompt-check`.
- The band's row: the switches that are on listed in the middle, scrolled when long; a feature at work shows its own line there, counted in seconds.
- `Details` fold at the right end: the switches in bordered boxes by group, each a native On/Off button; Keep warm and Auto-handoff now exclude each other by turning the other off rather than hiding it.

## Changes (0.5.1)

- A Details box grows to its content instead of a fixed width: a native On/Off button is wider than its label, and overlapped the border.
- The middle of the row shrinks to the room the figures leave (down to 12 cells) before it is dropped; the scrolled window follows that width.

## Changes (0.5.2)

- A Details row gives its native On/Off button a slot of 8 cells, as the desktop draws it wider than its label: no more overlap with the border.
- The middle of the row (the switches on) now outranks the usage figures when the row is short: the week goes first, then the 5-hour window, and the middle keeps at least 8 cells.

## Changes (0.5.3)

- The middle of the row is a surface module of its own (`hooks/middle.tsx`): the list of switches on slides one cell every 350 ms when it does not fit, and the working line has a band of light sweeping over it (90 ms a frame), with no redraw of the band. It is one row high, so a narrow window no longer wraps it and makes the row jump.
- A Details box has a fixed height from its rows (title, rows, border).

## Changes (0.5.4)

- A Details row is two cells high: a native On/Off button is taller than a text row, and rows of one cell overlapped each other.
- The middle of the row takes the room left between the figures and the buttons as the surface measures it, instead of a width computed from `bodyColumns`, which the desktop reports smaller than the row is.
- Shape prompt leaves an aside alone: the small model is told to give a non-task back unchanged, and a reply that is not shaped (no Goal / 目标 heading, or an explanation) sends the prompt as typed.

## Changes (0.5.4)

- A Details row is two cells high: a native On/Off button is taller than a text row, and rows of one cell overlapped each other.
- The middle of the row takes the room left between the figures and the buttons as the surface measures it, instead of a width computed from `bodyColumns`, which the desktop reports smaller than the row is.
- Shape prompt leaves an aside alone: the small model is told to give a non-task back unchanged, and a reply that is not shaped (no Goal / 目标 heading, or an explanation) sends the prompt as typed.

## Changes (0.5.5)

- A Details box sizes to its rows again (the fixed height left a blank row), and its title is bold.
- The spacer between the figures and the buttons no longer grows, so the middle gets the row's spare room.

## Changes (0.5.6)

- Details rows are plain text one cell high, as the official mods draw their bands: a dot and an `on` / `off` text button at the right instead of a native button, whose height did not fit the band's cells (one cell overlapped, two were loose).

## Changes (0.6.0)

- Fix English checks the draft while you type (0.9 s after the last keystroke) and draws the result under the band's row; Enter reuses the check, so it no longer waits. After hal-grammar-check.
- Shape prompt per prompt: end it in `++` (dropped) to shape it with the switch off. After prompt-enhancer.
- Keep warm turns itself off after 3 hours, or when a ping finds the cache cold. After cache-tax.
- Hotkeys on every band button.

## Changes (0.6.1)

- The cache dot on the desktop is an SVG circle of the size and place the progress bar (jimal-progress) draws its own (4 px radius at x=5, the text from x=16), and the row has no left padding, so the two line up; the terminal keeps the glyph.

## Changes (0.6.2)

- On the desktop the cache dot and its text are one SVG drawn as the progress bar draws its row (22 px high, a 4 px dot at x=5, 13 px text from x=16 in the system font), so the dot sits on the text's centre line and lines up with the progress bar's.

## Changes (0.7.0)

- A `usage` tool for the model: the rate-limit windows, the prompt cache, the context window, the session cost and the Keep warm / Auto-handoff switches as text, so Claude can answer about the limits in the CLI, where the band is drawn for the person alone.
- Tests: the tool's report with a reading, without one, and with the cache expired.

## Changes (0.6.3)

- Warm with more than half an hour left, the cache shows as its dot alone; the text (`cache warm 24m`, `cache cold`, `cache expired`) is drawn in the last half hour and when cold or expired. The SVG allows 7.2 px a character, so the text is no longer cut.

## Changes (0.7.1)

- The band buttons have no hotkeys any more: a hotkey works only once the band holds the keyboard (ctrl+x tab or a click), and on the desktop a click on the button itself is one step fewer. The buttons, the Tab walk and Enter are unchanged.

## Changes (0.8.0)

- Shape prompt sends the prompt as typed and the arranged version as context, instead of the other way round: the terminal drew the stored row (the restructured text) while the desktop drew what was typed, and the model now reads the person's words first.
- The small model is an extractive organiser: it moves the words as typed under Tasks or Questions / Context / Constraints / Deliverable / Verification (任务 或 问题 / 背景 / 约束 / 产出 / 验证), adds nothing, no longer corrects grammar, keeps independent tasks and questions apart, and gives back unchanged a short follow-up, a correction, an aside or an already organised prompt. After Anthropic's and OpenAI's prompting guides and a Codex review; SHAPE_PROMPT.md has the rules.
- A reply that is no arrangement (no heading or list) or is padded past the original by half plus 200 characters sends the prompt alone. The old heading check matched everything.

## Changes (0.9.0)

- Auto-update switch in Details, with a Scope button (`this mod` / `all installed`) and a status row: once a day at the session's start the mod updates its marketplace and itself, or every marketplace and every installed plugin, through the host's own `claude plugin` commands, in the background; an update shows a toast and asks for `/reload-plugins`.
- Tests: off by default; this mod updated with the toast, the status row and the stored check; all installed from `plugin list --json`, nothing new, a failure; a check within the day skipped, the switch and Scope kept.

## Changes (0.9.1)

- Details: Session and Plugins stand in one column, one row apart, with Prompt beside them, so the gap between boxes is fixed; before, the boxes wrapped as a row and Plugins landed under the tallest box, two rows below Session.
- A plan with the weekly limit alone (no 5-hour window, as some plans now have) shows the week by itself in the band and in the `usage` tool, which already left out a window the host does not report; the tool's description and this README say so now.
- Tests: the weekly window alone; the column and Prompt in the fold.

## Changes (0.9.2)

- The gaps between the Details boxes are the same across and down: on the desktop the `xs` step (a few pixels), instead of one row down and one cell across; the terminal keeps one cell each way, a row being its smallest step down.

## Changes (0.9.3)

- Fix English and Shape prompt both run when both are on: the corrections ride first, the arranged sections after. Before, a prompt that went to Shape prompt skipped Fix English, so with both switches on no corrections reached the model; a prompt the organiser gives back unchanged (a short follow-up) now gets its corrections too.
- Fix English no longer marks a capital at a sentence start or a full stop at the end of a word: the corrected text has them, unmarked, and a prompt whose only changes are those gets no check at all.
- Fix English marks each misspelt word next to its correction and a missing word on its own (`help me **to** push it **to** ~~github~~ **GitHub**`), instead of striking the whole stretch and writing it again (`~~github~~ **to GitHub**`).

## Changes (0.9.4)

- Turning In pane or Fix English off closes the Prompt check pane if it is open; before, it only stopped the next one from opening, and the open pane kept the old corrections.

## Changes (0.10.0)

- Fix English is an English tutor now, for learning rather than for the prompt: Sonnet reviews each English prompt and gives the corrections, a one-line reason in Chinese for each one that is more than a typo, and up to three more natural ways to say phrases that are correct but awkward. All of it opens the reply and fills the Prompt check pane; the prompt still goes as typed.
- Capitalisation of any kind, a missing closing full stop, and informal shorthand or project terms (`kc`, `wfa`, `mt5`) are never flagged.
- A mistake log: each reviewed prompt with something to learn is added to `~/.claude/jimal-session/english-log.md`; `/english-review` summarises it.

## Changes (0.10.1)

- Fix English and Shape prompt work on what the person typed alone. A finished background task's notification, another session's message, a scheduled prompt and the like (by the engine's stamp on the prompt, or by the tag the text opens with: `<task-notification>`, `<system-reminder>`, `<cross-session-message>`) pass untouched: no model call, no Prompt check, no line in the mistake log. Before, a notification in English was reviewed as the person's own writing.
- The instruction that rides with a check says it holds for that one prompt and is not a standing rule, so the model does not go on to write a Prompt check of its own (a translation of a Chinese prompt, say) once a compaction summary has blurred where the checks came from.
- A mistake log written by 0.10.0 may hold notifications: delete the entries whose 原文 line contains `task-notification`.

## Changes (0.10.2)

- Fix English, the draft's live check: a task notification in the prompt box is no longer reviewed. Interrupting a turn puts a queued notification back into the box, and the line under the row then showed it "corrected" as if the person had written it. The live check now skips such text, as the check on Enter has since 0.10.1.
- The test for host text is wider, for the draft and on Enter alike: any line that opens with one of the host's tags (`<task-notification>`, `<system-reminder>`, `<cross-session-message>`, ...) marks the text, not only the first. A notification that follows a preamble, or sits under words of the person's own, passes untouched. A prompt that pastes such a block is therefore not checked either.

## Changes (0.11.0)

- Auto-compact: a new switch in the Session box. At a stage's end (the model's `stage_done` tool) and before a prompt that starts unrelated work (judged by `haiku`), a handover note replaces the context while the cache is warm. Off by default; kept across sessions.
- The handover note gains a `Still running` section: background tasks, subagents and awaited sessions, with their output and what to do when they report, so their reports can be handled after a compaction. The `Current state` section names uncommitted changes.
- One note at a time across Auto-compact, Auto-handoff, `Handoff all` and `/handoff-now`. A note written while another prompt started is dropped instead of applied, so it never erases the newer exchange (Auto-compact and the auto-handoff). Only the main conversation can mark a stage. The auto-handoff now passes a cache deadline without a note when nothing is new since a compaction, or when the context is under 20% of the window.
- The `usage` tool's switches line names Auto-compact.

## Changes (0.11.1)

- A prompt typed in the desktop app while the session has linked sessions counts as typed again. The app puts a `<system-reminder>` listing them before the typed words, in the same prompt text, and since 0.10.1 the whole prompt was taken for host text: Fix English, Shape prompt and Auto-compact's check of unrelated work all passed it by. The features now work on the words after the leading reminders and pass the reminders on as they came; a held prompt is sent again without them.
- A prompt held by Auto-compact keeps its Fix English review and its Shape prompt arrangement: they are made before it is held and go into the handover note's row, just before the prompt is sent again (0.11.0 sent it without them). A row of their own was tried first: the desktop app refuses a plugin's appended row outside a turn.
- The type check (`tsc -p mods/jimal-session`) passes: the note files' own type no longer shares the name `Note` with the learning notes, the state updates are typed, and a surface without a `Client` element draws the band's middle as plain text.
- Auto-compact's note file is deleted once it has been used (applied or not). In 0.11.0 it stayed until the next typed prompt, and a held prompt's resend is no typed prompt: the next new conversation in the project then started from that note. Found in the desktop app.
- No prompt is held before the first answer since the mod loaded (a new session, or `/reload-plugins`): the host has no request to fork yet, so no note could be written, and the prompt would only go round for nothing. Found in the desktop app.
- When a held prompt's compaction does not happen (the note could not be written, or another note came first) and the prompt has a review or an arrangement, it goes back into the prompt box as typed, with a toast; the next prompt sent (that one, with whatever was added to the box meanwhile) is proofread and shaped as usual and not held. Without a review it is sent again at once, as before.

## Changes (0.11.2)

- In reply holds the model to the Prompt check. The review still rides beside the prompt as context the person never sees, now asking for the block as the very first output, before any tool call. In a turn whose prompt carries a review, the first tool call the model makes before writing the block is refused once with the reason, so the block still opens the reply; the next call goes through whatever happens. Seen on PC2: in a long agentic turn the model went straight to its tools and never showed the block.
- Tried and dropped on the way (for the record): drawing the check under the prompt's row (the desktop app and the mobile app do not show a plugin's drawing there), appending it to the prompt's text (the desktop app shows the prompt as typed), and a transcript notice (not kept on screen). The model's reply is the one place every surface shows.

## Changes (0.12.0)

- Auto-compact: the session decides when to compact. The small model that judged each prompt as related or new is gone, and so are the 20% floor and the 30-minute gap. `stage_done` is replaced by `compact_context`, which takes `resend_prompt` for the before-the-answer case: the model ends its reply unanswered, the note is applied, and the prompt is sent again. Each typed prompt carries the context's fill while the switch is on. Subagents cannot compact this way (the engine compacts their context).

## Changes (0.12.1)

- Auto-handoff: the switch is kept across sessions, like Auto-compact (per machine, in the plugin store). Keep warm turning it off, as the two exclude each other, holds for that session only.

## Changes (0.13.0)

- Cloud sessions: the mod checks where it runs (`hooks/where.ts`). Two options, `autoCompact` and `autoHandoff` (`auto` / `on` / `off`), set where those switches start when the machine has no choice saved from the band, as in a cloud session's fresh container; `auto` turns them on in a cloud session and leaves them off on your computer, as before. A choice saved from the band still wins.
- In a cloud session the band does not ask about idle compaction, and the `usage` tool says when the host reports no usage limits there instead of waiting for a first answer.

## Changes (0.14.0)

- A third start option, `fixEnglish` (`off` / `on`, `off` by default): with no choice saved from the band on this machine, Fix English starts as the option says. Set it to `on` to have Fix English in a cloud session, where there is no band to turn it on in. A choice saved from the band still wins.

## Changes (0.14.1)

- `fixEnglish` now defaults to `on`: with no choice saved from the band, Fix English starts on, in a cloud session too. Set the option to `off`, or turn it off in the band, to keep it off.

## Changes (0.14.2)

- Fix English: the draft's check line under the band's row now shows only while In pane is on as well. With In pane off, nothing of Fix English is drawn on screen except in the reply (In reply); the draft is still checked as you type, so Enter reuses it.

## Changes (0.14.3)

- Auto-update, all installed: plugins synced from the claude.ai account (`@synced`) and the host's built-in ones (`@builtin`) are no longer tried. `claude plugin update` cannot update them, so they failed every time and the status row always read `check failed`, though the marketplace plugins had updated.
