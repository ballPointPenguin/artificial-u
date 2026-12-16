import { useNavigate } from '@solidjs/router'
import { type Component, createEffect, createSignal, Show } from 'solid-js'
import { playlistService } from '../api/services/playlist-service.js'
import { useTranslations } from '../i18n/index.js'

/**
 * `/playlists` → resolve the current student's playlist and redirect to
 * `/playlists/:publicId` so URLs stay unique per playlist.
 */
const PlaylistsRedirect: Component = () => {
  const navigate = useNavigate()
  const t = useTranslations()
  const [error, setError] = createSignal('')
  const [started, setStarted] = createSignal(false)

  createEffect(
    () => started(),
    (alreadyStarted) => {
      if (alreadyStarted) return
      setStarted(true)
      void playlistService
        .getMyPlaylist({ force: true })
        .then((playlist) => {
          navigate(`/playlists/${playlist.public_id}`, { replace: true })
        })
        .catch((err: unknown) => {
          setError(err instanceof Error ? err.message : t().playlist.loadFailed)
        })
    }
  )

  return (
    <div class="container mx-auto px-4 py-12 text-center text-parchment-400">
      <Show when={error()} fallback={t().playlist.loading}>
        {error()}
      </Show>
    </div>
  )
}

export default PlaylistsRedirect
