import { client } from './client'
import type { Message, SendMessageRequest } from '@/types/api'

export const messagesApi = {
  list: (connectionId: string, params?: { limit?: number; action?: string; direction?: string }) =>
    client.get<Message[]>(`/connections/${connectionId}/messages`, { params }),
  send: (connectionId: string, data: SendMessageRequest) =>
    client.post<{ status: string; response: Record<string, unknown> }>(
      `/connections/${connectionId}/messages/send`, data
    ),
}
