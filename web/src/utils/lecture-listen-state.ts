import { createSignal } from 'solid-js'
import {
  type LectureListenState,
  type ListenState,
  lectureListenService,
} from '../api/services/lecture-listen-service.js'

const [states, setStates] = createSignal<Record<number, ListenState>>({})

const loaded = new Set<number>()
const inflight = new Set<number>()
const pending = new Set<number>()
let scheduled = false
let ownerId: number | null = null

export function nextListenState(state: ListenState): ListenState {
  if (state === 'unheard') return 'complete'
  if (state === 'complete') return 'partial'
  return 'unheard'
}

export function listenStateFor(lectureId: number): ListenState {
  return states()[lectureId] ?? 'unheard'
}

export function applyListenState(lectureId: number, state: ListenState): void {
  loaded.add(lectureId)
  setStates((current) => {
    if (state === 'unheard') {
      if (!(lectureId in current)) return current
      const next = { ...current }
      const rest: Record<number, ListenState> = {}
      for (const [key, value] of Object.entries(next)) {
        if (Number(key) !== lectureId) rest[Number(key)] = value
      }
      return rest
    }
    if (current[lectureId] === state) return current
    return { ...current, [lectureId]: state }
  })
}

export function clearListenStates(): void {
  loaded.clear()
  inflight.clear()
  pending.clear()
  ownerId = null
  setStates({})
}

export function bindListenStateOwner(studentId: number | null): void {
  if (ownerId === studentId) return
  clearListenStates()
  ownerId = studentId
}

function scheduleLoad(): void {
  if (scheduled) return
  scheduled = true
  queueMicrotask(() => {
    scheduled = false
    void flushPending()
  })
}

async function flushPending(): Promise<void> {
  const batch = [...pending].filter((id) => !loaded.has(id) && !inflight.has(id)).slice(0, 200)
  for (const id of batch) {
    pending.delete(id)
    inflight.add(id)
  }
  if (pending.size > 0) scheduleLoad()
  if (batch.length === 0) return

  try {
    const response = await lectureListenService.listStates(batch)
    const found = new Map<number, ListenState>()
    for (const item of response.items) found.set(item.lecture_id, item.state)
    for (const id of batch) {
      loaded.add(id)
      const state = found.get(id) ?? 'unheard'
      if (state !== 'unheard') applyListenState(id, state)
    }
  } catch {
    for (const id of batch) loaded.delete(id)
  } finally {
    for (const id of batch) inflight.delete(id)
  }
}

export function ensureListenStates(ids: number[]): void {
  for (const id of ids) {
    if (!Number.isFinite(id)) continue
    if (loaded.has(id) || inflight.has(id) || pending.has(id)) continue
    pending.add(id)
  }
  if (pending.size > 0) scheduleLoad()
}

export async function cycleListenState(lectureId: number): Promise<void> {
  const previous = listenStateFor(lectureId)
  const next = nextListenState(previous)
  applyListenState(lectureId, next)
  try {
    const saved: LectureListenState = await lectureListenService.setState(lectureId, next)
    applyListenState(lectureId, saved.state)
  } catch (error) {
    applyListenState(lectureId, previous)
    throw error
  }
}

export async function setManyListenStates(lectureIds: number[], state: ListenState): Promise<void> {
  const targets = lectureIds.filter((id) => Number.isFinite(id) && listenStateFor(id) !== state)
  if (targets.length === 0) return

  const previous = new Map(targets.map((id) => [id, listenStateFor(id)] as const))
  for (const id of targets) applyListenState(id, state)
  try {
    await Promise.all(
      targets.map(async (id) => {
        const saved: LectureListenState = await lectureListenService.setState(id, state)
        applyListenState(id, saved.state)
      })
    )
  } catch (error) {
    for (const [id, prev] of previous) applyListenState(id, prev)
    throw error
  }
}

export async function reportListenProgress(
  lectureId: number,
  furthestSeconds: number,
  durationSeconds: number,
  ended: boolean
): Promise<void> {
  try {
    const saved = await lectureListenService.recordProgress(lectureId, {
      furthest_seconds: furthestSeconds,
      duration_seconds: durationSeconds,
      ended,
    })
    applyListenState(lectureId, saved.state)
  } catch {
    // Playback reporting is best-effort; the control stays on the last known state.
  }
}
