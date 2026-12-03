import { apiClient } from '../lib/apiClient'
import type { PreferencesResponse, PreferencesUpdate } from '../types/api'

const path = (subjectId: string) => `/subjects/${encodeURIComponent(subjectId)}/preferences`

/** The explanation preferences of the signed-in student (change `student-learning-profile`). */
export const preferenceService = {
  async get(subjectId: string): Promise<PreferencesResponse> {
    const { data } = await apiClient.get<PreferencesResponse>(path(subjectId))
    return data
  },

  /** Replaces both choices of the subject; a missing or null one means "no preference". */
  async replace(subjectId: string, update: PreferencesUpdate): Promise<PreferencesResponse> {
    const { data } = await apiClient.put<PreferencesResponse>(path(subjectId), update)
    return data
  },

  async remove(subjectId: string): Promise<void> {
    await apiClient.delete(path(subjectId))
  },

  /** Removes the choices of every subject; the backend allows it with its own switch off. */
  async removeAll(): Promise<void> {
    await apiClient.delete('/users/me/preferences')
  },
}
