import { expect, mock, test } from 'claude-code/testing'
import type { Engine } from 'claude-code/testing'
import type { On } from 'claude-code'
import { diffWords, markChanges } from './register'

const START = Date.parse('2026-10-28T10:00:00Z')
const MIN = 60 * 1000
const BAND_PROPS = { hasSurvey: false, isWorking: false, maxRows: 10, bodyColumns: 120 }
const BAND = { component: 'AbovePrompt', props: BAND_PROPS as never } as const

type World = {
  forks: string[]
  writes: Record<string, string>
  runs: string[][]
  compacts: string[]
  toasts: string[]
  store: Record<string, unknown>
  completions: { system: string; prompt: string }[]
  opens: string[]
  closes: string[]
  submits: { text: string; origin?: unknown }[]
  fills: string[]
  appends: string[]
  // What the mod's own session.compact hook answered, through the desktop's /compact detour.
  compacted: { role: string; text: string }[][]
  release?: () => void
  logs: string[]
  // The arguments of each /compact the mod ran.
  compactArgs: string[]
  // The conversation as `$.session.messages()` reads it; a test may add to it.
  messages: { role: string; text: string }[]
}

// A session in E:\AI workflow on Windows, with the fork, files and commands recorded.
async function session(
  $: Engine,
  on: On,
  opts: { fork?: string; forkReason?: string; skill?: string; weekLeftMs?: number; noUsage?: boolean; weekOnly?: boolean; context?: Record<string, unknown>; cost?: { usd: number }; settings?: Record<string, unknown>; store?: Record<string, unknown>; files?: Record<string, string>; run?: (argv: string[]) => Partial<{ exitCode: number; stdout: string; stderr: string }> | undefined; reply?: string | ((prompt: string, system: string) => string); fail?: boolean; delayMs?: number; coldFork?: boolean; compactOk?: boolean; messages?: { role: string; text: string }[]; refusePluginPrompt?: boolean; refuseFill?: boolean; turnDuringFork?: boolean; desktopCompact?: boolean; env?: Record<string, string> } = {},
) {
  const world: World = { forks: [], writes: { ...opts.files }, runs: [], compacts: [], toasts: [], store: { ...opts.store }, completions: [], opens: [], closes: [], submits: [], fills: [], appends: [], compacted: [], logs: [], compactArgs: [], messages: [...(opts.messages ?? [])] }
  const clock = mock.clock(on, { now: START })
  mock.env(on, { USERPROFILE: 'C:\\Users\\me', ...opts.env })
  on('session.start', async () => ({ cwd: 'E:\\AI workflow' }) as never)
  on('session.root', () => ({ value: 'E:\\AI workflow' }) as never)
  on('session.cwd', () => ({ value: 'E:\\AI workflow' }) as never)
  on('session.id', () => ({ value: 'abcdef1234567890' }) as never)
  on('session.turns', () => ({ value: 3 }) as never)
  on('session.usage', () => ({ value: { startedAt: START, context: opts.context ?? {}, ...(opts.cost ? { cost: opts.cost } : {}), rateLimits: opts.noUsage ? [] : [
    ...(opts.weekOnly ? [] : [{ kind: 'five_hour', percentUsed: 38, resetsAt: new Date(START + 3 * 60 * MIN - 1).toISOString() }]),
    { kind: 'seven_day', percentUsed: 20, resetsAt: new Date(START + (opts.weekLeftMs ?? 4 * 24 * 60 * MIN - 1)).toISOString() },
  ] } }) as never)
  on('model.complete', async (_$, e) => {
    const { system, prompt } = e as { system: string; prompt: string }
    world.completions.push({ system, prompt })
    // A slow model: the clock runs on while the call is out.
    if (opts.delayMs) await clock.advance(opts.delayMs)
    if (opts.fail) return { value: { isAnswered: false, reason: 'api-error', status: 529, error: 'overloaded', usage: {} } } as never
    const text = typeof opts.reply === 'function' ? opts.reply(prompt, system) : (opts.reply ?? prompt)
    return { value: { isAnswered: true, text, usage: {} } } as never
  })
  on('ui.open', (_$, e) => {
    world.opens.push((e as { id: string }).id)
    return { value: { isPlaced: true } } as never
  })
  on('ui.close', (_$, e) => {
    world.closes.push((e as { id: string }).id)
    return { value: undefined } as never
  })
  on('model.fork', async (h$, e) => {
    world.forks.push((e as { prompt: string }).prompt)
    // The person sends another prompt while the note is being written.
    if (opts.turnDuringFork) await (h$.turn as unknown as { start: (e: unknown) => Promise<unknown> }).start({})
    if (opts.forkReason) return { value: { isAnswered: false, reason: opts.forkReason } } as never
    return { value: { isAnswered: true, text: opts.fork ?? 'ok', usage: { input_tokens: 10, output_tokens: 2, cache_read_input_tokens: opts.coldFork ? 0 : 50000, cache_creation_input_tokens: 0 } } } as never
  })
  on('fs.write', (_$, e) => {
    const { path, text } = e as { path: string; text: string }
    // The host may hand paths with either separator.
    world.writes[path.replace(/\\/g, '/')] = text
    return { value: undefined } as never
  })
  on('fs.read', (_$, e) => {
    const path = (e as { path: string }).path.replace(/\\/g, '/')
    if (opts.skill && path.endsWith('/skills/handoff/SKILL.md')) return { value: opts.skill } as never
    return (path in world.writes ? { value: world.writes[path] } : { value: '' }) as never
  })
  // The files written so far, as the directory's listing.
  on('fs.list', (_$, e) => {
    const dir = (e as { path: string }).path.replace(/\\/g, '/').replace(/\/$/, '')
    const entries = Object.keys(world.writes)
      .filter(p => p.startsWith(`${dir}/`) && !p.slice(dir.length + 1).includes('/'))
      .map(p => ({ kind: 'file', name: p.slice(dir.length + 1), mtimeMs: START }))
    return { value: entries } as never
  })
  on('settings.read', () => ({ value: opts.settings ?? {} }) as never)
  on('store.get', (_$, e) => ({ value: world.store[(e as { key: string }).key] }) as never)
  on('store.set', (_$, e) => {
    const { key, value } = e as { key: string; value: unknown }
    world.store[key] = value
    return { value: undefined } as never
  })
  on('process.run', (_$, e) => {
    const argv = (e as { argv: string[] }).argv
    world.runs.push(argv)
    const target = argv[argv.length - 1]?.replace(/\\/g, '/')
    if (target) delete world.writes[target]
    return { value: { exitCode: 0, stdout: '', stderr: '', ...opts.run?.(argv) } } as never
  })
  on('session.compact', (_$, e) => {
    world.compacts.push(String((e as { instructions?: string }).instructions))
    // `compactOk`: the host compacts as asked (the kit has no transcript of its own to do it).
    if (opts.compactOk) return { messages: [{ role: 'user', text: 'compacted', toolUses: [] }] } as never
    // `desktopCompact`: as in the desktop app, a plugin's own compaction is refused (an SDK session).
    if (opts.desktopCompact) return { skip: 'a plugin cannot compact in a headless SDK session' } as never
    return { skip: 'test: no model compaction here' } as never
  })
  // The /compact command: the engine would compact under it. A hooks module may not compact
  // itself, so the test does it (compactNow) while this waits, then lets the command end.
  on('command.run', { command: 'compact' }, async (_h$, e) => {
    world.compactArgs.push(String((e as { args?: string }).args ?? ''))
    await new Promise<void>(resolve => {
      world.release = resolve
    })
    return { value: { text: '' } } as never
  })
  on('session.messages', () => ({ value: world.messages.map(m => ({ ...m, toolUses: [] })) }) as never)
  // Any other tool runs.
  on('tool.call', () => ({ result: 'ran' }) as never)
  on('turn.complete', async () => ({ text: '' }) as never)
  on('turn.start', async (_$, e) => ({ turnId: (e as { turnId?: string }).turnId ?? 't' }) as never)
  on('session.measure', () => ({ changed: ['context'] }) as never)
  on('prompt.submit', (_$, e) => {
    const { text, context, origin } = e as { text: string; context?: readonly string[]; origin?: unknown }
    world.submits.push({ text, origin })
    if (opts.refusePluginPrompt && (origin as { kind?: string } | undefined)?.kind === 'plugin') return { drop: 'test: busy' } as never
    return (context ? { text, context } : { text }) as never
  })
  on('session.append', (_$, e, next) => {
    const content = (e as { message: { content: { text?: string }[] } }).message.content
    world.appends.push(content.map(b => b.text ?? '').join('\n'))
    return next(e)
  })
  on('prompt.fill', (_$, e) => {
    world.fills.push((e as { text: string }).text)
    return { isFilled: !opts.refuseFill, text: '', cursor: 0 } as never
  })
  on('prompt.change', (_$, e) => ({ text: (e as { text: string }).text }) as never)
  on('ui.log', (_$, e) => {
    world.logs.push(String((e as { text: string }).text))
    return { value: undefined } as never
  })
  on('ui.toast', (_$, e) => {
    world.toasts.push(String((e as { text: string }).text))
    return { value: undefined } as never
  })
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return (<Text>below</Text>) as never
  })

  await $.session.start({ source: 'startup', cwd: 'E:\\AI workflow', surface: 'desktop', isInteractive: true } as never)
  return { clock, world }
}

