import { useNavigate, useParams } from '@solidjs/router'
import { ArrowDown, ArrowUp, ListMusic, Play, Trash2 } from 'lucide-solid'
import { type Component, createEffect, createMemo, createSignal, For, Show } from 'solid-js'
import { playlistService } from '../api/services/playlist-service.js'
import type { Playlist, PlaylistItem } from '../api/types.js'
import { useAuth } from '../auth/AuthProvider'
import { Alert, Button } from '../components/ui'
import { useTranslations } from '../i18n/index.js'
import { useAudioPlayer } from '../utils/audio-player-context.jsx'
import { createResource } from '../utils/create-resource.js'

function itemToTrack(item: PlaylistItem) {
  if (!item.lecture_audio_url) return null
  const weekLabel =
    item.topic_week != null
      ? `Week ${String(item.topic_week)}${item.topic_title ? ` — ${item.topic_title}` : ''}`
      : (item.topic_title ?? undefined)
  return {
    url: item.lecture_audio_url,
    title: item.lecture_title || `Lecture ${String(item.lecture_id)}`,
    subtitle: weekLabel,
    timelineUrl: item.lecture_timeline_url ?? undefined,
    imagesTimelineUrl: item.lecture_images_timeline_url ?? undefined,
    courseId: item.course_id ?? undefined,
    lectureId: item.lecture_id,
    topicId: item.topic_id ?? undefined,
    courseCode: item.course_code ?? undefined,
    topicWeek: item.topic_week ?? undefined,
    topicOrder: item.topic_order ?? undefined,
  }
}

