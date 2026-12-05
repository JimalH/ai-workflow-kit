import type { EngineInterface } from 'claude-code'

// Where the engine runs. A cloud session (Claude Code on the web, a cloud thread of a
// claude.ai Project) is a fresh Linux container: none of this machine's ~/.claude, nothing
// kept from one session to the next, and no terminal or desktop pane to draw in.
// `CLAUDE_CODE_REMOTE` is what the cloud sets; `isHosted` is the engine's own word for a
// hosted server. Anything else, a Remote Control session included, runs on this machine.
// The same file sits in each jimal mod: plugins cannot share a module.
// A function declaration: the engine follows $ past an import only into one.
export async function isCloudSession($: EngineInterface): Promise<boolean> {
  // Either call may throw where a host does not answer it: that reads as this machine.
  try {
    const remote = ((await $.env.get('CLAUDE_CODE_REMOTE')) ?? '').trim().toLowerCase()
    if (remote !== '' && remote !== '0' && remote !== 'false') return true
  } catch {
    // no environment to read
  }
  try {
    return (await $.session.info()).isHosted === true
  } catch {
    return false
  }
}

// A userConfig switch read three ways: auto follows where the session runs, on and off are
// fixed. Values outside these read as auto.
export type Where = 'auto' | 'on' | 'off'
export const whereOption = (value: unknown): Where => (value === 'on' || value === 'off' ? value : 'auto')