// The engine's side of the desktop's /compact detour: the compaction this mod's hook answers,
// then the command ends. Returns the rows the hook answered with.
async function compactNow($: Engine, world: World): Promise<{ role: string; text: string }[] | undefined> {
  const compact = $.session.compact as unknown as (e: unknown) => Promise<{ messages?: { role: string; text: string }[] }>
  // Only a /compact the mod is waiting on, with the arguments it really gave.
  if (!world.release) throw new Error('no /compact is waiting')
  const args = world.compactArgs[world.compactArgs.length - 1]
  const r = await compact({ trigger: 'manual', instructions: args, messages: [{ role: 'user', text: 'old', toolUses: [] }] })
  if (r.messages) world.compacted.push(r.messages)
  world.release?.()
  world.release = undefined
  return r.messages
}

const answer = ($: Engine) => ($.turn.complete as (e: unknown) => Promise<unknown>)({ reason: 'answer', answer: 'done' })

async function texts($: Engine): Promise<string[]> {
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const found = await ui.findAll({ type: 'Text' })
  const buttons = await ui.findAll({ type: 'Button' })
  // On the desktop the cache dot and its text are one Svg, named by its alt.
  const svgs = await ui.findAll({ type: 'Svg' })
  await ui.unmount()
  return [...found.map(t => t.text), ...buttons.map(b => String(b.props.label)), ...svgs.map(v => String(v.props.alt))]
}

// A switch's state, the label of its On/Off button in the unfolded Details; null when not drawn.
async function stateOf($: Engine, key: string): Promise<unknown> {
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const found = await ui.find({ key })
  await ui.unmount()
  return found ? String(found.props.label).toLowerCase() : null
}

// The props the band hands its middle module; undefined when the middle is not drawn.
async function middleOf($: Engine): Promise<{ list: string; working: string; width: number } | undefined> {
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const found = await ui.find({ key: 'middle' })
  await ui.unmount()
  return found ? (found.props.props as { list: string; working: string; width: number }) : undefined
}

// The texts of the check line under the band's row, in order; undefined when none is drawn.
async function checkLine($: Engine): Promise<{ text: string; color?: unknown; strikethrough?: unknown; dim?: unknown }[] | undefined> {
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const box = await ui.find({ key: 'check' })
  const all = box ? await ui.findAll({ type: 'Text' }) : []
  await ui.unmount()
  if (!box) return undefined
  const texts = all.map(t => ({ text: t.text, color: t.props.color, strikethrough: t.props.strikethrough, dim: t.props.dimColor }))
  const from = texts.findIndex(t => t.text === 'Fix English:')
  return from < 0 ? [] : texts.slice(from)
}

const typed = ($: Engine, text: string) =>
  ($.prompt as unknown as { change: (e: unknown) => Promise<unknown> }).change({ text, cursor: text.length, origin: { kind: 'engine' } })

// Presses a band button; a switch (in the Details) unfolds them first when they are folded.
async function press($: Engine, key: string) {
  let ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  if (key !== 'details' && !(await ui.find({ key }))) {
    await ui.press({ key: 'details' })
    await ui.unmount()
    ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  }
  await ui.press({ key })
  await ui.unmount()
}

test('band: cache countdown changes colour as it runs out', async ($, on) => {
  const { clock } = await session($, on)
  expect(await texts($)).toContain('cache cold')

  // More than half an hour left: warm, no minutes.
  await answer($)
  expect(await texts($)).toContain('cache warm')

  await clock.advance(30 * MIN)
  expect(await texts($)).toContain('cache warm 30m')

  await clock.advance(15 * MIN)
  expect(await texts($)).toContain('cache warm 15m')

  await clock.advance(16 * MIN)
  expect(await texts($)).toContain('cache expired')
})

test('band: session hours and week days left with the usage left', async ($, on) => {
  await session($, on)
  const shown = await texts($)
  expect(shown).toContain('3h')
  expect(shown).toContain('62%')
  expect(shown).toContain('4d')
  expect(shown).toContain('80%')
})

test('band: the week shows hours once less than a day is left', async ($, on) => {
  await session($, on, { weekLeftMs: 19 * 60 * MIN - 1 })
  expect(await texts($)).toContain('19h')
})

// Fix English starts on by default (0.14.1); these tests are about the band with it off.
const OFF = { options: { fixEnglish: 'off' } }

test('band: Details folded draws no switch; unfolded, each is an On/Off button, and Keep warm and Auto-handoff exclude each other', OFF, async ($, on) => {
  const { world } = await session($, on)
  expect(await stateOf($, 'keep-warm')).toBeNull()
  expect(await texts($)).toContain('Details ▾')

  await press($, 'details')
  expect(await stateOf($, 'keep-warm')).toBe('off')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
  expect(await stateOf($, 'fix-english')).toBe('off')
  expect(await stateOf($, 'shape-prompt')).toBe('off')
  expect(world.store.details).toBe(true)

  await press($, 'keep-warm')
  expect(await stateOf($, 'keep-warm')).toBe('on')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
  await press($, 'auto-handoff')
  expect(await stateOf($, 'auto-handoff')).toBe('on')
  expect(await stateOf($, 'keep-warm')).toBe('off')

  // The prompt switches are kept in the store; In reply and In pane sit under Fix English.
  await press($, 'fix-english')
  expect(world.store.prompt).toEqual({ fixEnglish: true, inReply: true, inPane: true, shapePrompt: false })
  expect(world.closes).toEqual([])
  await press($, 'in-pane')
  expect(world.store.prompt).toEqual({ fixEnglish: true, inReply: true, inPane: false, shapePrompt: false })
  // Turning In pane off closes the Prompt check pane already open; so does Fix English off.
  expect(world.closes).toEqual(['jimal-session-check'])
  await press($, 'in-pane')
  expect(world.closes).toEqual(['jimal-session-check'])
  await press($, 'fix-english')
  expect(world.closes).toEqual(['jimal-session-check', 'jimal-session-check'])
  await press($, 'fix-english')

  await press($, 'details')
  expect(await stateOf($, 'keep-warm')).toBeNull()
  expect(world.store.details).toBe(false)
})

test('keep warm: refreshes the cache 59 minutes after the last answer', async ($, on) => {
  const { clock, world } = await session($, on)
  await answer($)
  await press($, 'keep-warm')

  await clock.advance(58 * MIN)
  expect(world.forks).toHaveLength(0)
  await clock.advance(1 * MIN + 2000)
  expect(world.forks).toHaveLength(1)
  // Refreshed: a full hour again (no minutes shown above half an hour); the middle lists the switch.
  const shown = await texts($)
  expect(shown).toContain('cache warm')
  expect((await middleOf($))?.list).toContain('Keep warm')
  expect(await stateOf($, 'keep-warm')).toBe('on')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
})

test('auto-handoff: writes a note in the last minute; a compaction refused is said, and the note is kept', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.' })
  await answer($)
  await press($, 'auto-handoff')

  await clock.advance(59 * MIN + 2000)
  const paths = Object.keys(world.writes)
  expect(paths).toHaveLength(1)
  expect(paths[0]).toMatch(/^C:\/Users\/me\/\.claude\/handoffs\/E--AI-workflow\/\d{8}-\d{6}-abcdef12\.md$/)
  expect(world.forks[0]).toContain('handover note')

  // The kit has no transcript for a compaction to read, so it refuses one: the band and a
  // toast say the note was not applied (the compaction's answer is tested below).
  expect((await middleOf($))?.working).toContain('note not applied')
  expect(world.toasts.some(t => t.startsWith('Handover note saved, but not applied:'))).toBe(true)

  // Not applied, the note is not used up by the next prompt: kept for a new conversation.
  await clock.advance(2 * MIN)
  await $.prompt.submit({ text: 'What next?' } as never)
  expect(world.runs.some(argv => argv.includes('del'))).toBe(false)
  expect(Object.keys(world.writes)).toHaveLength(1)
})

test('handoff-now: writes the note on demand, then applies it once the command has ended', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.' })
  await answer($)
  const out = (await $.command.run({ command: 'handoff-now' } as never)) as { text: string }
  expect(Object.keys(world.writes)).toHaveLength(1)
  expect(out.text).toMatch(/^Handover note saved to .*; it replaces the old context once this command ends/)
  // Not under the command: the compaction is asked for after it.
  expect(world.toasts).toHaveLength(0)
  await clock.advance(2000)
  expect(world.toasts.some(t => t.startsWith('Handover note saved, but not applied:'))).toBe(true)
})

