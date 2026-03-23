<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
}>()

const colorClass = computed(() => {
  switch (props.status) {
    case 'connected': case 'connecting': return 'bg-status-connected'
    case 'occupied': return 'bg-status-occupied'
    case 'available': case 'Available': return 'bg-status-available'
    case 'faulted': case 'Faulted': return 'bg-status-faulted'
    case 'pending': return 'bg-status-pending'
    default: return 'bg-status-disconnected'
  }
})

const shouldPulse = computed(() =>
  props.status === 'connected' || props.status === 'connecting'
)
</script>

<template>
  <span
    class="inline-block w-[7px] h-[7px] rounded-full shrink-0"
    :class="[colorClass, shouldPulse ? 'animate-status-pulse' : '']"
  />
</template>
