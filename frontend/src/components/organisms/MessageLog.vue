<script setup lang="ts">
import { ref, watch, nextTick, onMounted, onUnmounted } from 'vue'
import type { Message } from '@/types/api'
import { messagesApi } from '@/api/messages'
import MessageLogRow from '@/components/molecules/MessageLogRow.vue'
import { Button } from '@/components/ui/button'
import { ScrollArea } from '@/components/ui/scroll-area'

const props = defineProps<{
  connectionId: string
}>()

const messages = ref<Message[]>([])
const autoScroll = ref(true)
const logEl = ref<HTMLElement>()
let pollTimer: ReturnType<typeof setInterval>

async function poll() {
  try {
    const { data } = await messagesApi.list(props.connectionId, { limit: 50 })
    // Merge new messages
    const existingIds = new Set(messages.value.map(m => m.id))
    const newMsgs = data.filter(m => !existingIds.has(m.id))
    if (newMsgs.length) {
      messages.value.push(...newMsgs)
      if (messages.value.length > 200) {
        messages.value = messages.value.slice(-200)
      }
    }
  } catch {
    // Connection might be disconnected
  }
}

watch(messages, async () => {
  if (!autoScroll.value) return
  await nextTick()
  logEl.value?.scrollTo({ top: logEl.value.scrollHeight, behavior: 'smooth' })
}, { deep: true })

onMounted(() => {
  poll()
  pollTimer = setInterval(poll, 1500)
})

onUnmounted(() => clearInterval(pollTimer))
</script>

<template>
  <div class="flex flex-col h-full">
    <!-- Header -->
    <div class="flex items-center justify-between px-3 py-2 border-b border-border shrink-0">
      <span class="text-[14px] font-medium text-foreground">Message log</span>
      <Button
        variant="ghost"
        size="sm"
        class="text-[11px] h-6"
        :class="autoScroll ? 'text-status-connected' : 'text-muted-foreground'"
        @click="autoScroll = !autoScroll"
      >
        {{ autoScroll ? '↓ auto' : '↓ paused' }}
      </Button>
    </div>

    <!-- Log -->
    <div ref="logEl" class="flex-1 overflow-auto divide-y divide-border">
      <div v-if="!messages.length" class="p-4 text-center text-[12px] text-muted-foreground">
        Waiting for messages...
      </div>
      <MessageLogRow
        v-for="msg in messages"
        :key="msg.id"
        :message="msg"
      />
    </div>
  </div>
</template>