test('handoff-now: a resumed conversation with nothing to write from says so', async ($, on) => {
  await session($, on, { forkReason: 'nothing-to-fork' })
  const out = (await $.command.run({ command: 'handoff-now' } as never)) as { text: string }
  expect(out.text).toContain('needs one message first')
})

test('the note prompt leaves out the skill\'s saving step, which the fork cannot do', async ($, on) => {
  const { world } = await session($, on, { skill:
    '---\nname: handoff\n---\n\nWrite a handover note.\n\nRules:\n- Facts only.\n\nWhen invoked by hand (not by the jimal-session mod), also save the note with the Write tool.\n' })
  await answer($)
  await $.command.run({ command: 'handoff-now' } as never)
  expect(world.forks[0]).toContain('Facts only.')
  expect(world.forks[0]).not.toContain('Write tool')
})

test('compaction: the marked one is answered with the note, any other goes on', async ($, on) => {
  const { world } = await session($, on)
  const compact = $.session.compact as unknown as (e: unknown) => Promise<{ messages?: { role: string; text: string }[]; skip?: string }>

  const marked = await compact({ trigger: 'plugin', instructions: 'jimal-session: handover note\n## Goal\nShip it.', messages: [{ role: 'user', text: 'old', toolUses: [] }] })
  expect(marked.messages?.map(m => m.role)).toEqual(['user', 'assistant'])
  expect(marked.messages?.[0]?.text).toContain('## Goal\nShip it.')
  expect(world.compacts).toHaveLength(0)

  await compact({ trigger: 'manual', instructions: 'keep the API notes', messages: [{ role: 'user', text: 'old', toolUses: [] }] })
  expect(world.compacts).toEqual(['keep the API notes'])
})

test('band: a narrow window drops the figures one by one, the buttons stay', OFF, async ($, on) => {
  await session($, on)
  const shownAt = async (bodyColumns: number) => {
    const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', component: 'AbovePrompt', props: { ...BAND_PROPS, bodyColumns } as never })
    const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
    const switches = await ui.find({ key: 'details' })
    await ui.unmount()
    return { texts, hasSwitches: switches !== undefined }
  }
  const wide = await shownAt(140)
  expect(wide.texts).toContain('3h')
  expect(wide.texts).toContain('4d')
  expect(wide.hasSwitches).toBe(true)

  const medium = await shownAt(60)
  expect(medium.texts).toContain('3h')
  expect(medium.texts).not.toContain('4d')
  expect(medium.hasSwitches).toBe(true)

  const narrow = await shownAt(50)
  expect(narrow.texts).not.toContain('3h')
  expect(narrow.hasSwitches).toBe(true)
})

test('band: the middle module gets the switches that are on, and the working line while a feature works', async ($, on) => {
  await session($, on, { delayMs: 2500, store: { prompt: { fixEnglish: true, inReply: true, inPane: true, shapePrompt: false } } })
  expect((await middleOf($))?.list).toBe('● Fix English  ● In reply  ● In pane')
  await press($, 'auto-handoff')
  const idle = await middleOf($)
  expect(idle?.list).toBe('● Auto-handoff  ● Fix English  ● In reply  ● In pane')
  expect(idle?.working).toBe('')
  // The module measures its own columns (width 0): the slot grows into the row's spare room.
  expect(idle?.width).toBe(0)

  // While Fix English works, its own line stands in the middle, counted.
  const pending = $.prompt.submit({ text: 'please fix teh header of the page' } as never)
  expect((await middleOf($))?.working).toMatch(/^◷ Fix English · checking… \ds$/)
  await pending
  expect((await middleOf($))?.working).toBe('')
})

test('usage: an empty reading keeps the last one', async ($, on) => {
  await session($, on)
  expect(await texts($)).toContain('62%')
  // A measure with no windows (a reload, the first answer not in yet) leaves them as they were.
  await ($.session.measure as unknown as (e: unknown) => Promise<unknown>)({ context: {}, rateLimits: [], changed: ['context'] })
  expect(await texts($)).toContain('62%')
})

test('usage: with no reading yet, the band shows a grey cold cache and no usage', async ($, on) => {
  await session($, on, { noUsage: true })
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const found = await ui.findAll({ type: 'Text' })
  const svgs = await ui.findAll({ type: 'Svg' })
  await ui.unmount()
  const texts = found.map(t => t.text)
  // The desktop draws the dot and its text as one grey Svg.
  const cache = svgs.find(v => v.props.alt === 'cache cold')
  expect(cache).toBeDefined()
  expect(String(cache?.props.source)).toContain('fill="#8a8f8c"')
  expect(texts.some(t => t.includes('%') || t === '—')).toBe(false)
})

test('compaction: a note in Chinese is framed and acknowledged in Chinese', async ($, on) => {
  await session($, on)
  const compact = $.session.compact as unknown as (e: unknown) => Promise<{ messages?: { role: string; text: string }[] }>
  const marked = await compact({ trigger: 'plugin', instructions: 'jimal-session: handover note\n## Goal\n检查重复。', messages: [] })
  expect(marked.messages?.[0]?.text).toContain('请从这份笔记继续，并用中文回复')
  expect(marked.messages?.[1]?.text).toBe('好的，我会按这份交接笔记继续。')
})

test('compaction: a bare /compact with the short mark and no note waiting goes on to the engine', async ($, on) => {
  const { world } = await session($, on)
  const compact = $.session.compact as unknown as (e: unknown) => Promise<unknown>
  await compact({ trigger: 'manual', instructions: 'jimal-session handoff', messages: [{ role: 'user', text: 'old', toolUses: [] }] })
  expect(world.compacts).toEqual(['jimal-session handoff'])
})

test('idle compaction: asked once; Turn off writes the setting and keeps the answer', async ($, on) => {
  const { world } = await session($, on, { files: { 'C:/Users/me/.claude/settings.json': '{\n  "tui": "fullscreen"\n}\n' } })
  expect(await texts($)).toContain('Turn off')
  await press($, 'idle-off')
  expect(await texts($)).not.toContain('Turn off')
  expect(JSON.parse(world.writes['C:/Users/me/.claude/settings.json']!)).toEqual({ tui: 'fullscreen', idleCompaction: false })
  expect(world.store.idleCompaction).toBe('off')
  expect(world.toasts.some(t => t.startsWith('"idleCompaction": false written'))).toBe(true)
})

test('idle compaction: Keep on only keeps the answer; an answer or a setting already off means no question', async ($, on) => {
  const { world } = await session($, on)
  await press($, 'idle-keep')
  expect(await texts($)).not.toContain('Keep on')
  expect(world.store.idleCompaction).toBe('keep')
  expect(Object.keys(world.writes)).toHaveLength(0)
})

test('idle compaction: no question with the setting already off, or once answered', async ($, on) => {
  await session($, on, { settings: { idleCompaction: false }, store: {} })
  expect(await texts($)).not.toContain('Keep on')
})

test('idle compaction: no question once answered on this machine', async ($, on) => {
  await session($, on, { store: { idleCompaction: 'keep' } })
  expect(await texts($)).not.toContain('Keep on')
})

test('handoff all: one press leaves a request; this session answers it after its turn, once', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.' })
  await answer($)
  await press($, 'handoff-all')
  expect(world.writes['C:/Users/me/.claude/handoffs/handoff-all.request']).toBe(`${START}\n`)
  expect(world.forks).toHaveLength(0)
  await clock.advance(6000)
  expect(world.forks).toHaveLength(1)
  expect(Object.keys(world.writes).filter(p => p.endsWith('.md'))).toHaveLength(1)
  // The same request is not answered twice.
  await clock.advance(10_000)
  expect(world.forks).toHaveLength(1)
})

test('handoff all: a request older than this session is left alone', async ($, on) => {
  const { clock, world } = await session($, on, { fork: 'note', files: { 'C:/Users/me/.claude/handoffs/handoff-all.request': `${START - 1}\n` } })
  await answer($)
  await clock.advance(6000)
  expect(world.forks).toHaveLength(0)
})

test('a new note deletes every older one this session wrote, including one a plugin reload forgot', async ($, on) => {
  const dir = 'C:/Users/me/.claude/handoffs/E--AI-workflow'
  const { world } = await session($, on, {
    fork: '## Goal\nShip the band.',
    files: { [`${dir}/20261027-090000-abcdef12.md`]: '## Goal\nold', [`${dir}/20261027-100000-ffffffff.md`]: '## Goal\nanother session' },
  })
  await answer($)
  await $.command.run({ command: 'handoff-now' } as never)
  const left = Object.keys(world.writes).filter(p => p.startsWith(dir))
  expect(left).toHaveLength(2)
  expect(left).toContain(`${dir}/20261027-100000-ffffffff.md`)
  expect(left.some(p => p.endsWith('-abcdef12.md') && !p.includes('20261027-090000'))).toBe(true)
})

const submit = ($: Engine, text: string) => $.prompt.submit({ text } as never) as Promise<{ text?: string; context?: readonly string[]; drop?: string }>
const PROMPT_ON = { fixEnglish: false, inReply: true, inPane: true, shapePrompt: false }

