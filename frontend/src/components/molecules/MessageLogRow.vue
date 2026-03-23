<script setup lang="ts">
import { ref, computed } from 'vue'
import type { Message } from '@/types/api'
import DirectionArrow from '@/components/atoms/DirectionArrow.vue'
import JsonViewer from '@/components/atoms/JsonViewer.vue'

const props = defineProps<{
  message: Message
}>()

const expanded = ref(false)

const timestamp = computed(() => {
  const d = new Date(props.message.timestamp)
  return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
})

const summary = computed(() => {
  const p = props.message.payload
  const parts: string[] = []
  if (p.eventType) parts.push(String(p.eventType))
  if (p.seqNo !== undefined) parts.push(`seqNo ${p.seqNo}`)
  if (p.status) parts.push(String(p.status))
  return parts.join(' · ') || ''
})
</script>

<template>
  <div
    class="cursor-pointer hover:bg-accent/30 transition-colors"
    @click="expanded = !expanded"
  >
    <!-- Collapsed row -->
    <div class="flex items-center gap-2 px-3 h-[36px] text-[12px]">
      <DirectionArrow :direction="message.direction" />
      <span class="font-medium text-foreground truncate min-w-[140px]">
        {{ message.action }}
      </span>
      <span class="text-[11px] text-muted-foreground truncate flex-1">
        {{ summary }}
      </span>
      <span class="text-[10px] text-muted-foreground shrink-0 tabular-nums">
        {{ timestamp }}
      </span>
    </div>

    <!-- Expanded payload -->
    <div v-if="expanded" class="px-3 pb-3 pl-8">
      <JsonViewer :data="message.payload" />
    </div>
  </div>
</template>
