[CmdletBinding()]
param([ValidateSet('On','Off','Status')][string]$Mode,[string]$StatePath)
$ErrorActionPreference='Stop'
if (-not $StatePath) {
  if (-not $env:LOCALAPPDATA) { exit 0 }
  $StatePath = Join-Path $env:LOCALAPPDATA 'AI Workflow\Fix English\enabled.txt'
}
if ($Mode) {
  if ($Mode -eq 'On') {
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($StatePath))
    [IO.File]::WriteAllText($StatePath,'on')
  } elseif ($Mode -eq 'Off' -and [IO.File]::Exists($StatePath)) {
    [IO.File]::WriteAllText($StatePath,'off')
  }
  if ([IO.File]::Exists($StatePath) -and [IO.File]::ReadAllText($StatePath).Trim() -ceq 'on') { 'Fix English: ON' } else { 'Fix English: OFF' }
  exit 0
}
try {
  if (-not [IO.File]::Exists($StatePath) -or [IO.File]::ReadAllText($StatePath).Trim() -cne 'on') { exit 0 }
  [Console]::InputEncoding = [Text.UTF8Encoding]::new($false)
  [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
  $raw=[Console]::In.ReadToEnd()
  if (-not $raw -or $raw.Length -gt 262144) { exit 0 }
  $payload=ConvertFrom-Json -InputObject $raw -ErrorAction Stop
  if ($payload.hook_event_name -ne 'UserPromptSubmit' -or $payload.prompt -isnot [string]) { exit 0 }
  $s=$payload.prompt.Trim()
  if ($s -match '^\s*(/|\$|>|~~~)' -or $s.Contains(([string][char]96)*3) -or $s.Length -gt 12000) { exit 0 }
  if ($s -match '(?im)^\s*<(task-notification|system-reminder|cross-session-message|environment_context|automation|codex_delegation)(\s|>)') { exit 0 }
  if ($s -match '[\u3000-\u30ff\u3400-\u9fff\uac00-\ud7af]') { exit 0 }
  if ($s -match '(?i)-----BEGIN .*PRIVATE KEY-----|\b(?:password|api[ _-]*key|token|secret)\s*[:=]|\bsk-[A-Za-z0-9_-]{12,}') { exit 0 }
  if ([regex]::Matches($s,"\b[A-Za-z]+(?:['-][A-Za-z]+)*\b").Count -lt 4) { exit 0 }
  $context=@'
Fix English is enabled for this turn only. If the latest human-written prompt is primarily English and has a meaningful grammar, spelling, or phrasing issue, begin your answer with a short **Prompt check**. Show only the affected fragments as original → corrected, with a concise reason in Chinese where helpful. At most three items. Then answer the original request normally; do not alter its meaning. If the prompt is already fine or is not ordinary written English, omit the entire block. Do not flag casing alone, punctuation alone, informal shorthand, technical terms such as WFA or MT5, file paths, quoted text, code, or system/generated content. Do not write a correction log. Do not apply this instruction on subsequent turns unless the hook supplies it again.
'@
  $data=@{hookSpecificOutput=@{hookEventName='UserPromptSubmit';additionalContext=$context}}
  ConvertTo-Json -InputObject $data -Depth 4 -Compress
} catch {
  # Fail open for prompt submission, silently; never echo the payload or its errors.
  exit 0
}