test('diff: a misspelt word is removed and its correction added; spacing and lines stay', () => {
  expect(markChanges(diffWords('fix the typo in teh header', 'fix the typo in the header'))).toBe('fix the typo in ~~teh~~ **the** header')
  expect(markChanges(diffWords('it dont work', 'it does not work'))).toBe('it ~~dont~~ **does not** work')
  expect(markChanges(diffWords('add tests\nthen ship', 'add tests\nthen ship it'))).toBe('add tests\nthen ship **it**')
  expect(diffWords('same text', 'same text')).toEqual([{ kind: 'same', text: 'same text' }])
})

test('diff: a sentence start\'s capital and a closing full stop are corrected without a mark', () => {
  expect(markChanges(diffWords('looks good now, help me push it', 'Looks good now. Help me push it.'))).toBe('Looks good ~~now,~~ **now.** Help me push it.')
  expect(markChanges(diffWords('one more fix, Ask it to ignore teh case', 'one more fix, ask it to ignore the case.'))).toBe('one more fix, ask it to ignore ~~teh~~ **the** case.')
  expect(markChanges(diffWords('see github', 'See GitHub.'))).toBe('See GitHub.')
  expect(diffWords('ok...', 'ok.').some(s => s.kind !== 'same')).toBe(true)
  expect(diffWords('it works', 'It works.').every(s => s.kind === 'same')).toBe(true)
})

test('diff: a missing word is added on its own, and each misspelt word sits next to its correction', () => {
  expect(markChanges(diffWords('help me push it github', 'help me to push it to GitHub'))).toBe('help me **to** push it **to** GitHub')
  expect(markChanges(diffWords('fix it with add new word', 'fix it by adding a new word'))).toBe('fix it ~~with~~ **by** ~~add~~ **adding** **a** new word')
  expect(markChanges(diffWords('missing ward need a different way', 'a missing word needs a different way'))).toBe('**a** missing ~~ward~~ **word** ~~need~~ **needs** a different way')
  expect(markChanges(diffWords('I went store yesterday', 'I went to the store yesterday'))).toBe('I went **to the** store yesterday')
  expect(markChanges(diffWords('it dont work', 'it does not work'))).toBe('it ~~dont~~ **does not** work')
})

test('fix English: a prompt whose only changes are minor gets no check', async ($, on) => {
  const { world } = await session($, on, { reply: () => 'Please push the branch to the remote.', store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const out = await submit($, 'please push the branch to the remote')
  expect(out.context).toBeUndefined()
  expect(world.opens).toEqual([])
})

test('fix English: a prompt the person did not type (a task notification, a peer message) is not checked, shaped or logged', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true, shapePrompt: true } } })
  const notice = '<task-notification>\n<summary>Background command fixed teh header and exited with code 0</summary>\n</task-notification>'
  // By the engine's stamp, and by the tag alone when nothing was stamped.
  const stamped = await ($.prompt.submit({ text: 'the agent fixed teh header of the page', origin: { kind: 'task-notification' } } as never) as ReturnType<typeof submit>)
  const tagged = await submit($, notice)
  const peer = await ($.prompt.submit({ text: 'please fix teh header of the page', origin: { kind: 'peer' } } as never) as ReturnType<typeof submit>)
  for (const out of [stamped, tagged, peer]) expect(out.context).toBeUndefined()
  expect(tagged.text).toBe(notice)
  expect(world.completions).toEqual([])
  expect(world.opens).toEqual([])
  expect(Object.keys(world.writes).filter(p => p.endsWith('english-log.md'))).toEqual([])
  // What the person typed is still checked, and told that the check is for this prompt alone.
  const mine = await ($.prompt.submit({ text: 'please fix teh header of the page', origin: { kind: 'composer' } } as never) as ReturnType<typeof submit>)
  expect(mine.context?.[0]).toContain('~~teh~~ **the**')
  expect(mine.context?.[0]).toContain('this one prompt only')
})

test('fix English: the corrections ride as context and open the pane, coloured; a right prompt does neither', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const out = await submit($, 'please fix teh header of the page')
  expect(out.text).toBe('please fix teh header of the page')
  expect(out.context?.[0]).toContain('~~teh~~ **the**')
  expect(out.context?.[0]).toContain('**Prompt check**')
  expect(world.opens).toEqual(['jimal-session-check'])
  expect(world.completions[0]?.system).toMatch(/English tutor/)
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', component: 'Pane', requestId: 'jimal-session-check', props: {} as never })
  const pane = (await ui.findAll({ type: 'Text' })).map(t => ({ text: t.text, color: t.props.color, strikethrough: t.props.strikethrough }))
  await ui.unmount()
  expect(pane.find(t => t.text === 'teh')).toMatchObject({ color: '#e0846b', strikethrough: true })
  expect(pane.find(t => t.text === 'the')).toMatchObject({ color: '#4caf6e' })

  const right = await submit($, 'please fix the header of the page')
  expect(right.context).toBeUndefined()
  expect(world.opens).toHaveLength(1)
})

test('fix English, In reply: the review rides as hidden context with the instruction to come before any tool call; a tool call before the block is refused once', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const out = await submit($, 'please fix teh header of the page')
  // The person's words go as typed; the review rides beside them, unseen.
  expect(out.text).toBe('please fix teh header of the page')
  expect(out.context?.[0]).toContain('as text before any tool call')
  const bash = (input: object = {}) => $.tool.call({ tool: 'Bash', input: { command: 'ls' }, ...input } as never) as Promise<{ deny?: string; result?: unknown }>
  // The model goes for a tool first: refused, with the reason.
  const first = await bash()
  expect(first.deny).toContain('Prompt check')
  // Refused once only: the next call goes through, whatever the model did.
  expect((await bash()).result).toBe('ran')
  // A subagent's calls are never held.
  expect((await bash({ agentId: 'sub1' })).result).toBe('ran')
})

test('fix English, In reply: a reply that wrote the block first goes on to its tools; after the turn, no hold', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const bash = () => $.tool.call({ tool: 'Bash', input: { command: 'ls' } } as never) as Promise<{ deny?: string; result?: unknown }>
  await submit($, 'please fix teh header of the page')
  world.messages.push({ role: 'user', text: 'please fix teh header of the page' }, { role: 'assistant', text: '**Prompt check**\n\nplease fix ~~teh~~ **the** header\n\n---' })
  expect((await bash()).result).toBe('ran')
  // A prompt with nothing to correct, or the turn over: no hold.
  await answer($)
  await submit($, 'please fix teh header of the footer')
  await answer($)
  expect((await bash()).result).toBe('ran')
  await submit($, 'please fix the header of the page')
  expect((await bash()).result).toBe('ran')
})

const LOG = 'C:/Users/me/.claude/jimal-session/english-log.md'

