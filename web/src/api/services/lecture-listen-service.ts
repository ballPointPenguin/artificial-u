/**
 * Lecture listening-state API
 */
import { httpClient } from '../client'
import { ENDPOINTS } from '../config'

export type ListenState = 'unheard' | 'partial' | 'complete'

export interface LectureListenState {
  lecture_id: number
  state: ListenState
}

export interface LectureListenStateList {
  items: LectureListenState[]
}

export const lectureListenService = {
  listStates: (ids: number[]): Promise<LectureListenStateList> => {
    const query = new URLSearchParams({ ids: ids.join(',') })
    return httpClient.get<LectureListenStateList>(
      `${ENDPOINTS.lectures.listenStates}?${query.toString()}`
    )
  },

  setState: (lectureId: number, state: ListenState): Promise<LectureListenState> => {
    return httpClient.put<LectureListenState>(ENDPOINTS.lectures.listenState(lectureId), { state })
  },

  recordProgress: (
    lectureId: number,
    progress: { furthest_seconds: number; duration_seconds: number; ended: boolean }
  ): Promise<LectureListenState> => {
    return httpClient.post<LectureListenState>(
      ENDPOINTS.lectures.listenProgress(lectureId),
      progress
    )
  },
}
