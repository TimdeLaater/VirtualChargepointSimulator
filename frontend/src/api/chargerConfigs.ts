import { client } from './client'
import type { ChargerConfig, ChargerConfigCreate, ChargerConfigUpdate } from '@/types/api'

export const chargerConfigsApi = {
  list: () => client.get<ChargerConfig[]>('/charger-configs'),
  get: (id: string) => client.get<ChargerConfig>(`/charger-configs/${id}`),
  create: (data: ChargerConfigCreate) => client.post<ChargerConfig>('/charger-configs', data),
  update: (id: string, data: ChargerConfigUpdate) => client.put<ChargerConfig>(`/charger-configs/${id}`, data),
  delete: (id: string) => client.delete(`/charger-configs/${id}`),
}
