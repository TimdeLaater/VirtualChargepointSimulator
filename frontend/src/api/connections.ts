import { client } from './client'
import type { Connection, ConnectionCreate, ConnectionStatusResponse } from '@/types/api'

export const connectionsApi = {
  list: () => client.get<Connection[]>('/connections'),
  get: (id: string) => client.get<Connection>(`/connections/${id}`),
  create: (data: ConnectionCreate) => client.post<Connection>('/connections', data),
  delete: (id: string) => client.delete(`/connections/${id}`),
  status: (id: string) => client.get<ConnectionStatusResponse>(`/connections/${id}/status`),
  boot: (id: string) => client.post<{ status: string; booted: boolean }>(`/connections/${id}/boot`),
}
