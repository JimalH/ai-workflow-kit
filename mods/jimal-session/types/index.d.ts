export type RateWindow = {
  kind: string
  percentUsed: number
  resetsAt?: string
}

export type HandoffStatus = 'idle' | 'writing' | 'saved' | 'unapplied' | 'failed'

export type Handoff = {
  status: HandoffStatus
  /** The note this session saved and has not used yet. */
  path?: string
  /** The cache deadline the note was written for: one note per deadline. */
  forExpiresAt?: number
  /** The note already replaced the old context (compaction), or was tried. */
  isApplied?: boolean
  /** Written by Auto-compact: the band shows it only while it is being written and applied. */
  by?: 'auto-compact'
}

export type PromptSwitches = {
  /** An English prompt is proofread and the corrections shown. */
  fixEnglish: boolean
  /** The corrections ride beside the prompt, and the reply opens with them (under Fix English). */
  inReply: boolean
  /** The corrections open in a `Prompt check` pane, coloured (under Fix English). */
  inPane: boolean
  /** The prompt is restructured by a small model before it goes to the main one. */
  shapePrompt: boolean
}

/** The Auto-update switch: the plugins are updated at the session's start, once a day. */
export type PluginUpdate = {
  isOn: boolean
  /** `this`: this mod from its marketplace; `all`: every installed plugin from every marketplace. */
  scope: 'this' | 'all'
  /** When the last check ran, in ms since the epoch; null before any. */
  checkedAt: number | null
  /** What the last check found, as the status row shows it. */
  result: string
}

/** One run of a word diff: text kept, removed from the original, or added by the correction. */
export type Segment = { kind: 'same' | 'del' | 'ins'; text: string }

/** One learning note: the words as written, the better words, and why (one short line, in Chinese). */
export type Note = { from: string; to: string; why: string }

export type Check = {
  /** The corrected text with its changes, in order; none when it was right. */
  segments: Segment[]
  /** Why each correction that is more than a typo was made. */
  notes?: Note[]
  /** Phrases that are correct but unnatural or awkward, with a more natural way to say them. */
  natural?: Note[]
  /** The draft (or the prompt as sent) the check is of. */
  text: string
  /** `checking` while the small model works, `ready` for the draft, `submitted` once that text was sent (drawn dim). */
  status: 'checking' | 'ready' | 'submitted'
}

/** A prompt's corrections, kept to be drawn under that prompt's row (In reply). */
export type StoredProof = {
  /** The prompt's words as typed, spaces collapsed: what the row is matched by. */
  key: string
  segments: Segment[]
  notes: Note[]
  natural: Note[]
  /** The exact text appended after the words (In reply), to tell it from the person's own text. */
  suffix?: string
}

declare module 'claude-code' {
  interface PluginState {
    'jimal-session': {
      /** When the main thread's prompt cache lapses, in ms since the epoch; null before the first answer. */
      expiresAt: number | null
      isBusy: boolean
      /** The per-second tick that redraws the countdown. */
      now: number
      keepWarm: boolean
      autoHandoff: boolean
      rateLimits: RateWindow[]
      handoff: Handoff
      /** The band asks once whether to turn Claude Code's idle compaction off. */
      idleAsk: boolean
      promptSwitches: PromptSwitches
      /** What a prompt feature is doing right now, counted in seconds; '' when idle. */
      promptStatus: string
      /** The last corrections Fix English found; null before any. */
      check: Check | null
      /** The Details boxes are unfolded under the band's row. */
      isDetailsOpen: boolean
      /** When Keep warm turns itself off, in ms since the epoch; null while off. */
      keepWarmUntil: number | null
      pluginUpdate: PluginUpdate
      /** A plugin update is running now. */
      isUpdating: boolean
      /** Auto-compact: at a stage's end, and before a prompt that starts unrelated work, the context is replaced by a handover note. */
      autoCompact: boolean
      /** When a handover note last replaced this session's context, in ms since the epoch; null before any. */
      lastCompactAt: number | null
      /** Main-thread turns completed since that compaction. */
      turnsSinceCompact: number
      /** In reply: the corrections of the latest prompts, drawn under each prompt's row. */
      proofs: StoredProof[]
    }
  }
}
