import { client } from './client'
import type { Preset } from '@/types/api'

export const presetsApi = {
  list: () => client.get<Preset[]>('/presets'),
  get: (id: string) => client.get<Preset>(`/presets/${id}`),
}
