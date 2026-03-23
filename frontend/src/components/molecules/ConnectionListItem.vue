<script setup lang="ts">
import { computed, ref } from 'vue'
import type { Connection } from '@/types/api'
import { connectionsApi } from '@/api/connections'
import { useConnectionsStore } from '@/stores/connections'
import StatusBadge from '@/components/atoms/StatusBadge.vue'
import { Button } from '@/components/ui/button'
import { useRouter } from 'vue-router'

const props = defineProps<{
  connection: Connection
}>()

const router = useRouter()
const connectionsStore = useConnectionsStore()
const reconnecting = ref(false)

const timeAgo = computed(() => {
  const date = props.connection.connected_at ?? props.connection.created_at
  const diff = Date.now() - new Date(date).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins} min ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  const days = Math.floor(hours / 24)
  return days === 1 ? 'yesterday' : `${days} days ago`
})

const isDisconnected = computed(() =>
  props.connection.status === 'disconnected' || props.connection.status === 'error'
)

function viewConnection() {
  router.push(`/connections/${props.connection.id}`)
}

async function reconnect() {
  reconnecting.value = true
  try {
    const { data: conn } = await connectionsApi.create({
      name: props.connection.name,
      station_id: props.connection.station_id,
      charger_config_id: props.connection.charger_config_id,
      backoffice_config_id: props.connection.backoffice_config_id,
    })
    await connectionsStore.fetchConnections()
    router.push(`/connections/${conn.id}`)
  } finally {
    reconnecting.value = false
  }
}
</script>

<template>
  <div
    class="flex items-center justify-between px-4 py-3 hover:bg-accent/50 transition-colors cursor-pointer"
    @click="viewConnection"
  >
    <div class="min-w-0 flex-1">
      <div class="flex items-center gap-2">
        <span class="text-[13px] font-medium text-foreground truncate">
          {{ connection.name }}
        </span>
        <StatusBadge :status="connection.status" />
      </div>
      <div class="text-[12px] text-muted-foreground mt-0.5">
        {{ connection.station_id }} · {{ timeAgo }}
      </div>
    </div>
    <Button
      v-if="connection.status === 'connected' || connection.status === 'connecting'"
      variant="ghost"
      size="sm"
      class="text-[12px] shrink-0"
      @click.stop="viewConnection"
    >
      View
    </Button>
    <Button
      v-else-if="isDisconnected"
      variant="outline"
      size="sm"
      class="text-[12px] shrink-0"
      :disabled="reconnecting"
      @click.stop="reconnect"
    >
      {{ reconnecting ? 'Reconnecting...' : 'Reconnect' }}
    </Button>
  </div>
</template>
