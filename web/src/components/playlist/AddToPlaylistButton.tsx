import { ListPlus, ListChecks } from 'lucide-solid'
import { type Component, createSignal, Show } from 'solid-js'
import { playlistService } from '../../api/services/playlist-service.js'
import { useAuth } from '../../auth/AuthProvider'
import { useTranslations } from '../../i18n/index.js'
import { Button } from '../ui'

type AddTarget =
  | { kind: 'lecture'; lectureId: number }
  | { kind: 'course'; courseId: number }

interface AddToPlaylistButtonProps {
  target: AddTarget
  /** Compact circular control for icon rows */
  variant?: 'button' | 'icon'
  class?: string
  onAdded?: () => void
}

export const AddToPlaylistButton: Component<AddToPlaylistButtonProps> = (props) => {
  const auth = useAuth()
  const t = useTranslations()
  const [busy, setBusy] = createSignal(false)
  const [added, setAdded] = createSignal(false)
  const [error, setError] = createSignal('')

  const handleClick = async (event: MouseEvent) => {
    event.stopPropagation()
    event.preventDefault()
    if (!auth.isAuthenticated()) {
      window.location.href = '/login'
      return
    }
    if (busy()) return

    setBusy(true)
    setError('')
    try {
      if (props.target.kind === 'lecture') {
        await playlistService.addLectureToMyPlaylist(props.target.lectureId)
      } else {
        await playlistService.addCourseToMyPlaylist(props.target.courseId)
      }
      setAdded(true)
      props.onAdded?.()
      window.setTimeout(() => setAdded(false), 2500)
    } catch (err) {
      setError(err instanceof Error ? err.message : t().playlist.addFailed)
    } finally {
      setBusy(false)
    }
  }

  const label = () => {
    if (busy()) return t().playlist.adding
    if (added()) return t().playlist.added
    return props.target.kind === 'course'
      ? t().playlist.addCourse
      : t().playlist.addLecture
  }

  return (
    <Show when={auth.isAuthenticated()}>
      <Show
        when={props.variant === 'icon'}
        fallback={
          <div class={props.class}>
            <Button
              variant="outline"
              size="sm"
              class="min-h-[44px] sm:min-h-[32px] w-full sm:w-auto flex items-center justify-center gap-2"
              onClick={(event) => void handleClick(event)}
              disabled={busy()}
              title={label()}
            >
              <Show when={added()} fallback={<ListPlus class="h-4 w-4" />}>
                <ListChecks class="h-4 w-4" />
              </Show>
              <span>{label()}</span>
            </Button>
            <Show when={error()}>
              <p class="mt-1 text-xs text-red-400">{error()}</p>
            </Show>
          </div>
        }
      >
        <button
          type="button"
          class={`inline-flex h-9 w-9 items-center justify-center rounded-full border border-parchment-800/40 text-mystic-300 hover:text-mystic-200 hover:border-mystic-400 hover:bg-mystic-500/10 transition-colors disabled:opacity-50 ${props.class ?? ''}`}
          aria-label={label()}
          title={label()}
          disabled={busy()}
          onClick={(event) => void handleClick(event)}
        >
          <Show when={added()} fallback={<ListPlus class="h-4 w-4" />}>
            <ListChecks class="h-4 w-4" />
          </Show>
        </button>
      </Show>
    </Show>
  )
}