test('fix English, tutor: why each error was fixed and more natural phrasings ride with the corrections, fill the pane and go into the mistake log', async ($, on) => {
  const tutor = JSON.stringify({
    corrected: 'I used to get nearly 500 Mbps before.',
    why: [{ from: 'get', to: 'used to get', why: '过去常发生、现在不再的事用 used to + 动词原形' }, { from: 'Github', to: 'GitHub', why: '大小写' }],
    natural: [{ from: 'I get nearly 500 Mbps before', to: 'I used to get nearly 500 Mbps', why: 'before 和 used to 重复' }],
  })
  const { world } = await session($, on, { reply: tutor, store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const out = await submit($, 'I get nearly 500 Mbps before')
  expect(out.text).toBe('I get nearly 500 Mbps before')
  const ctx = out.context?.[0] ?? ''
  expect(ctx).toContain('I **used to** get nearly 500 Mbps before.')
  expect(ctx).toContain('**为什么**\n- *get* → *used to get*：过去常发生、现在不再的事用 used to + 动词原形')
  expect(ctx).not.toContain('大小写')
  expect(ctx).toContain('**更自然的说法**\n- "I get nearly 500 Mbps before" → "I used to get nearly 500 Mbps"：before 和 used to 重复')
  expect(world.completions[0]?.system).toMatch(/Never correct or mention: capitalisation/)

  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', component: 'Pane', requestId: 'jimal-session-check', props: {} as never })
  const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
  await ui.unmount()
  expect(texts).toContain('为什么')
  expect(texts).toContain('更自然的说法')

  const log = world.writes[LOG] ?? ''
  expect(log.startsWith('# Fix English 错题本\n\n## ')).toBe(true)
  expect(log).toContain('- 原文：I get nearly 500 Mbps before')
  expect(log).toContain('- 改正：I **used to** get nearly 500 Mbps before.')
  expect(log).toContain('- 为什么：*get* → *used to get*：')
  expect(log).toContain('- 更自然：“I get nearly 500 Mbps before” → “I used to get nearly 500 Mbps”：')

  // A second entry goes after the first.
  await submit($, 'I get nearly 400 Mbps before')
  expect((world.writes[LOG] ?? '').match(/^## /gm)).toHaveLength(2)
})

test('fix English, tutor: a correct but unnatural prompt gets only the natural phrasing; capitalisation alone gets nothing', async ($, on) => {
  const { world } = await session($, on, {
    reply: p =>
      p.startsWith('can you')
        ? JSON.stringify({ corrected: p, why: [], natural: [{ from: 'compare it, with pros and cons', to: 'compare it and list the pros and cons', why: '两个 with 连用不自然' }] })
        : JSON.stringify({ corrected: 'Please check the KC strategy on GitHub', why: [], natural: [] }),
    store: { prompt: { ...PROMPT_ON, fixEnglish: true } },
  })
  const natural = await submit($, 'can you compare it, with pros and cons')
  expect(natural.context?.[0]).toContain('**更自然的说法**')
  expect((natural.context?.[0] ?? '').split('Do not comment on the review.')[1]).not.toContain('~~')
  const caps = await submit($, 'please check the kc strategy on github')
  expect(caps.context).toBeUndefined()
  expect((world.writes[LOG] ?? '').match(/^## /gm)).toHaveLength(1)
})

test('english review: an empty log says so; otherwise the log is summarised and its path given', async ($, on) => {
  const { world } = await session($, on, { reply: (p, system) => (/mistake log/.test(system) ? '## 常见错误\n- 时态：used to' : p) })
  const empty = (await $.command.run({ command: 'english-review' } as never)) as { text: string }
  expect(empty.text).toMatch(/^The mistake log is empty so far/)
  expect(world.completions).toHaveLength(0)
  world.writes[LOG] = '# Fix English 错题本\n\n## 2026-11-10 23:00\n\n- 原文：I get 500 before\n'
  const review = (await $.command.run({ command: 'english-review' } as never)) as { text: string }
  expect(review.text).toContain('## 常见错误')
  expect(review.text).toContain('english-log.md')
  expect(world.completions[0]?.prompt).toContain('I get 500 before')
})

test('fix English: In reply off keeps the context out, In pane off keeps the pane shut; both off, no call; a Chinese or short prompt is not checked', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true, inReply: false } } })
  const out = await submit($, 'please fix teh header of the page')
  expect(out.context).toBeUndefined()
  expect(world.opens).toEqual(['jimal-session-check'])
  await press($, 'in-pane')
  await submit($, 'please fix teh header of the page')
  await submit($, '把这个标题改一下')
  await submit($, 'fix header')
  expect(world.completions).toHaveLength(1)
})

test('fix English: a failed call lets the prompt through with a toast', async ($, on) => {
  const { world } = await session($, on, { fail: true, store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const out = await submit($, 'please fix the header of the page')
  expect(out.text).toBe('please fix the header of the page')
  expect(out.context).toBeUndefined()
  expect(world.toasts[0]).toMatch(/^Fix English: API error 529/)
})

test('shape prompt: the prompt goes as typed, the arranged version beside it', async ($, on) => {
  const { world } = await session($, on, { reply: '**Tasks**\n1. make teh page faster\n\n**Context**\nit is slow', store: { prompt: { ...PROMPT_ON, shapePrompt: true } } })
  const out = await submit($, 'make teh page faster, it is slow')
  expect(out.drop).toBeUndefined()
  expect(out.text).toBe('make teh page faster, it is slow')
  expect(out.context?.[0]).toContain('arranged the prompt above into sections')
  expect(out.context?.[0]).toContain('**Tasks**\n1. make teh page faster\n\n**Context**\nit is slow')
  expect(world.completions).toHaveLength(1)
  expect(world.completions[0]?.system).toMatch(/extractive organiser/)
})

test('shape prompt with Fix English on: both run, the corrections first and the arrangement after', async ($, on) => {
  const shaped = '**Tasks**\n1. make teh page faster\n\n**Context**\nit is slow'
  const { world } = await session($, on, { reply: (p, system) => (/extractive organiser/.test(system) ? shaped : p.replace('teh', 'the')), store: { prompt: { ...PROMPT_ON, fixEnglish: true, shapePrompt: true } } })
  const out = await submit($, 'make teh page faster, it is slow')
  expect(out.text).toBe('make teh page faster, it is slow')
  expect(out.context).toHaveLength(2)
  expect(out.context?.[0]).toContain('~~teh~~ **the**')
  expect(out.context?.[1]).toContain('arranged the prompt above into sections')
  expect(world.completions.map(c => (/extractive organiser/.test(c.system) ? 'shape' : 'fix'))).toEqual(['fix', 'shape'])
  expect(world.opens).toEqual(['jimal-session-check'])
})

test('shape prompt with Fix English on: a prompt the organiser gives back unchanged still gets its corrections', async ($, on) => {
  const { world } = await session($, on, { reply: (p, system) => (/extractive organiser/.test(system) ? p : p.replace('teh', 'the')), store: { prompt: { ...PROMPT_ON, fixEnglish: true, shapePrompt: true } } })
  const out = await submit($, 'now make teh footer faster too')
  expect(out.text).toBe('now make teh footer faster too')
  expect(out.context).toHaveLength(1)
  expect(out.context?.[0]).toContain('~~teh~~ **the**')
  expect(world.completions).toHaveLength(2)
})

test('shape prompt: a reply with no heading or list, or padded past the original, sends the prompt alone', async ($, on) => {
  const { world } = await session($, on, { reply: p => (p.startsWith('pad') ? `**Tasks**\n1. ${p}\n\n**Context**\n${'x'.repeat(400)}` : `Sure. ${p}`), store: { prompt: { ...PROMPT_ON, shapePrompt: true } } })
  const plain = await submit($, 'make the page faster, it is slow')
  expect(plain.text).toBe('make the page faster, it is slow')
  expect(plain.context).toBeUndefined()
  const padded = await submit($, 'pad the page faster, it is slow')
  expect(padded.text).toBe('pad the page faster, it is slow')
  expect(padded.context).toBeUndefined()
  expect(world.completions).toHaveLength(2)
  expect(world.toasts).toHaveLength(0)
})

test('shape prompt: a Chinese prompt is shaped too; a failed call sends it as typed with a toast in Chinese; a few characters go as they are', async ($, on) => {
  const { world } = await session($, on, { fail: true, store: { prompt: { ...PROMPT_ON, shapePrompt: true } } })
  const out = await submit($, '帮我把页面改快一点')
  expect(out.text).toBe('帮我把页面改快一点')
  expect(out.context).toBeUndefined()
  expect(world.toasts[0]).toMatch(/^整理失败/)
  await submit($, '继续')
  expect(world.completions).toHaveLength(1)
})

test('prompt features: a command passes untouched, and a loaded handover note is not shaped', async ($, on) => {
  const dir = 'C:/Users/me/.claude/handoffs/E--AI-workflow'
  const { world } = await session($, on, { reply: 'Goal: x', store: { prompt: { ...PROMPT_ON, shapePrompt: true } }, files: { [`${dir}/20261027-100000-ffffffff.md`]: '## Goal\nShip it.' } })
  await $.prompt.submit({ text: '/compact', command: { name: 'compact' } } as never)
  expect(world.completions).toHaveLength(0)
})

test('shape prompt: an aside the model gives back unchanged, or answers with an explanation, goes as typed', async ($, on) => {
  const { world } = await session($, on, { reply: p => (p === '我看看，等等' ? '这条消息没有任务，无法整理。' : p), store: { prompt: { ...PROMPT_ON, shapePrompt: true } } })
  const aside = await submit($, '我看看，等等')
  expect(aside.text).toBe('我看看，等等')
  expect(aside.context).toBeUndefined()
  const same = await submit($, 'make the page faster, it is slow')
  expect(same.text).toBe('make the page faster, it is slow')
  expect(world.toasts).toHaveLength(0)
})

test('fix English, live: the draft is checked 900 ms after the last change and the corrections drawn under the row; sent, the check is reused and dimmed', async ($, on) => {
  const { clock, world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  await typed($, 'please fix teh')
  await clock.advance(500)
  await typed($, 'please fix teh header of the page')
  await clock.advance(500)
  expect(world.completions).toHaveLength(0)
  await clock.advance(500)
  expect(world.completions).toHaveLength(1)
  const line = await checkLine($)
  expect(line?.find(t => t.text === 'teh')).toMatchObject({ color: '#e0846b', strikethrough: true })
  expect(line?.find(t => t.text === 'the')).toMatchObject({ color: '#4caf6e' })

  // Enter: no second call, the corrections ride as context, and the line goes dim.
  const out = await submit($, 'please fix teh header of the page')
  expect(world.completions).toHaveLength(1)
  expect(out.context?.[0]).toContain('~~teh~~ **the**')
  expect((await checkLine($))?.[0]).toMatchObject({ text: 'Fix English:', dim: true })

  // A right draft says so; a Chinese one clears the line.
  await typed($, 'please fix the header of the page')
  await clock.advance(1000)
  expect((await checkLine($))?.some(t => t.text === 'no issues')).toBe(true)
  await typed($, '把标题改一下')
  expect(await checkLine($)).toBeUndefined()
})

test('fix English, live: with In pane off the line under the row is not drawn; the check still runs and rides In reply', async ($, on) => {
  const { clock, world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true, inReply: true, inPane: false } } })
  await typed($, 'please fix teh header of the page')
  await clock.advance(1000)
  expect(world.completions).toHaveLength(1)
  expect(await checkLine($)).toBeUndefined()
  const out = await submit($, 'please fix teh header of the page')
  expect(world.completions).toHaveLength(1)
  expect(out.context?.[0]).toContain('~~teh~~ **the**')
  expect(await checkLine($)).toBeUndefined()
})

test('fix English, live: a task notification put back into the box is not checked, alone or after a preamble; the person\'s next draft is', async ($, on) => {
  const { clock, world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const notice = '<task-notification>\n<summary>Agent fixed teh header and is waiting on its own background work</summary>\n</task-notification>'
  await typed($, notice)
  await clock.advance(1500)
  expect(world.completions).toHaveLength(0)
  expect(await checkLine($)).toBeUndefined()
  await typed($, `[SYSTEM NOTIFICATION - NOT USER INPUT]\nThis is an automated background-task event about teh header.\n${notice}`)
  await clock.advance(1500)
  expect(world.completions).toHaveLength(0)
  expect(await checkLine($)).toBeUndefined()
  // Sent from the box as it stands, it goes untouched too.
  const sent = await submit($, `a queued note about teh header of the page\n${notice}`)
  expect(sent.context).toBeUndefined()
  expect(world.completions).toHaveLength(0)
  // What the person types next is checked as before.
  await typed($, 'please fix teh header of the page')
  await clock.advance(1000)
  expect(world.completions).toHaveLength(1)
  expect((await checkLine($))?.find(t => t.text === 'teh')).toMatchObject({ strikethrough: true })
})

test('shape prompt: a prompt ending in ++ is shaped with the switch off, and the mark is dropped', async ($, on) => {
  const { world } = await session($, on, { reply: '1. make the page faster\n2. it is slow', store: { prompt: { ...PROMPT_ON } } })
  const plain = await submit($, 'make the page faster, it is slow')
  expect(plain.text).toBe('make the page faster, it is slow')
  expect(world.completions).toHaveLength(0)
  const marked = await submit($, 'make the page faster, it is slow ++')
  expect(marked.text).toBe('make the page faster, it is slow')
  expect(marked.context?.[0]).toContain('1. make the page faster\n2. it is slow')
  expect(marked.context?.[0]).not.toContain('++')
  expect(world.completions[0]?.prompt).toBe('make the page faster, it is slow')
})

// Three hours of ticks: longer than the default budget.
test('keep warm: turns itself off after its window, and when a ping finds the cache cold', { timeoutMs: 20000 }, async ($, on) => {
  const { clock, world } = await session($, on)
  await answer($)
  await press($, 'keep-warm')
  expect(await stateOf($, 'keep-warm')).toBe('on')
  // Two pings in, the window (3 hours) runs out.
  await clock.advance(59 * MIN + 2000)
  await clock.advance(59 * MIN + 2000)
  expect(world.forks).toHaveLength(2)
  await clock.advance(62 * MIN)
  expect(await stateOf($, 'keep-warm')).toBe('off')
  expect(world.toasts.some(t => t.startsWith('Keep warm off: its 3 hours are up'))).toBe(true)
})

test('keep warm: a ping that read no cache turns it off with a toast', async ($, on) => {
  const { clock, world } = await session($, on, { coldFork: true })
  await answer($)
  await press($, 'keep-warm')
  await clock.advance(59 * MIN + 2000)
  expect(world.forks).toHaveLength(1)
  expect(await stateOf($, 'keep-warm')).toBe('off')
  expect(world.toasts.some(t => t.startsWith('Keep warm off: the cache was already cold'))).toBe(true)
})

test('details: no button carries a hotkey (the band must be focused first, so a click is simpler)', async ($, on) => {
  await session($, on)
  await press($, 'details')
  const byKey = async (key: string) => {
    const ui2 = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
    const b = await ui2.find({ key })
    await ui2.unmount()
    return b?.props.hotkey
  }
  for (const key of ['handoff-all', 'details', 'keep-warm', 'auto-handoff', 'auto-compact', 'fix-english', 'in-reply', 'in-pane', 'shape-prompt']) {
    expect(await byKey(key)).toBeUndefined()
  }
})

// ---------------------------------------------------------------------------
// Auto-compact

const BIG = { tokens: 300000, window: 1000000, percent: 30 }
const compactTool = async ($: Engine, input: Record<string, unknown> = {}) =>
  String(((await $.tool.call({ tool: 'mcp__jimal-session__compact_context', ...input } as never)) as { result: string }).result)
const WORK = [
  { role: 'user', text: 'fix the cron parser so */10000 is accepted' },
  { role: 'assistant', text: 'Fixed and committed; all 55 tests pass.' },
]
const typePrompt = async ($: Engine, text: string, extra: Record<string, unknown> = {}) =>
  (await $.prompt.submit({ text, origin: { kind: 'composer' }, ...extra } as never)) as { text: string; context?: string[]; drop?: string }
const sentAgain = (world: World) => world.submits.filter(s => (s.origin as { kind?: string } | undefined)?.kind === 'plugin')

test('auto-handoff: off by default; the person\'s switch is kept across sessions, Keep warm\'s turning it off is not', async ($, on) => {
  const { world } = await session($, on)
  await press($, 'details')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
  await press($, 'auto-handoff')
  expect(world.store.autoHandoff).toBe(true)
  // Keep warm turns Auto-handoff off for this session; the kept choice stays on.
  await press($, 'keep-warm')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
  expect(world.store.autoHandoff).toBe(true)
})

test('auto-handoff: a session starts with the switch as kept', async ($, on) => {
  await session($, on, { store: { autoHandoff: true } })
  await press($, 'details')
  expect(await stateOf($, 'auto-handoff')).toBe('on')
})

// A cloud session: its container starts with an empty store, and the options set the start.
const CLOUD = { CLAUDE_CODE_REMOTE: 'true' }

test('cloud: Auto-compact and Auto-handoff start on where nothing is kept', async ($, on) => {
  await session($, on, { env: CLOUD })
  await press($, 'details')
  expect(await stateOf($, 'auto-compact')).toBe('on')
  expect(await stateOf($, 'auto-handoff')).toBe('on')
})

test('cloud: a choice kept on the machine wins over the start the options give', async ($, on) => {
  await session($, on, { env: CLOUD, store: { autoHandoff: false, autoCompact: false } })
  await press($, 'details')
  expect(await stateOf($, 'auto-compact')).toBe('off')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
})

test("options: off keeps a cloud session's switch off", { options: { autoCompact: 'off', autoHandoff: 'off' } }, async ($, on) => {
  await session($, on, { env: CLOUD })
  await press($, 'details')
  expect(await stateOf($, 'auto-compact')).toBe('off')
  expect(await stateOf($, 'auto-handoff')).toBe('off')
})

test('options: on starts the switch on here too, until the person turns it off', { options: { autoHandoff: 'on' } }, async ($, on) => {
  const { world } = await session($, on)
  await press($, 'details')
  expect(await stateOf($, 'auto-handoff')).toBe('on')
  expect(await stateOf($, 'auto-compact')).toBe('off')
  await press($, 'auto-handoff')
  expect(world.store.autoHandoff).toBe(false)
})

test('cloud: the usage tool says no limits are reported there, not that the first answer brings them', async ($, on) => {
  await session($, on, { env: CLOUD, noUsage: true })
  const text = String(((await $.tool.call({ tool: 'mcp__jimal-session__usage' } as never)) as { result: string }).result)
  expect(text).toContain('none reported in this cloud session')
})

test('auto-compact: off by default; compact_context then changes nothing, and says so', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG })
  await press($, 'details')
  expect(await stateOf($, 'auto-compact')).toBe('off')
  expect(await texts($)).toContain('not compacted yet')
  expect(await compactTool($)).toContain('Auto-compact is off')
  await answer($)
  await clock.advance(5000)
  expect(world.forks).toHaveLength(0)
  expect(world.compacts).toHaveLength(0)
})

