/**
 * API configuration
 */

// Environment-specific base URLs
const DEFAULT_API_BASE_URLS = {
  development: 'http://localhost:8000/api',
  test: 'http://localhost:8000/api',
  production: '/api', // Relative path for same-domain production deployment
}

// Determine current environment
const getEnvironment = (): 'development' | 'test' | 'production' => {
  if (import.meta.env.MODE === 'test') return 'test'
  if (import.meta.env.PROD) return 'production'
  return 'development'
}

const resolveBaseUrl = () => {
  const environment = getEnvironment()

  if (environment === 'production') return DEFAULT_API_BASE_URLS.production

  return import.meta.env.VITE_API_BASE_URL ?? DEFAULT_API_BASE_URLS[environment]
}

// Config for the current environment
export const API_CONFIG = {
  baseUrl: resolveBaseUrl(),
  timeout: 30000, // 30 seconds
  withCredentials: false,
}

// Timeout configurations for different request types
export const TIMEOUT_CONFIG = {
  default: 30000, // 30 seconds
  generation: 600000, // 10 minutes for AI generation
  upload: 120000, // 2 minutes for file uploads
  download: 60000, // 1 minute for downloads
}

// Default headers for all API requests
export const DEFAULT_HEADERS = {
  'Content-Type': 'application/json',
  Accept: 'application/json',
}