const PlaylistDetail: Component = () => {
  const params = useParams()
  const navigate = useNavigate()
  const auth = useAuth()
  const t = useTranslations()
  const audioPlayer = useAudioPlayer()

  const [playlist, setPlaylist] = createSignal<Playlist | null>(null)
  const [error, setError] = createSignal('')
  const [busyItemId, setBusyItemId] = createSignal<number | null>(null)
  const [isReordering, setIsReordering] = createSignal(false)

  const publicId = () => params.publicId || ''

  const [playlistResource, { refetch }] = createResource(
    () => (auth.isAuthenticated() && publicId() ? publicId() : null),
    async (id) => {
      if (id === 'me' || !id) {
        return playlistService.getMyPlaylist({ force: true })
      }
      return playlistService.getPlaylist(id)
    }
  )

  createEffect(
    () => ({ data: playlistResource(), routeId: publicId() }),
    ({ data, routeId }) => {
      if (!data) return
      setPlaylist(data)
      // Canonical URL uses the opaque public id (not /playlists/me long-term).
      if (routeId === 'me' || routeId !== data.public_id) {
        navigate(`/playlists/${data.public_id}`, { replace: true })
      }
    }
  )

  createEffect(
    () => playlistResource.error,
    (resourceError) => {
      if (!resourceError) return
      setError(resourceError instanceof Error ? resourceError.message : t().playlist.loadFailed)
    }
  )

  const items = createMemo(() => playlist()?.items ?? [])
  const playableTracks = createMemo(() =>
    items()
      .map(itemToTrack)
      .filter((track): track is NonNullable<typeof track> => track != null)
  )

  const formatDuration = (seconds: number | null | undefined) => {
    if (seconds == null || seconds <= 0) return ''
    const mins = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${String(mins)}:${String(secs).padStart(2, '0')}`
  }

  const playFromIndex = (index: number) => {
    const tracks = playableTracks()
    const current = playlist()
    if (!current || tracks.length === 0) return
    // Map playlist item index to playable track index (skip items without audio).
    const item = items()[index]
    if (!item.lecture_audio_url) return
    const trackIndex = tracks.findIndex((track) => track.lectureId === item.lecture_id)
    if (trackIndex < 0) return
    audioPlayer.playQueue(tracks, {
      startIndex: trackIndex,
      playlistPublicId: current.public_id,
    })
  }

  const playAll = () => {
    const tracks = playableTracks()
    const current = playlist()
    if (!current || tracks.length === 0) return
    audioPlayer.playQueue(tracks, {
      startIndex: 0,
      playlistPublicId: current.public_id,
    })
  }

  const removeItem = async (itemId: number) => {
    const current = playlist()
    if (!current) return
    setBusyItemId(itemId)
    setError('')
    try {
      const updated = await playlistService.removeItem(current.public_id, itemId)
      setPlaylist(updated)
    } catch (err) {
      setError(err instanceof Error ? err.message : t().playlist.removeFailed)
    } finally {
      setBusyItemId(null)
    }
  }

  const moveItem = async (itemId: number, direction: -1 | 1) => {
    const current = playlist()
    if (!current || isReordering()) return
    const ordered = items().map((item) => item.id)
    const index = ordered.indexOf(itemId)
    const swapWith = index + direction
    if (index < 0 || swapWith < 0 || swapWith >= ordered.length) return

    const nextOrder = [...ordered]
    ;[nextOrder[index], nextOrder[swapWith]] = [nextOrder[swapWith], nextOrder[index]]

    // Optimistic UI
    const reorderedItems = [...items()]
    ;[reorderedItems[index], reorderedItems[swapWith]] = [
      reorderedItems[swapWith],
      reorderedItems[index],
    ]
    setPlaylist({
      ...current,
      items: reorderedItems.map((item, position) => ({ ...item, position })),
    })

    setIsReordering(true)
    setError('')
    try {
      const updated = await playlistService.reorderItems(current.public_id, nextOrder)
      setPlaylist(updated)
    } catch (err) {
      setError(err instanceof Error ? err.message : t().playlist.reorderFailed)
      void refetch()
    } finally {
      setIsReordering(false)
    }
  }

  return (
    <div class="container mx-auto px-4 py-8 max-w-3xl">
      <div class="mb-8 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div class="min-w-0">
          <p class="text-xs uppercase tracking-widest text-parchment-500 mb-2 flex items-center gap-2">
            <ListMusic class="h-3.5 w-3.5" />
            {t().playlist.badge}
          </p>
          <h1 class="font-display text-3xl text-parchment-100">
            {playlist()?.name ?? t().playlist.title}
          </h1>
          <p class="mt-2 text-sm text-parchment-400">{t().playlist.subtitle}</p>
        </div>
        <Button
          variant="primary"
          size="sm"
          class="min-h-[44px] sm:min-h-[36px] w-full sm:w-auto flex items-center justify-center gap-2"
          onClick={playAll}
          disabled={playableTracks().length === 0}
        >
          <Play class="h-4 w-4" />
          {t().playlist.playAll}
        </Button>
      </div>

      <Show when={error()}>
        <Alert variant="danger" class="mb-4">
          {error()}
        </Alert>
      </Show>

      <Show when={playlistResource.loading && !playlist()}>
        <p class="text-parchment-400">{t().playlist.loading}</p>
      </Show>

      <Show when={!playlistResource.loading && items().length === 0}>
        <div class="arcane-card p-8 text-center space-y-3">
          <p class="text-parchment-200 font-serif text-lg">{t().playlist.emptyTitle}</p>
          <p class="text-parchment-400 text-sm">{t().playlist.emptyHint}</p>
          <a href="/courses" class="inline-block text-mystic-300 hover:text-mystic-200 text-sm">
            {t().playlist.browseCourses}
          </a>
        </div>
      </Show>

      <ul class="space-y-2">
        <For each={items()}>
          {(item, index) => (
            <li class="arcane-card p-3 sm:p-4 flex flex-col sm:flex-row sm:items-center gap-3">
              <button
                type="button"
                class="flex-1 min-w-0 text-left hover:opacity-90 transition-opacity disabled:opacity-40"
                disabled={!item.lecture_audio_url}
                onClick={() => {
                  playFromIndex(index())
                }}
              >
                <div class="flex items-baseline gap-3">
                  <span class="text-parchment-500 text-sm tabular-nums w-6 shrink-0">
                    {index() + 1}
                  </span>
                  <div class="min-w-0">
                    <p class="text-parchment-100 font-serif truncate">
                      {item.lecture_title || t().playlist.untitledLecture}
                    </p>
                    <p class="text-parchment-400 text-xs mt-0.5 truncate">
                      {[
                        item.course_code,
                        item.topic_week != null
                          ? `${t().courseDetail.week} ${String(item.topic_week)}`
                          : null,
                        formatDuration(item.lecture_duration),
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                  </div>
                </div>
              </button>

              <div class="flex items-center gap-1 sm:gap-2 shrink-0 self-end sm:self-center">
                <button
                  type="button"
                  class="inline-flex h-10 w-10 sm:h-9 sm:w-9 items-center justify-center rounded-full border border-parchment-800/40 text-parchment-300 hover:text-parchment-100 hover:border-parchment-600 disabled:opacity-30"
                  aria-label={t().playlist.moveUp}
                  title={t().playlist.moveUp}
                  disabled={index() === 0 || isReordering()}
                  onClick={() => void moveItem(item.id, -1)}
                >
                  <ArrowUp class="h-4 w-4" />
                </button>
                <button
                  type="button"
                  class="inline-flex h-10 w-10 sm:h-9 sm:w-9 items-center justify-center rounded-full border border-parchment-800/40 text-parchment-300 hover:text-parchment-100 hover:border-parchment-600 disabled:opacity-30"
                  aria-label={t().playlist.moveDown}
                  title={t().playlist.moveDown}
                  disabled={index() >= items().length - 1 || isReordering()}
                  onClick={() => void moveItem(item.id, 1)}
                >
                  <ArrowDown class="h-4 w-4" />
                </button>
                <button
                  type="button"
                  class="inline-flex h-10 w-10 sm:h-9 sm:w-9 items-center justify-center rounded-full border border-parchment-800/40 text-parchment-300 hover:text-red-300 hover:border-red-400/50 disabled:opacity-30"
                  aria-label={t().playlist.remove}
                  title={t().playlist.remove}
                  disabled={busyItemId() === item.id}
                  onClick={() => void removeItem(item.id)}
                >
                  <Trash2 class="h-4 w-4" />
                </button>
              </div>
            </li>
          )}
        </For>
      </ul>
    </div>
  )
}

export default PlaylistDetail
