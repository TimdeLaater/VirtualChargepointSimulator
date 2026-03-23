<script setup lang="ts">
import { ref } from 'vue'
import type { BackofficeConfig } from '@/types/api'
import { backofficeConfigsApi } from '@/api/backofficeConfigs'
import TagPill from '@/components/atoms/TagPill.vue'
import { Button } from '@/components/ui/button'

const props = defineProps<{
  config: BackofficeConfig
}>()

defineEmits<{
  edit: [id: string]
  use: [id: string]
  delete: [id: string]
}>()

const testing = ref(false)
const testResult = ref<string | null>(null)

async function testConnection() {
  testing.value = true
  testResult.value = null
  try {
    const { data } = await backofficeConfigsApi.test(props.config.id)
    testResult.value = `Connected in ${data.latency_ms}ms`
  } catch (err: unknown) {
    // The 502 response still has a JSON body with the error detail
    if (err && typeof err === 'object' && 'response' in err) {
      const resp = (err as { response: { data?: { detail?: string } } }).response
      testResult.value = resp.data?.detail ?? 'Connection refused'
    } else {
      testResult.value = 'Connection refused'
    }
  } finally {
    testing.value = false
    setTimeout(() => { testResult.value = null }, 5000)
  }
}
</script>

<template>
  <div class="relative border border-border rounded-xl p-4 bg-card hover:border-muted-foreground/30 transition-colors">
    <button
      class="absolute top-3 right-3 p-1 rounded-md text-muted-foreground/50 hover:text-status-faulted hover:bg-status-faulted/10 transition-colors"
      title="Delete"
      @click="$emit('delete', config.id)"
    >
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M3 6h18" /><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" /><path d="M10 11v6" /><path d="M14 11v6" />
      </svg>
    </button>
    <div class="text-[14px] font-medium text-foreground pr-6">{{ config.name }}</div>
    <div class="text-[12px] text-muted-foreground mt-0.5 font-mono truncate">
      {{ config.ws_url }}
    </div>

    <div class="flex flex-wrap gap-1.5 mt-3">
      <TagPill color="blue">Profile {{ config.security_profile }}</TagPill>
    </div>

    <div
      v-if="testResult"
      class="mt-3 text-[11px] px-2 py-1 rounded-md"
      :class="testResult.startsWith('Connected') ? 'bg-status-connected/10 text-status-connected' : 'bg-status-faulted/10 text-status-faulted'"
    >
      {{ testResult }}
    </div>

    <div class="flex gap-2 mt-4">
      <Button variant="ghost" size="sm" class="text-[12px]" @click="$emit('edit', config.id)">Edit</Button>
      <Button variant="ghost" size="sm" class="text-[12px]" :disabled="testing" @click="testConnection">
        {{ testing ? 'Testing...' : 'Test connection' }}
      </Button>
      <Button variant="outline" size="sm" class="text-[12px]" @click="$emit('use', config.id)">Use</Button>
    </div>
  </div>
</template>
