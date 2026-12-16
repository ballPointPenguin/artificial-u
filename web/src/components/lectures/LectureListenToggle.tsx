import { Check, Circle, CircleDot } from 'lucide-solid'
import { type Component, createEffect, Show } from 'solid-js'
import { useAuth } from '../../auth/AuthProvider'
import { useTranslations } from '../../i18n/index.js'
import {
  bindListenStateOwner,
  cycleListenState,
  ensureListenStates,
  listenStateFor,
} from '../../utils/lecture-listen-state.js'
import { Tooltip } from '../ui'

interface LectureListenToggleProps {
  lectureId: number
}

export const LectureListenToggle: Component<LectureListenToggleProps> = (props) => {
  const auth = useAuth()
  const t = useTranslations()

  createEffect(
    () => ({
      authenticated: auth.isAuthenticated(),
      studentId: auth.student()?.id ?? null,
      lectureId: props.lectureId,
    }),
    ({ authenticated, studentId, lectureId }) => {
      if (!authenticated || studentId == null) return
      bindListenStateOwner(studentId)
      ensureListenStates([lectureId])
    }
  )

  const state = () => listenStateFor(props.lectureId)

  const label = () => {
    const copy = t().lectureDetail
    if (state() === 'partial') return copy.listenStatePartial
    if (state() === 'complete') return copy.listenStateComplete
    return copy.listenStateUnheard
  }

  const tone = () => {
    if (state() === 'complete') return 'text-success border-success-border bg-success-bg'
    if (state() === 'partial') return 'text-warning border-warning-border bg-warning-bg'
    return 'text-muted border-border bg-surface/60'
  }

  return (
    <Show when={auth.isAuthenticated()}>
      <Tooltip content={label()}>
        <button
          type="button"
          class={`inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-full border transition-colors hover:opacity-90 ${tone()}`}
          aria-label={label()}
          data-listen-state={state()}
          data-lecture-id={String(props.lectureId)}
          onClick={(event) => {
            event.preventDefault()
            event.stopPropagation()
            void cycleListenState(props.lectureId)
          }}
        >
          <Show when={state() === 'complete'} fallback={null}>
            <Check class="h-4 w-4" aria-hidden="true" />
          </Show>
          <Show when={state() === 'partial'} fallback={null}>
            <CircleDot class="h-4 w-4" aria-hidden="true" />
          </Show>
          <Show when={state() === 'unheard'} fallback={null}>
            <Circle class="h-4 w-4" aria-hidden="true" />
          </Show>
        </button>
      </Tooltip>
    </Show>
  )
}
