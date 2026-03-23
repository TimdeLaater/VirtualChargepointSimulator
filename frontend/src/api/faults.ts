import { client } from './client'
import type { FaultRequest, RecoverRequest } from '@/types/api'

export const faultsApi = {
  inject: (connectionId: string, data: FaultRequest) =>
    client.post(`/connections/${connectionId}/fault`, data),
  recover: (connectionId: string, data: RecoverRequest) =>
    client.post(`/connections/${connectionId}/recover`, data),
}
