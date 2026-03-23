import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Connection, ConnectionStatusResponse } from '@/types/api'
import { connectionsApi } from '@/api/connections'

export const useConnectionsStore = defineStore('connections', () => {
  const connections = ref<Connection[]>([])
  const statusMap = ref<Map<string, ConnectionStatusResponse>>(new Map())
  const loading = ref(false)

  async function fetchConnections() {
    loading.value = true
    try {
      const { data } = await connectionsApi.list()
      connections.value = data
    } finally {
      loading.value = false
    }
  }

  async function fetchStatus(connectionId: string) {
    try {
      const { data } = await connectionsApi.status(connectionId)
      statusMap.value.set(connectionId, data)
    } catch {
      // Connection might be disconnected
    }
  }

  function getConnection(id: string) {
    return connections.value.find(c => c.id === id)
  }

  function getStatus(id: string) {
    return statusMap.value.get(id)
  }

  return { connections, statusMap, loading, fetchConnections, fetchStatus, getConnection, getStatus }
})
