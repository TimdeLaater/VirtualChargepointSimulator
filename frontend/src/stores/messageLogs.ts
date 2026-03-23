import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { Message } from '@/types/api'
import { messagesApi } from '@/api/messages'

export const useMessageLogsStore = defineStore('messageLogs', () => {
  const messagesMap = ref<Map<string, Message[]>>(new Map())

  async function fetchMessages(connectionId: string, params?: { limit?: number; action?: string; direction?: string }) {
    const { data } = await messagesApi.list(connectionId, params)
    const existing = messagesMap.value.get(connectionId) ?? []
    const existingIds = new Set(existing.map(m => m.id))
    const newMessages = data.filter(m => !existingIds.has(m.id))
    if (newMessages.length) {
      const all = [...existing, ...newMessages]
      messagesMap.value.set(connectionId, all.slice(-200))
    }
    return data
  }

  function getMessages(connectionId: string) {
    return messagesMap.value.get(connectionId) ?? []
  }

  function clearMessages(connectionId: string) {
    messagesMap.value.delete(connectionId)
  }

  return { messagesMap, fetchMessages, getMessages, clearMessages }
})
