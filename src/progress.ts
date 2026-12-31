export type ProgressState = {
  videos: Record<string, unknown>
  pauses: [string, string][]
  dark: boolean
  unavailable?: Record<string, string>
  jamPauses?: [string, string][]
  semesterTasks?: Record<string, unknown[]>
  semesterChecks?: Record<string, boolean>
  jamPractice?: Record<string, unknown>
  jamQuestions?: Record<string, unknown>
  dailyPractice?: Record<string, unknown>
}

export const STORAGE_KEY = 'cat-daily-progress-v1'

export function loadProgress(storage: Pick<Storage, 'getItem'>): ProgressState {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY) || 'null')
    if (saved && typeof saved.videos === 'object' && Array.isArray(saved.pauses)) return saved
  } catch { /* Empty or invalid local progress starts clean. */ }
  return { videos: {}, pauses: [], dark: true }
}

export function saveProgress(storage: Pick<Storage, 'setItem'>, state: ProgressState) {
  storage.setItem(STORAGE_KEY, JSON.stringify(state))
}

export function serializeProgress(state: ProgressState, exportedAt = new Date().toISOString()) {
  return JSON.stringify({ version: 1, exportedAt, progress: state }, null, 2)
}

export function parseProgressImport(text: string, current: ProgressState): ProgressState | null {
  try {
    const data = JSON.parse(text)
    const imported = data.progress || data
    if (!imported.videos || typeof imported.videos !== 'object' || !Array.isArray(imported.pauses)) return null
    return {
      ...current,
      videos: { ...current.videos, ...imported.videos },
      pauses: imported.pauses,
      unavailable: { ...current.unavailable, ...imported.unavailable },
      jamPauses: Array.isArray(imported.jamPauses) ? imported.jamPauses : current.jamPauses,
      semesterTasks: { ...current.semesterTasks, ...imported.semesterTasks },
      semesterChecks: { ...current.semesterChecks, ...imported.semesterChecks },
      jamPractice: { ...current.jamPractice, ...imported.jamPractice },
      jamQuestions: { ...current.jamQuestions, ...imported.jamQuestions },
      dailyPractice: { ...current.dailyPractice, ...imported.dailyPractice },
    }
  } catch { return null }
}
