import type { Accessor, ParentComponent } from 'solid-js'
import { createContext, createEffect, createSignal, useContext } from 'solid-js'

export interface AudioTrack {
  url: string
  title: string
  subtitle?: string // e.g., "Week 1 - Introduction"
  timelineUrl?: string // URL to the JSON timeline for forced alignment captions
  imagesTimelineUrl?: string // URL to the JSON images timeline for synced lecture images
  courseId?: number
  lectureId?: number
  topicId?: number
  courseCode?: string
  topicWeek?: number
  topicOrder?: number
}

interface AudioPlayerState {
  currentTrack: AudioTrack | null
  isPlaying: boolean
  currentTime: number
  duration: number
  volume: number
}

/**
 * A seek request from the UI. The `token` makes every call unique so the
 * player effect fires even if the user seeks to the same time twice.
 * Separating seek intent from `currentTime` (which also reflects ongoing
 * playback via `timeupdate`) prevents `timeupdate` races from silently
 * reverting a seek.
 */
export interface SeekRequest {
  time: number
  token: number
}

export interface PlayQueueOptions {
  startIndex?: number
  /** Opaque playlist public id when playing from a playlist (enables autoplay). */
  playlistPublicId?: string | null
  autoExpand?: boolean
}

interface AudioPlayerContextValue {
  // State accessors
  currentTrack: Accessor<AudioTrack | null>
  isPlaying: Accessor<boolean>
  currentTime: Accessor<number>
  duration: Accessor<number>
  volume: Accessor<number>
  isExpanded: Accessor<boolean>
  /** Last seek request. Subscribe to this (not `currentTime`) to perform seeks. */
  seekRequest: Accessor<SeekRequest | null>
  queue: Accessor<AudioTrack[]>
  queueIndex: Accessor<number>
  playlistPublicId: Accessor<string | null>
  hasNext: Accessor<boolean>
  hasPrevious: Accessor<boolean>

  // Actions
  playTrack: (track: AudioTrack, options?: { autoExpand?: boolean }) => void
  playQueue: (tracks: AudioTrack[], options?: PlayQueueOptions) => void
  playNext: () => boolean
  playPrevious: () => boolean
  clearQueue: () => void
  clearTrack: () => void
  pause: () => void
  resume: () => void
  togglePlay: () => void
  stop: () => void
  seek: (time: number) => void
  setVolume: (volume: number) => void
  setCurrentTime: (time: number) => void
  setDuration: (duration: number) => void
  setIsPlaying: (playing: boolean) => void
  saveCurrentTime: () => void
  expand: () => void
  collapse: () => void
  toggleExpanded: () => void
  /**
   * Called when the current track finishes. Advances the queue when playing
   * from a playlist. Returns the finished track so callers can mark listened.
   */
  handleTrackEnded: () => AudioTrack | null
}

const AudioPlayerContext = createContext<AudioPlayerContextValue>()

const STORAGE_KEY = 'artificial-u-audio-player-state'

// Load initial state from localStorage
const loadState = (): Partial<AudioPlayerState> => {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (stored) {
      return JSON.parse(stored) as Partial<AudioPlayerState>
    }
  } catch (error) {
    console.error('Failed to load audio player state:', error)
  }
  return {}
}

// Save state to localStorage
const saveState = (state: Partial<AudioPlayerState>) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
  } catch (error) {
    console.error('Failed to save audio player state:', error)
  }
}

