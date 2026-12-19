/* Program history backed by browser localStorage only.
   No backend persistence and no account data is stored here. */

export type ProgramStatus = 'compiled' | 'error'

export interface HistoryEntry {
  id: string
  name: string
  source: string
  status: ProgramStatus
  lastCompiled: string
  lines: number
}

const STORAGE_KEY = 'roman-urdu-compiler:history:v1'

/** Number of source lines, ignoring a trailing newline. */
export function countLines(source: string): number {
  if (source.length === 0) return 0
  return source.replace(/\n$/, '').split('\n').length
}

/** Compact, locale-aware timestamp for the history views. */
export function formatTimestamp(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return date.toLocaleString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function isEntry(value: unknown): value is HistoryEntry {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Record<string, unknown>
  return (
    typeof candidate.id === 'string' &&
    typeof candidate.name === 'string' &&
    typeof candidate.source === 'string' &&
    (candidate.status === 'compiled' || candidate.status === 'error') &&
    typeof candidate.lastCompiled === 'string' &&
    typeof candidate.lines === 'number'
  )
}

/** Read every stored program, newest first. */
export function listPrograms(): HistoryEntry[] {
  let raw: string | null = null
  try {
    raw = window.localStorage.getItem(STORAGE_KEY)
  } catch {
    return []
  }
  if (raw === null) return []
  try {
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(isEntry).sort((a, b) => b.lastCompiled.localeCompare(a.lastCompiled))
  } catch {
    return []
  }
}

function writeAll(entries: HistoryEntry[]): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(entries))
  } catch {
    /* Storage may be unavailable (private mode / quota); history is optional. */
  }
}

export function getProgram(id: string): HistoryEntry | null {
  return listPrograms().find((entry) => entry.id === id) ?? null
}

function newId(): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `p-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`
}

/** Insert or update a program, returning the stored entry. */
export function saveProgram(input: {
  id?: string | null
  name: string
  source: string
  status: ProgramStatus
}): HistoryEntry {
  const entries = listPrograms()
  const now = new Date().toISOString()
  const existingIndex = input.id
    ? entries.findIndex((entry) => entry.id === input.id)
    : -1

  const entry: HistoryEntry = {
    id: existingIndex >= 0 ? entries[existingIndex].id : newId(),
    name: input.name,
    source: input.source,
    status: input.status,
    lastCompiled: now,
    lines: countLines(input.source),
  }

  if (existingIndex >= 0) entries[existingIndex] = entry
  else entries.push(entry)

  writeAll(entries)
  return entry
}

export function deleteProgram(id: string): void {
  writeAll(listPrograms().filter((entry) => entry.id !== id))
}

export function clearPrograms(): void {
  writeAll([])
}
