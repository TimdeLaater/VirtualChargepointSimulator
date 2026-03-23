import { client } from './client'
import type { BackofficeConfig, BackofficeConfigCreate, BackofficeConfigUpdate, TestConnectionResult } from '@/types/api'

export const backofficeConfigsApi = {
  list: () => client.get<BackofficeConfig[]>('/backoffice-configs'),
  get: (id: string) => client.get<BackofficeConfig>(`/backoffice-configs/${id}`),
  create: (data: BackofficeConfigCreate) => client.post<BackofficeConfig>('/backoffice-configs', data),
  update: (id: string, data: BackofficeConfigUpdate) => client.put<BackofficeConfig>(`/backoffice-configs/${id}`, data),
  delete: (id: string) => client.delete(`/backoffice-configs/${id}`),
  test: (id: string) => client.post<TestConnectionResult>(`/backoffice-configs/${id}/test`),
}
