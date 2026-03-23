<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  direction: 'Inbox' | 'Outbox'
}>()

const isOutbound = computed(() => props.direction === 'Outbox')
</script>

<template>
  <span
    class="text-[12px] font-medium"
    :class="isOutbound ? 'text-msg-outbound' : 'text-msg-inbound'"
  >
    {{ isOutbound ? '→' : '←' }}
  </span>
</template>
