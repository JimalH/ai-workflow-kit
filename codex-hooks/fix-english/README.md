# Fix English for Codex (Windows)

Standalone UserPromptSubmit hook, default off. It adds a short optional Prompt check to the normal reply. The script does not rewrite, log, or send the prompt to an extra model or service. The switch applies to all local Codex conversations, including the Research Knowledge Vault; no files in the vault are needed.

## Register once

Merge the handler from hooks.example.json into the user hooks.json, generally %USERPROFILE%\.codex\hooks.json (or $CODEX_HOME\hooks.json). Do not overwrite existing hooks or register twice if using config.toml. Check the script path, open a new Codex session, and review the handler with /hooks before trusting it. Do not bypass hook trust or your Windows script policy. No configuration is changed by creating this package.

## Toggle this hook independently

In PowerShell, run:

```powershell
& 'E:\My Projects\AI workflow\codex-hooks\fix-english\Fix-English.ps1' -Mode On
& 'E:\My Projects\AI workflow\codex-hooks\fix-english\Fix-English.ps1' -Mode Off
& 'E:\My Projects\AI workflow\codex-hooks\fix-english\Fix-English.ps1' -Mode Status
```

The switch is per Windows user and machine. It takes effect on the next prompt after registration. You can also disable the handler using /hooks. See https://learn.chatgpt.com/docs/hooks#userpromptsubmit.
