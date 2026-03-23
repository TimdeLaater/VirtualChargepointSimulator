<script setup lang="ts">
import type { ChargerConfig } from '@/types/api'
import TagPill from '@/components/atoms/TagPill.vue'
import { Button } from '@/components/ui/button'

defineProps<{
  config: ChargerConfig
}>()

const emit = defineEmits<{
  edit: [id: string]
  duplicate: [id: string]
  use: [id: string]
  delete: [id: string]
}>()
</script>

<template>
  <div class="relative border border-border rounded-xl p-4 bg-card hover:border-muted-foreground/30 transition-colors">
    <button
      class="absolute top-3 right-3 p-1 rounded-md text-muted-foreground/50 hover:text-status-faulted hover:bg-status-faulted/10 transition-colors"
      title="Delete"
      @click="emit('delete', config.id)"
    >
      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M3 6h18" /><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" /><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6" /><path d="M10 11v6" /><path d="M14 11v6" />
      </svg>
    </button>
    <div class="text-[14px] font-medium text-foreground pr-6">{{ config.name }}</div>
    <div class="text-[12px] text-muted-foreground mt-0.5">
      {{ config.vendor_name }} {{ config.model }}
    </div>
    <div v-if="config.firmware_version" class="text-[11px] text-muted-foreground mt-0.5">
      {{ config.firmware_version }}
    </div>

    <div class="flex flex-wrap gap-1.5 mt-3">
      <TagPill color="purple">{{ config.evse_count }} EVSE</TagPill>
      <TagPill
        v-for="ct in config.connector_types"
        :key="ct.type"
        color="teal"
      >
        {{ ct.max_power_kw ?? '?' }} kW {{ ct.current_type ?? '' }}
      </TagPill>
      <TagPill
        v-for="ct in config.connector_types"
        :key="'type-' + ct.type"
        color="gray"
      >
        {{ ct.type }}
      </TagPill>
      <TagPill color="blue">{{ config.ocpp_version }}</TagPill>
    </div>

    <div class="flex gap-2 mt-4">
      <Button variant="ghost" size="sm" class="text-[12px]" @click="emit('edit', config.id)">Edit</Button>
      <Button variant="ghost" size="sm" class="text-[12px]" @click="emit('duplicate', config.id)">Duplicate</Button>
      <Button variant="outline" size="sm" class="text-[12px]" @click="emit('use', config.id)">Use</Button>
    </div>
  </div>
</template>