// Endpoints
export const ENDPOINTS = {
  info: '/v1/info',
  health: '/v1/health',
  professors: {
    list: '/v1/professors',
    detail: (id: number) => `/v1/professors/${String(id)}`,
    courses: (id: number) => `/v1/professors/${String(id)}/courses`,
    generateImage: (id: number) => `/v1/professors/${String(id)}/generate-image`,
    enqueueGenerate: '/v1/professors/generate/enqueue',
    assignVoice: (id: number) => `/v1/professors/${String(id)}/assign-voice`,
  },
  departments: {
    list: '/v1/departments',
    detail: (id: number) => `/v1/departments/${String(id)}`,
    generate: '/v1/departments/generate',
    professors: (id: number) => `/v1/departments/${String(id)}/professors`,
    courses: (id: number) => `/v1/departments/${String(id)}/courses`,
  },
  faculties: {
    list: '/v1/faculties',
  },
  courses: {
    list: '/v1/courses',
    detail: (id: number) => `/v1/courses/${String(id)}`,
    generateImage: (id: number) => `/v1/courses/${String(id)}/generate-image`,
    lectures: (id: number) => `/v1/courses/${String(id)}/lectures`,
    professor: (id: number) => `/v1/courses/${String(id)}/professor`,
    department: (id: number) => `/v1/courses/${String(id)}/department`,
    generate: '/v1/courses/generate',
    enqueueCreate: '/v1/courses/create/enqueue',
    importAnalyze: '/v1/courses/import/analyze',
    import: '/v1/courses/import',
    purge: (id: number) => `/v1/courses/${String(id)}/purge`,
    tags: (id: number) => `/v1/courses/${String(id)}/tags`,
    enqueueGenerateTags: (id: number) => `/v1/courses/${String(id)}/tags/generate/enqueue`,
  },
  tags: {
    list: '/v1/tags',
    backfill: '/v1/tags/backfill/enqueue',
  },
  jobs: {
    list: '/v1/jobs',
    detail: (id: number) => `/v1/jobs/${String(id)}`,
    summary: '/v1/jobs/summary',
    stream: '/v1/jobs/stream',
    cancel: (id: number) => `/v1/jobs/${String(id)}/cancel`,
  },
  lectures: {
    list: '/v1/lectures',
    adminList: '/v1/lectures/admin',
    detail: (id: number) => `/v1/lectures/${String(id)}`,
    enqueueGenerate: '/v1/lectures/generate/enqueue',
    enqueueGenerateTextOnly: '/v1/lectures/generate/text-only/enqueue',
    enqueueGenerateAudio: (id: number) => `/v1/lectures/${String(id)}/generate-audio/enqueue`,
    enqueueGenerateTimeline: (id: number) => `/v1/lectures/${String(id)}/generate-timeline/enqueue`,
    enqueueGenerateImages: (id: number) => `/v1/lectures/${String(id)}/generate-images/enqueue`,
    enqueueResumeImages: (id: number) => `/v1/lectures/${String(id)}/resume-images/enqueue`,
    recreateTranscript: (id: number) => `/v1/lectures/${String(id)}/recreate-transcript`,
    generateSummary: (id: number) => `/v1/lectures/${String(id)}/generate-summary`,
    clearSummary: (id: number) => `/v1/lectures/${String(id)}/summary`,
    uploadAudio: (id: number) => `/v1/lectures/${String(id)}/upload-audio`,
    recent: '/v1/lectures/recent',
    listenStates: '/v1/students/me/lecture-listen-states',
    listenState: (id: number) => `/v1/lectures/${String(id)}/listen-state`,
    listenProgress: (id: number) => `/v1/lectures/${String(id)}/listen-progress`,
  },
  topics: {
    list: '/v1/topics',
    detail: (id: number) => `/v1/topics/${String(id)}`,
    generateSingleForCourse: (courseId: number) =>
      `/v1/courses/${String(courseId)}/topics/generate-single`,
    enqueueGenerateForCourse: (courseId: number) =>
      `/v1/courses/${String(courseId)}/topics/generate/enqueue`,
    generateRemainingLectures: (id: number) =>
      `/v1/topics/${String(id)}/generate-remaining-lectures`,
    regenerateRemainingAudio: (id: number) => `/v1/topics/${String(id)}/regenerate-remaining-audio`,
    regenerateRemainingLectures: (id: number) =>
      `/v1/topics/${String(id)}/regenerate-remaining-lectures`,
    generateRemainingTimelines: (id: number) =>
      `/v1/topics/${String(id)}/generate-remaining-timelines`,
  },
  voices: {
    manualAssignVoice: (professorId: string) => `/v1/voices/${professorId}/assign_voice`,
    getVoice: (voiceId: number) => `/v1/voices/${String(voiceId)}`,
    preview: '/v1/voices/preview',
    mistralCatalog: '/v1/voices/mistral/catalog',
    xaiCatalog: '/v1/voices/xai/catalog',
    qwenCatalog: '/v1/voices/qwen/catalog',
    designPreviews: '/v1/voices/design/previews',
    designSave: '/v1/voices/design/save',
    cloneToMistral: '/v1/voices/clone-to-mistral',
  },
  students: {
    me: '/v1/students/me',
    list: '/v1/students',
    detail: (id: number) => `/v1/students/${String(id)}`,
    updateRole: (id: number) => `/v1/students/${String(id)}/role`,
    addCoins: (id: number) => `/v1/students/${String(id)}/coins`,
  },
  quickstart: {
    matchCourses: '/v1/quickstart/match-courses',
    enqueueStart: '/v1/quickstart/start/enqueue',
    professor: (id: number, courseId: number) =>
      `/v1/quickstart/professor/${String(id)}?course_id=${String(courseId)}`,
    generateIntroAudio: '/v1/quickstart/generate-intro-audio',
    regenerateProfessorImage: '/v1/quickstart/regenerate-professor-image',
    reassignProfessorVoice: '/v1/quickstart/reassign-professor-voice',
    regenerateProfessor: '/v1/quickstart/regenerate-professor',
    finalize: '/v1/quickstart/finalize',
  },
  featured: {
    list: '/v1/featured',
    detail: (id: number) => `/v1/featured/${String(id)}`,
    order: (id: number) => `/v1/featured/${String(id)}/order`,
  },
  playlists: {
    me: '/v1/playlists/me',
    detail: (publicId: string) => `/v1/playlists/${encodeURIComponent(publicId)}`,
    items: (publicId: string) => `/v1/playlists/${encodeURIComponent(publicId)}/items`,
    item: (publicId: string, itemId: number) =>
      `/v1/playlists/${encodeURIComponent(publicId)}/items/${String(itemId)}`,
    reorder: (publicId: string) =>
      `/v1/playlists/${encodeURIComponent(publicId)}/items/reorder`,
    markListened: (lectureId: number) => `/v1/playlists/lectures/${String(lectureId)}/listened`,
  },
  search: '/v1/search',
  stats: '/v1/stats',
  adminElevenLabs: {
    status: '/v1/admin/elevenlabs/status',
    reset: '/v1/admin/elevenlabs/reset',
  },
  preferences: {
    getGlobal: (scope: string) => `/v1/preferences/global/${encodeURIComponent(scope)}`,
    setGlobal: (scope: string) => `/v1/preferences/global/${encodeURIComponent(scope)}`,
    deleteGlobal: (scope: string) => `/v1/preferences/global/${encodeURIComponent(scope)}`,
    courseGenerationModel: '/v1/preferences/models/course-generation',
    lectureGenerationModel: '/v1/preferences/models/lecture-generation',
    topicsGenerationModel: '/v1/preferences/models/topics-generation',
    imageGenerationModel: '/v1/preferences/models/image-generation',
  },
}