test('auto-compact: no small model judges a prompt; every typed prompt goes on as it is', OFF, async ($, on) => {
  const { world } = await session($, on, { compactOk: true, context: BIG, messages: WORK })
  await press($, 'auto-compact')
  await answer($)
  const out = await typePrompt($, 'why does right-clicking the Codex icon on my desktop freeze the computer?')
  expect(out.drop).toBeUndefined()
  expect(world.completions).toHaveLength(0)
  expect(world.forks).toHaveLength(0)
})

test('auto-compact: on, a typed prompt carries the context\'s fill and the tool\'s name; off, or over a running turn, nothing', async ($, on) => {
  await session($, on, { compactOk: true, context: BIG })
  const off = await typePrompt($, 'look at the cron parser')
  expect(off.context ?? []).toEqual([])
  await press($, 'auto-compact')
  const onNow = await typePrompt($, 'look at the cron parser')
  expect(onNow.context?.some(c => c.includes('the context holds 30% of the window') && c.includes('compact_context'))).toBe(true)
  const midTurn = await typePrompt($, 'and the tests too', { turnId: 't1' })
  expect(midTurn.context ?? []).toEqual([])
})

test('auto-compact: compact_context, then the reply ends: a note replaces the context; the band counts it while it runs and shows nothing after', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', compactOk: true, context: BIG, delayMs: 0 })
  await press($, 'auto-compact')
  expect(world.store.autoCompact).toBe(true)
  expect((await middleOf($))?.list).toContain('● Auto-compact')
  expect(await compactTool($)).toContain('once it ends')
  // Nothing under the turn: the note is written once the reply is over.
  expect(world.forks).toHaveLength(0)
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(1)
  expect(world.compacts.some(c => c.startsWith('jimal-session: handover note'))).toBe(true)
  // Done: the middle is back to the switches, and the Details row has the time.
  expect((await middleOf($))?.working).toBe('')
  // The time in the machine's own zone.
  const at = new Date(START)
  expect(await texts($)).toContain(`last compacted ${String(at.getHours()).padStart(2, '0')}:${String(at.getMinutes()).padStart(2, '0')}`)
})

