<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  data: Record<string, unknown>
}>()

const formatted = computed(() => JSON.stringify(props.data, null, 2))
</script>

<template>
  <pre
    class="bg-muted rounded-lg border border-border p-2 text-[11px] font-mono max-h-[160px] overflow-auto whitespace-pre-wrap break-all"
  >{{ formatted }}</pre>
</template>
