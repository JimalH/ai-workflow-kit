# Mods

Claude Code mods shared across all machines and AI sessions. A mod changes Claude's own interface or behaviour: a pane beside the chat, a band above the prompt, a status line entry, a slash command, or a hook on tool calls / prompts.

This repository is a Claude Code plugin marketplace (`.claude-plugin/marketplace.json` at the root). Every mod listed there can be installed on any machine with one line.

## Layout

```
.claude-plugin/marketplace.json   # lists every published mod
mods/
  README.md                       # this file
  _template/                      # starting point for a new mod (not listed)
  <mod-name>/
    .claude-plugin/plugin.json    # name, version, description, author, license
    hooks/hooks.json              # { "modules": ["./register.tsx"] }
    hooks/register.tsx            # the hooks module (or register.ts)
    hooks/*.test.ts(x)            # optional tests (claude plugin test)
    types/index.d.ts              # only if the mod keeps values in $.state
    README.md                     # what it does, commands, settings, origin
    LICENSE                       # required when forked from someone else's mod
```

## Install a mod

In a terminal session, at the prompt:

```
/plugin install <mod-name> --marketplace JimalH/ai-workflow-kit
```

From a shell:

```bash
claude plugin install <mod-name> --marketplace JimalH/ai-workflow-kit
```

In the desktop app (where `/plugin` does not run): click **+** next to the prompt box → **Plugins** → **Add marketplace** with `JimalH/ai-workflow-kit` → **Add plugin**.

Update an installed mod after a new version is pushed: `claude plugin update <mod-name>`, then `/reload-plugins`.

## Cloud sessions

The same code runs on your own computer and in a cloud session (Claude Code on the web, a cloud thread of a claude.ai Project). Each mod checks where it runs when a session starts (`hooks/where.ts`: `CLAUDE_CODE_REMOTE`, else the engine's `isHosted`) and turns on only what works there.

- **Loading.** A cloud session does not read your `~/.claude`, and in a session Anthropic hosts, a repository's `.claude/settings.json` does not add marketplaces (`extraKnownMarketplaces`) either. Add the marketplace `JimalH/ai-workflow-kit` and the mods to your claude.ai account at claude.ai/customize/plugins; new cloud sessions and threads load them, a repository cloned or not. A thread run on your own computer (Remote Control) uses that computer's install.
- **What runs there.** No pane or band is drawn there, so jimal-filetree stays idle (no scans, no plan tool or rule), jimal-progress does not offer its `progress` and `step` tools, and `/filetree`, `/agents-info` and `/mods` say why. jimal-session keeps working: the `usage`, `compact_context` and `set_switch` tools (ask in words to turn a switch on or off), Auto-compact.
- **Switches.** The container starts with an empty plugin store each time, so a switch saved from the band is not there. jimal-session's option `autoCompact` sets where Auto-compact starts; its default `auto` turns it on in a cloud session and leaves it off on your computer (a choice saved from the band still wins there).

## Add a new mod

1. In Claude Code, load the built-in `plugin-authoring` skill (`/plugin-authoring`) first: it has this build's API types, examples, and hot-reloads the mod in the session so it can be tried before it lands here. When it works, copy its folder to `mods/<mod-name>/` (without `.claude-plugin/types/`, which the engine generates). Without the skill, copy `mods/_template/` to `mods/<mod-name>/` and follow its README.
2. Add the entry to `.claude-plugin/marketplace.json`:
   ```json
   {
     "name": "<mod-name>",
     "source": "./mods/<mod-name>",
     "description": "Mod: <one line>",
     "version": "<same as plugin.json>",
     "category": "mod"
   }
   ```
3. `claude plugin validate mods/<mod-name>` must pass; run `claude plugin test mods/<mod-name>` if it has tests.
4. Bump `version` in both `plugin.json` and the marketplace entry on every change, or installed copies will not update.

## Forking someone else's mod

When a mod here is based on another author's mod:

- Check its license allows modification (e.g. MIT). If there is no license, do not copy it; ask the user.
- Keep the original `LICENSE` file in the mod folder, with the original copyright line.
- Give it a new `name` (e.g. `jimal-progress`, not `savvy-progress`) so it does not clash with the original if both are installed.
- In the mod's README, add an `## Origin` section: upstream repository URL, path, and the commit hash it was copied from, plus a short list of what was changed.
- Read every file before committing it; never commit code you have not seen.

## Safety

- Never commit keys, tokens, passwords, internal hostnames, or personal data in a mod.
- A mod that guards (denies tool calls, prompts, commands) must use `.catch(...)` so a failing hook refuses instead of silently allowing.
- Mods run inside every session that installs them: keep them small and readable.

## Index

| Mod | Description | Origin |
| --- | --- | --- |
| [jimal-progress](jimal-progress/) | Progress bar above the prompt with each open task and its time left; follows the task list; plus an agents panel | Fork of [savvy-progress](https://github.com/JohnnyVizz/claude-kit/tree/main/plugins/savvy-progress) @ `c871c15` (MIT) |
| [jimal-session](jimal-session/) | One line above the prompt: cache countdown, session/week time and usage left, the switches on; a Details fold with Keep warm, Auto-compact (before the cache expires, or when the session judges it right), Fix English (proofread English prompts, marked in the reply and a pane) and Shape prompt (a small model arranges the prompt into sections, sent beside it) and Auto-update (this mod or every installed plugin, once a day); a `usage` tool so the model can read the limits, cache and cost in the CLI | Own; cache countdown idea from [session-band](https://github.com/JohnnyVizz/claude-kit/tree/main/plugins/session-band) (MIT) |
| [jimal-mods](jimal-mods/) | `/mods` panel: turn plugins and mods on and off, browse marketplaces and install | Own |
| [jimal-filetree](jimal-filetree/) | File tree (`/filetree`) marking the files Claude plans to change, is changing and has changed, with a legend; lines changed outside git | Fork of [filetree](https://github.com/data-goblin/claude-code-filetree) @ `6bc23f6` (MIT) |
| [jimal-hoyo](jimal-hoyo/) | `/hoyo` pane to start, stop and watch runs of the HoYo Daily Assistant: today's results, the run in progress, the last run's tasks grouped (Windows, `pwsh`, a local checkout of the assistant) | Own |

## External plugins

Listed in the marketplace from their own repositories, pinned to a reviewed commit (no code copied here). To take a newer version: review its changes, then update the `sha` and `version` in `.claude-plugin/marketplace.json`.

| Plugin | Description | Source | Reviewed |
| --- | --- | --- | --- |
| filetree | IDE-style file tree pane: git status, lines changed, Claude's reads/writes/git activity (`/filetree`) | [data-goblin/claude-code-filetree](https://github.com/data-goblin/claude-code-filetree) (MIT) | `6bc23f6` (v0.5.2), 2026-10-28: no network or model calls, no settings writes; opening a file runs it with its default app; the selected file's path is added to each prompt |