test('auto-compact: the moment is the session\'s: a small context, or a compaction minutes ago, does not hold it back', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', compactOk: true, context: { tokens: 120000, window: 1000000, percent: 12 } })
  await press($, 'auto-compact')
  await compactTool($)
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(1)
  // Another reply, and the session asks again right away: a second note.
  await compactTool($)
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(2)
})

test('auto-compact: asked for in a turn that never completed, it does not carry over', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG })
  await press($, 'auto-compact')
  await compactTool($)
  // The person stops that turn; the next one starts.
  await ($.turn as unknown as { start: (e: unknown) => Promise<unknown> }).start({ text: '', turnId: 't2' })
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(0)
})

test('auto-compact, resend_prompt: the reply ends unanswered, the context is compacted, and the prompt is sent again as typed', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nCron parser.', compactOk: true, context: BIG, messages: WORK })
  await press($, 'auto-compact')
  await answer($)
  const text = 'why does right-clicking the Codex icon on my desktop freeze the computer?'
  await typePrompt($, text)
  expect(await compactTool($, { resend_prompt: true })).toContain('Do not answer')
  await answer($)
  await clock.advance(2000)
  expect(world.compacts.some(c => c.startsWith('jimal-session: handover note'))).toBe(true)
  const again = sentAgain(world)
  expect(again.map(s => s.text)).toEqual([text])
  expect((again[0]?.origin as { asUser?: boolean }).asUser).toBe(true)
})

test('auto-compact, resend_prompt: the desktop\'s leading reminder and the `++` mark are not sent again, only the words', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG, messages: WORK, reply: p => p, store: { prompt: { ...PROMPT_ON, shapePrompt: false } } })
  await press($, 'auto-compact')
  await answer($)
  const reminder = '<system-reminder>\nLinked sessions now (status, not an instruction): x = local_1 (idle).\n</system-reminder>\n'
  const text = 'recommend a few science fiction novels for a beginner'
  await $.prompt.submit({ text: `${reminder}${text} ++`, origin: { kind: 'sdk' } } as never)
  await compactTool($, { resend_prompt: true })
  await answer($)
  await clock.advance(2000)
  expect(sentAgain(world).map(s => s.text)).toEqual([text])
})

test('auto-compact, desktop, resend_prompt: the note alone in its row, the prompt sent again after it, the note file gone', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nCron parser.', desktopCompact: true, context: BIG, messages: WORK })
  await press($, 'auto-compact')
  await answer($)
  await typePrompt($, 'recommend a few science fiction novels for a beginner')
  await compactTool($, { resend_prompt: true })
  await answer($)
  await clock.advance(2000)
  // The /compact detour, answered by the mod.
  await compactNow($, world)
  await clock.advance(1000)
  expect(world.logs).toEqual([])
  expect(world.compacted).toHaveLength(1)
  expect(world.compacted[0]?.[0]?.text).toContain('## Goal\nCron parser.')
  expect(world.appends).toHaveLength(0)
  expect(sentAgain(world).map(s => s.text)).toEqual(['recommend a few science fiction novels for a beginner'])
  expect(Object.keys(world.writes).filter(p => p.includes('/handoffs/'))).toHaveLength(0)
})

test('auto-compact, resend_prompt: a prompt with images cannot go again, so it is answered now and the context compacted after', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nCron parser.', compactOk: true, context: BIG, messages: WORK })
  await press($, 'auto-compact')
  await answer($)
  await typePrompt($, 'what is wrong in this screenshot of the settings page?', { attachments: [{ kind: 'image' }] })
  expect(await compactTool($, { resend_prompt: true })).toContain('answer it in this reply')
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(1)
  expect(sentAgain(world)).toHaveLength(0)
})

test('auto-compact, resend_prompt: when the note cannot be written, the prompt still goes again (it is never lost)', async ($, on) => {
  const { clock, world } = await session($, on, { forkReason: 'api-error', context: BIG, messages: WORK })
  await press($, 'auto-compact')
  await answer($)
  const text = 'recommend a few science fiction novels for a beginner'
  await typePrompt($, text)
  await compactTool($, { resend_prompt: true })
  await answer($)
  await clock.advance(2000)
  expect(world.compacts).toHaveLength(0)
  expect(sentAgain(world).map(s => s.text)).toEqual([text])
})

test('auto-compact, resend_prompt: when the prompt cannot be sent again, it goes back into the prompt box', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG, messages: WORK, refusePluginPrompt: true })
  await press($, 'auto-compact')
  await answer($)
  const text = 'why does right-clicking the Codex icon freeze the computer?'
  await typePrompt($, text)
  await compactTool($, { resend_prompt: true })
  await answer($)
  await clock.advance(2000)
  expect(world.fills).toContain(text)
  expect(world.toasts.some(t => t.includes('back in the prompt box'))).toBe(true)
})

test('auto-compact, resend_prompt: a prompt that can be neither sent again nor put back is given in full in a toast', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG, messages: WORK, refusePluginPrompt: true, refuseFill: true })
  await press($, 'auto-compact')
  await answer($)
  await typePrompt($, 'why does right-clicking the Codex icon freeze the computer?')
  await compactTool($, { resend_prompt: true })
  await answer($)
  await clock.advance(2000)
  expect(world.toasts.some(t => t.includes('It was: why does right-clicking the Codex icon freeze the computer?'))).toBe(true)
})

test('auto-compact: a note is deleted once used, so a new conversation does not start from it', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', desktopCompact: true, context: BIG })
  await press($, 'auto-compact')
  await compactTool($)
  await answer($)
  await clock.advance(2000)
  await compactNow($, world)
  await clock.advance(1000)
  expect(world.compacted).toHaveLength(1)
  expect(Object.keys(world.writes).filter(p => p.includes('/handoffs/'))).toHaveLength(0)
  // And the band shows nothing about it.
  expect((await middleOf($))?.working).toBe('')
})

test('auto-compact: a note written while the person sent another prompt is dropped, not applied', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', compactOk: true, context: BIG, turnDuringFork: true })
  await press($, 'auto-compact')
  await compactTool($)
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(1)
  expect(world.compacts).toHaveLength(0)
  expect(Object.keys(world.writes).filter(p => p.includes('/handoffs/'))).toHaveLength(0)
})

test('auto-compact: a subagent cannot compact this way (the engine compacts its context)', async ($, on) => {
  const { clock, world } = await session($, on, { compactOk: true, context: BIG })
  await press($, 'auto-compact')
  const r = await compactTool($, { agentId: 'sub1' })
  expect(r).toContain('Only the main conversation')
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(0)
})

test('the desktop\'s leading reminder: the prompt still counts as typed, and is checked on the words after it', async ($, on) => {
  const { world } = await session($, on, { reply: p => p.replace('teh', 'the'), store: { prompt: { ...PROMPT_ON, fixEnglish: true } } })
  const reminder = '<system-reminder>\nLinked sessions now (status, not an instruction): x = local_1 (idle).\n</system-reminder>\n'
  // Fix English: the words after the reminder are proofread, the reminder goes on as it came.
  const fixed = (await $.prompt.submit({ text: `${reminder}please fix teh header of the page`, origin: { kind: 'sdk' } } as never)) as { text: string; context?: string[] }
  expect(fixed.text.startsWith(reminder)).toBe(true)
  expect(fixed.context?.[0]).toContain('~~teh~~ **the**')
  expect(world.completions.some(c => c.prompt.includes('Linked sessions'))).toBe(false)
})

test('auto-handoff: under 20% of the context window the last minute passes without a note', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', context: { tokens: 120000, window: 1000000, percent: 12 } })
  await answer($)
  await press($, 'auto-handoff')
  await clock.advance(59 * MIN + 2000)
  expect(world.forks).toHaveLength(0)
})

