/**
 * User playlist service
 */
import { httpClient } from '../client.js'
import { ENDPOINTS } from '../config.js'
import type { LectureListenResult, Playlist, PlaylistItemCreate } from '../types.js'

let cachedMyPlaylist: Playlist | null = null

export const playlistService = {
  clearCache: () => {
    cachedMyPlaylist = null
  },

  getMyPlaylist: async (options: { force?: boolean } = {}): Promise<Playlist> => {
    if (!options.force && cachedMyPlaylist) {
      return cachedMyPlaylist
    }
    const playlist = await httpClient.get<Playlist>(ENDPOINTS.playlists.me)
    cachedMyPlaylist = playlist
    return playlist
  },

  getPlaylist: async (publicId: string): Promise<Playlist> => {
    const playlist = await httpClient.get<Playlist>(ENDPOINTS.playlists.detail(publicId))
    if (cachedMyPlaylist && cachedMyPlaylist.public_id === publicId) {
      cachedMyPlaylist = playlist
    }
    return playlist
  },

  addItems: async (publicId: string, data: PlaylistItemCreate): Promise<Playlist> => {
    const playlist = await httpClient.post<Playlist>(ENDPOINTS.playlists.items(publicId), data)
    cachedMyPlaylist = playlist
    return playlist
  },

  addLectureToMyPlaylist: async (lectureId: number): Promise<Playlist> => {
    const mine = await playlistService.getMyPlaylist()
    return playlistService.addItems(mine.public_id, { lecture_id: lectureId })
  },

  addCourseToMyPlaylist: async (courseId: number): Promise<Playlist> => {
    const mine = await playlistService.getMyPlaylist()
    return playlistService.addItems(mine.public_id, { course_id: courseId })
  },

  removeItem: async (publicId: string, itemId: number): Promise<Playlist> => {
    const playlist = await httpClient.delete<Playlist>(ENDPOINTS.playlists.item(publicId, itemId))
    cachedMyPlaylist = playlist
    return playlist
  },

  reorderItems: async (publicId: string, orderedItemIds: number[]): Promise<Playlist> => {
    const playlist = await httpClient.put<Playlist>(ENDPOINTS.playlists.reorder(publicId), {
      ordered_item_ids: orderedItemIds,
    })
    cachedMyPlaylist = playlist
    return playlist
  },

  markListened: (lectureId: number): Promise<LectureListenResult> => {
    return httpClient.post<LectureListenResult>(ENDPOINTS.playlists.markListened(lectureId), {})
  },
}
