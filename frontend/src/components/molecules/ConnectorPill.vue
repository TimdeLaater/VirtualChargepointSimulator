<script setup lang="ts">
import type { ConnectorStatus } from '@/types/api'

defineProps<{
  connector: ConnectorStatus
}>()

function statusColor(status: string) {
  switch (status) {
    case 'Available': return 'bg-status-available/15 text-status-available'
    case 'Occupied': return 'bg-status-occupied/15 text-status-occupied'
    case 'Faulted': return 'bg-status-faulted/15 text-status-faulted'
    default: return 'bg-status-disconnected/15 text-status-disconnected'
  }
}
</script>

<template>
  <span
    class="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium"
    :class="statusColor(connector.status)"
  >
    Connector {{ connector.connector_id }} — {{ connector.status }}
  </span>
</template>