test('auto-handoff with Auto-compact: the deadline Auto-compact wrote its note for passes without a second one', async ($, on) => {
  const { clock, world } = await session($, on, { fork: '## Goal\nShip the band.', compactOk: true, context: BIG })
  await press($, 'auto-compact')
  await press($, 'auto-handoff')
  await compactTool($)
  await answer($)
  await clock.advance(2000)
  expect(world.forks).toHaveLength(1)
  // The cache's last minute after that answer: the context is the note, nothing new since.
  await clock.advance(59 * MIN)
  expect(world.forks).toHaveLength(1)
})

test('usage tool: the windows, the cache, the context and the switches as text', async ($, on) => {
  const { clock } = await session($, on)
  const call = async () => String(((await $.tool.call({ tool: 'mcp__jimal-session__usage' } as never)) as { result: string }).result)

  // Before the first answer: the windows read, the cache cold.
  let text = await call()
  expect(text).toContain('5-hour window: 38% used, 62% left, resets in 3h 0m')
  expect(text).toContain('weekly window: 20% used, 80% left, resets in 4d 0h')
  expect(text).toContain('Prompt cache: cold (no answer yet)')
  expect(text).toContain('Switches: Keep warm off, Auto-handoff off')

  // After an answer the cache is warm with its hour; an hour on, expired.
  await answer($)
  await clock.advance(20 * MIN)
  text = await call()
  expect(text).toContain('Prompt cache: warm, 40m left')
  await clock.advance(41 * MIN)
  expect(await call()).toContain('Prompt cache: expired')
})

test('usage tool: without a reading it says so, and the context and cost show when the host gives them', async ($, on) => {
  await session($, on, { noUsage: true, context: { tokens: 123456, window: 1000000, percent: 12 }, cost: { usd: 3.21 } })
  const text = String(((await $.tool.call({ tool: 'mcp__jimal-session__usage' } as never)) as { result: string }).result)
  expect(text).toContain('Usage limits: no reading yet')
  expect(text).toContain('Context window: 123k of 1.0M tokens (12% used)')
  expect(text).toContain('Session cost: ≈$3.21')
})

const UPDATED = 'Plugin "jimal-session" updated from 0.8.0 to 0.8.1 for scope user. Restart to apply changes.'
const statusRow = async ($: Engine) => {
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const texts = await ui.findAll({ type: 'Text' })
  await ui.unmount()
  return texts.map(t => t.text).find(t => t.startsWith('checked') || t.startsWith('not checked') || t.startsWith('◷ updating'))
}

test('auto-update: off by default, nothing runs; on with scope this mod, the marketplace and this mod are updated at the start and the result kept', async ($, on) => {
  const off = await session($, on)
  expect(off.world.runs.some(argv => argv[1] === 'plugin')).toBe(false)
})

test('auto-update, this mod: marketplace update, plugin update, a toast and the status row; the store keeps when', async ($, on) => {
  const { clock, world } = await session($, on, {
    store: { pluginUpdate: { isOn: true, scope: 'this', checkedAt: null, result: '' } },
    run: argv => (argv[2] === 'update' && argv[3] === 'jimal-session@ai-workflow-kit' ? { stdout: UPDATED } : undefined),
  })
  await clock.advance(10)
  expect(world.runs).toContainEqual(['claude', 'plugin', 'marketplace', 'update', 'ai-workflow-kit'])
  expect(world.runs).toContainEqual(['claude', 'plugin', 'update', 'jimal-session@ai-workflow-kit'])
  expect(world.toasts[0]).toBe('Plugins updated: jimal-session 0.8.0 → 0.8.1. /reload-plugins to apply.')
  expect(world.store.pluginUpdate).toEqual({ isOn: true, scope: 'this', checkedAt: START, result: 'jimal-session 0.8.0 → 0.8.1 ready · /reload-plugins' })
  await press($, 'details')
  expect(await statusRow($)).toBe('checked just now · jimal-session 0.8.0 → 0.8.1 ready · /reload-plugins')
})

test('auto-update, all installed: every plugin from plugin list --json; nothing new is no toast; a failure goes to the debug log', async ($, on) => {
  const { clock, world } = await session($, on, {
    store: { pluginUpdate: { isOn: true, scope: 'all', checkedAt: START - 25 * 60 * MIN, result: 'up to date' } },
    run: argv =>
      argv[2] === 'list' ? { stdout: JSON.stringify([{ id: 'a@m' }, { id: 'b@m' }, { id: 'c@synced', scope: 'synced' }, { id: 'd@builtin', scope: 'user' }]) } : argv[2] === 'update' && argv[3] === 'b@m' ? { exitCode: 1, stderr: 'network down' } : argv[2] === 'update' ? { stdout: 'already at the latest version (1.0.0)' } : undefined,
  })
  await clock.advance(10)
  expect(world.runs).toContainEqual(['claude', 'plugin', 'marketplace', 'update'])
  expect(world.runs).toContainEqual(['claude', 'plugin', 'update', 'a@m'])
  expect(world.runs).toContainEqual(['claude', 'plugin', 'update', 'b@m'])
  // Synced and built-in plugins cannot be updated from here: they are not tried.
  expect(world.runs.some(argv => argv[3] === 'c@synced' || argv[3] === 'd@builtin')).toBe(false)
  expect(world.toasts).toHaveLength(0)
  expect((world.store.pluginUpdate as { result: string }).result).toBe('check failed · see debug log')
})

test('auto-update: a check within the day is skipped; the switch and the Scope button are kept, Scope inert while off', async ($, on) => {
  const { world } = await session($, on, { store: { pluginUpdate: { isOn: true, scope: 'this', checkedAt: START - 60 * MIN, result: 'up to date' } } })
  expect(world.runs.some(argv => argv[1] === 'plugin')).toBe(false)
  await press($, 'details')
  expect(await statusRow($)).toBe('checked 1h ago · up to date')
  await press($, 'update-scope')
  expect((world.store.pluginUpdate as { scope: string }).scope).toBe('all')
  await press($, 'auto-update')
  expect((world.store.pluginUpdate as { isOn: boolean }).isOn).toBe(false)
  await press($, 'update-scope')
  expect((world.store.pluginUpdate as { scope: string }).scope).toBe('all')
  // Turned on again with the check an hour old: nothing runs until the next day's start.
  await press($, 'auto-update')
  expect(world.runs.some(argv => argv[1] === 'plugin')).toBe(false)
})

test('a plan with the weekly limit alone: the band shows the week by itself, and the usage tool lists the weekly window only', async ($, on) => {
  await session($, on, { weekOnly: true })
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const texts = (await ui.findAll({ type: 'Text' })).map(t => t.text)
  await ui.unmount()
  expect(texts).toContain('4d')
  expect(texts).toContain('80%')
  expect(texts).not.toContain('·')
  expect(texts).not.toContain('62%')
  const text = String(((await $.tool.call({ tool: 'mcp__jimal-session__usage' } as never)) as { result: string }).result)
  expect(text).toContain('weekly window: 20% used, 80% left')
  expect(text).not.toContain('5-hour window')
})

test('details: Session and Plugins stand in one column, Prompt beside it', async ($, on) => {
  await session($, on)
  await press($, 'details')
  const ui = await $.ui.mount({ plugin: 'jimal-session', surface: 'desktop', ...BAND })
  const column = await ui.find({ key: 'left-boxes' })
  const prompt = await ui.find({ key: 'prompt-box' })
  await ui.unmount()
  expect(column).toBeTruthy()
  expect(prompt).toBeTruthy()
  expect((column as { props: { rowGap?: unknown } }).props.rowGap).toBe('xs')
  const inside = JSON.stringify(column)
  expect(inside).toContain('session-box')
  expect(inside).toContain('plugins-box')
  expect(inside).not.toContain('prompt-box')
})

test('options: fixEnglish on starts Fix English on where nothing is kept', { options: { fixEnglish: 'on' } }, async ($, on) => {
  const { world } = await session($, on, { env: CLOUD })
  await press($, 'details')
  expect(await stateOf($, 'fix-english')).toBe('on')
  await press($, 'fix-english')
  expect(world.store.prompt).toEqual({ fixEnglish: false, inReply: true, inPane: true, shapePrompt: false })
})

test('options: a Fix English choice kept on the machine wins over the option', { options: { fixEnglish: 'on' } }, async ($, on) => {
  await session($, on, { store: { prompt: { fixEnglish: false, inReply: true, inPane: true, shapePrompt: false } } })
  await press($, 'details')
  expect(await stateOf($, 'fix-english')).toBe('off')
})

test('options: Fix English starts on by default, in a cloud session too', async ($, on) => {
  await session($, on, { env: CLOUD })
  await press($, 'details')
  expect(await stateOf($, 'fix-english')).toBe('on')
})

test('options: fixEnglish off starts Fix English off', { options: { fixEnglish: 'off' } }, async ($, on) => {
  await session($, on, { env: CLOUD })
  await press($, 'details')
  expect(await stateOf($, 'fix-english')).toBe('off')
})
