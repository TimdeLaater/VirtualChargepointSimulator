<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  status: string
  label?: string
}>()

const display = computed(() => props.label ?? props.status)

const classes = computed(() => {
  switch (props.status) {
    case 'connected': case 'connecting':
      return 'bg-status-connected/15 text-status-connected'
    case 'occupied':
      return 'bg-status-occupied/15 text-status-occupied'
    case 'available': case 'Available':
      return 'bg-status-available/15 text-status-available'
    case 'faulted': case 'Faulted':
      return 'bg-status-faulted/15 text-status-faulted'
    case 'pending':
      return 'bg-status-pending/15 text-status-pending'
    default:
      return 'bg-status-disconnected/15 text-status-disconnected'
  }
})
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-medium"
    :class="classes"
  >
    <span class="inline-block w-[5px] h-[5px] rounded-full bg-current" />
    {{ display }}
  </span>
</template>
