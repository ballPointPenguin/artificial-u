import { useNavigate } from '@solidjs/router'
import { type Component, onMount } from 'solid-js'
import { playlistService } from '../api/services/playlist-service.js'
import { useTranslations } from '../i18n/index.js'

/**
 * `/playlists` → resolve the current student's playlist and redirect to
 * `/playlists/:publicId` so URLs stay unique per playlist.
 */
const PlaylistsRedirect: Component = () => {
  const navigate = useNavigate()
  const t = useTranslations()

  onMount(() => {
    void playlistService
      .getMyPlaylist({ force: true })
      .then((playlist) => {
        navigate(`/playlists/${playlist.public_id}`, { replace: true })
      })
      .catch(() => {
        // Stay on page with a message if create/fetch fails.
      })
  })

  return (
    <div class="container mx-auto px-4 py-12 text-center text-parchment-400">
      {t().playlist.loading}
    </div>
  )
}

export default PlaylistsRedirect
