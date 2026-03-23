import { client } from './client'
import type { Session, SessionStartRequest, SessionStopRequest } from '@/types/api'

export const sessionsApi = {
  list: (connectionId: string) => client.get<Session[]>(`/connections/${connectionId}/sessions`),
  get: (sessionId: string) => client.get<Session>(`/sessions/${sessionId}`),
  start: (connectionId: string, data: SessionStartRequest) =>
    client.post<{ status: string; transaction_id: string; session_id: string }>(
      `/connections/${connectionId}/sessions/start`, data
    ),
  stop: (connectionId: string, data: SessionStopRequest) =>
    client.post<{ status: string; transaction_id: string; energy_kwh: number }>(
      `/connections/${connectionId}/sessions/stop`, data
    ),
}