export const AudioPlayerProvider: ParentComponent = (props) => {
  const initialState = loadState()

  const [currentTrack, setCurrentTrack] = createSignal<AudioTrack | null>(
    initialState.currentTrack || null
  )
  const [isPlaying, setIsPlaying] = createSignal(false) // Don't auto-play on load
  const [currentTime, setCurrentTime] = createSignal(initialState.currentTime || 0)
  const [duration, setDuration] = createSignal(initialState.duration || 0)
  const [volume, setVolume] = createSignal(initialState.volume ?? 0.7)
  // Expanded "Now Playing" sheet is session-only (don't persist across reloads)
  const [isExpanded, setIsExpanded] = createSignal(false)
  // Seek requests are a separate signal so the player's seek effect isn't
  // triggered by (or racing with) `timeupdate`-driven `currentTime` changes.
  const [seekRequest, setSeekRequest] = createSignal<SeekRequest | null>(null)
  const [queue, setQueue] = createSignal<AudioTrack[]>([])
  const [queueIndex, setQueueIndex] = createSignal(-1)
  const [playlistPublicId, setPlaylistPublicId] = createSignal<string | null>(null)
  let seekToken = 0

  const hasNext = () => {
    const tracks = queue()
    const index = queueIndex()
    return index >= 0 && index < tracks.length - 1
  }

  const hasPrevious = () => queueIndex() > 0

  // Persist track, duration, and volume changes to localStorage (infrequent updates)
  createEffect(
    () => ({
      currentTrack: currentTrack(),
      duration: duration(),
      volume: volume(),
    }),
    (snapshot) => {
      const state: Partial<AudioPlayerState> = {
        currentTrack: snapshot.currentTrack,
        duration: snapshot.duration,
        volume: snapshot.volume,
        // Don't save currentTime here - it's saved periodically during playback
        currentTime: 0,
      }
      saveState(state)
    }
  )

  // Save currentTime to localStorage (called on pause/stop and periodically during playback)
  const saveCurrentTime = () => {
    const state: Partial<AudioPlayerState> = {
      currentTrack: currentTrack(),
      currentTime: currentTime(),
      duration: duration(),
      volume: volume(),
    }
    saveState(state)
  }

  // Periodically save progress during playback (every 3 seconds)
  createEffect(
    () => isPlaying(),
    (playing) => {
      if (!playing) return
      const intervalId = setInterval(() => {
        saveCurrentTime()
      }, 3000) // Save every 3 seconds

      return () => {
        clearInterval(intervalId)
      }
    }
  )

  const startTrack = (track: AudioTrack, options: { autoExpand?: boolean } = {}) => {
    setCurrentTrack(track)
    setIsPlaying(true)
    setCurrentTime(0)
    seekToken += 1
    setSeekRequest({ time: 0, token: seekToken })
    if (options.autoExpand ?? true) {
      setIsExpanded(true)
    }
  }

  const playTrack = (track: AudioTrack, options: { autoExpand?: boolean } = {}) => {
    // Single-track play clears any playlist queue (playing ≠ add to playlist).
    setQueue([])
    setQueueIndex(-1)
    setPlaylistPublicId(null)
    startTrack(track, options)
  }

  const playQueue = (tracks: AudioTrack[], options: PlayQueueOptions = {}) => {
    const playable = tracks.filter((track) => Boolean(track.url))
    if (playable.length === 0) return

    const startIndex = Math.min(
      Math.max(options.startIndex ?? 0, 0),
      playable.length - 1
    )
    setQueue(playable)
    setQueueIndex(startIndex)
    setPlaylistPublicId(options.playlistPublicId ?? null)
    startTrack(playable[startIndex], { autoExpand: options.autoExpand })
  }

  const playNext = () => {
    const tracks = queue()
    const nextIndex = queueIndex() + 1
    if (nextIndex < 0 || nextIndex >= tracks.length) return false
    setQueueIndex(nextIndex)
    startTrack(tracks[nextIndex], { autoExpand: false })
    return true
  }

  const playPrevious = () => {
    const tracks = queue()
    const prevIndex = queueIndex() - 1
    if (prevIndex < 0 || prevIndex >= tracks.length) return false
    setQueueIndex(prevIndex)
    startTrack(tracks[prevIndex], { autoExpand: false })
    return true
  }

  const clearQueue = () => {
    setQueue([])
    setQueueIndex(-1)
    setPlaylistPublicId(null)
  }

  const handleTrackEnded = () => {
    const finished = currentTrack()
    if (playlistPublicId() && hasNext()) {
      playNext()
    } else {
      setIsPlaying(false)
    }
    return finished
  }

  const clearTrack = () => {
    setCurrentTrack(null)
    setIsPlaying(false)
    setCurrentTime(0)
    setDuration(0)
    setIsExpanded(false)
    clearQueue()
  }

  const pause = () => {
    setIsPlaying(false)
    saveCurrentTime() // Save position when pausing
  }

  const resume = () => {
    setIsPlaying(true)
  }

  const togglePlay = () => {
    if (isPlaying()) {
      pause()
    } else if (currentTrack()) {
      resume()
    }
  }

  const stop = () => {
    setIsPlaying(false)
    setCurrentTime(0)
    saveCurrentTime() // Save position when stopping
  }

  const seek = (time: number) => {
    // Optimistically update `currentTime` so UI (slider, active caption word)
    // reflects the target immediately; the real `timeupdate` will confirm
    // shortly once the audio element actually seeks.
    setCurrentTime(time)
    seekToken += 1
    setSeekRequest({ time, token: seekToken })
  }

  const expand = () => {
    if (currentTrack()) setIsExpanded(true)
  }
  const collapse = () => setIsExpanded(false)
  const toggleExpanded = () => {
    if (isExpanded()) setIsExpanded(false)
    else if (currentTrack()) setIsExpanded(true)
  }

  const value: AudioPlayerContextValue = {
    currentTrack,
    isPlaying,
    currentTime,
    duration,
    volume,
    isExpanded,
    seekRequest,
    queue,
    queueIndex,
    playlistPublicId,
    hasNext,
    hasPrevious,
    playTrack,
    playQueue,
    playNext,
    playPrevious,
    clearQueue,
    clearTrack,
    pause,
    resume,
    togglePlay,
    stop,
    seek,
    setVolume,
    setCurrentTime,
    setDuration,
    setIsPlaying,
    saveCurrentTime,
    expand,
    collapse,
    toggleExpanded,
    handleTrackEnded,
  }

  return <AudioPlayerContext value={value}>{props.children}</AudioPlayerContext>
}

export const useAudioPlayer = () => useContext(AudioPlayerContext)
