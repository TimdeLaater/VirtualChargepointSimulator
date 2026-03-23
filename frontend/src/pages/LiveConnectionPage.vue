<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import type { Connection, ConnectionStatusResponse } from '@/types/api'
import { connectionsApi } from '@/api/connections'
import { messagesApi } from '@/api/messages'
import { useConnectionsStore } from '@/stores/connections'
import StatusBadge from '@/components/atoms/StatusBadge.vue'
import StatusDot from '@/components/atoms/StatusDot.vue'
import EVSECard from '@/components/molecules/EVSECard.vue'
import MessageLog from '@/components/organisms/MessageLog.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'

const props = defineProps<{
  id: string
}>()

const router = useRouter()
const connectionsStore = useConnectionsStore()

const connection = ref<Connection | null>(null)
const status = ref<ConnectionStatusResponse | null>(null)
const loading = ref(true)

// Send message form
const showSendForm = ref(false)
const sendAction = ref('')
const sendPayload = ref('{}')
const sending = ref(false)

// Reset dialog
const showReset = ref(false)

// Boot
const booting = ref(false)

let statusPollTimer: ReturnType<typeof setInterval>

async function fetchData() {
  try {
    const [connRes, statusRes] = await Promise.all([
      connectionsApi.get(props.id),
      connectionsApi.status(props.id).catch(() => null),
    ])
    connection.value = connRes.data
    if (statusRes) status.value = statusRes.data
  } catch {
    // Connection might not exist
  } finally {
    loading.value = false
  }
}

async function pollStatus() {
  try {
    const { data } = await connectionsApi.status(props.id)
    status.value = data
  } catch {
    // Station not in engine — refetch connection to get DB status/error
    try {
      const { data } = await connectionsApi.get(props.id)
      connection.value = data
    } catch {
      // gone
    }
  }
}

async function disconnect() {
  try {
    await connectionsApi.delete(props.id)
    await connectionsStore.fetchConnections()
    router.push('/')
  } catch {
    // handled
  }
}

async function sendMessage() {
  if (!sendAction.value) return
  sending.value = true
  try {
    let payload = {}
    try { payload = JSON.parse(sendPayload.value) } catch { /* use empty */ }
    await messagesApi.send(props.id, { action: sendAction.value, payload })
    sendAction.value = ''
    sendPayload.value = '{}'
    showSendForm.value = false
  } finally {
    sending.value = false
  }
}

async function sendBoot() {
  booting.value = true
  try {
    await connectionsApi.boot(props.id)
    await pollStatus()
  } finally {
    booting.value = false
  }
}

async function resetStation(type: string) {
  try {
    await messagesApi.send(props.id, {
      action: 'Reset',
      payload: { type },
    })
  } finally {
    showReset.value = false
  }
}

onMounted(() => {
  fetchData()
  statusPollTimer = setInterval(pollStatus, 3000)
})

onUnmounted(() => clearInterval(statusPollTimer))
</script>

<template>
  <div v-if="loading" class="p-6 text-[13px] text-muted-foreground">Loading...</div>

  <div v-else-if="!connection" class="p-6 text-[13px] text-muted-foreground">
    Connection not found.
  </div>

  <div v-else class="flex flex-col h-full">
    <!-- Header -->
    <div class="px-6 py-4 border-b border-border shrink-0">
      <div class="flex items-center gap-3">
        <h1 class="text-[19px] font-medium text-foreground">{{ connection.name }}</h1>
        <StatusBadge :status="connection.status" />
      </div>
      <div class="flex items-center justify-between mt-1">
        <div class="text-[12px] text-muted-foreground">
          {{ connection.station_id }}
          <template v-if="status"> · {{ status.ocpp_version }}</template>
        </div>
        <Button variant="outline" size="sm" class="text-[12px]" @click="disconnect">
          Disconnect
        </Button>
      </div>
    </div>

    <!-- Two-panel body -->
    <div class="flex flex-1 min-h-0">
      <!-- Left panel: EVSEs + actions -->
      <div class="w-[55%] min-w-[480px] max-w-[640px] overflow-auto p-4 border-r border-border">
        <!-- EVSE cards -->
        <div v-if="status?.evses?.length" class="flex gap-4 overflow-x-auto pb-2">
          <EVSECard
            v-for="evse in status.evses"
            :key="evse.evse_id"
            :evse="evse"
            :connection-id="id"
            @refresh="pollStatus"
          />
        </div>
        <div v-else class="py-4">
          <div v-if="connection.status === 'connecting'" class="flex items-center gap-2 text-[13px] text-muted-foreground">
            <StatusDot status="connecting" /> Connecting...
          </div>
          <div v-else-if="connection.status === 'error'" class="rounded-lg border border-status-faulted/30 bg-status-faulted/5 p-4">
            <div class="flex items-center gap-2 text-[13px] font-medium text-status-faulted">
              <StatusDot status="faulted" /> Connection failed
            </div>
            <p class="text-[12px] text-status-faulted/80 mt-1 font-mono">
              {{ connection.error_message ?? 'Unknown error' }}
            </p>
          </div>
          <div v-else class="text-[13px] text-muted-foreground">
            No EVSE data available. Try sending a BootNotification.
          </div>
        </div>

        <!-- Station actions -->
        <div class="mt-6 pt-4 border-t border-border">
          <div class="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              class="text-[12px]"
              :disabled="booting"
              @click="sendBoot"
            >
              {{ booting ? 'Booting...' : 'Boot' }}
            </Button>
            <Button
              variant="outline"
              size="sm"
              class="text-[12px]"
              @click="showSendForm = !showSendForm"
            >
              Send message
            </Button>
            <Button variant="outline" size="sm" class="text-[12px]" @click="showReset = true">
              Reset
            </Button>
          </div>

          <!-- Inline send form -->
          <div v-if="showSendForm" class="mt-3 space-y-2 max-w-md">
            <Input v-model="sendAction" placeholder="Action (e.g. TriggerMessage)" class="text-[12px]" />
            <textarea
              v-model="sendPayload"
              rows="4"
              class="w-full rounded-lg border border-border bg-background px-3 py-2 text-[12px] font-mono focus:outline-none focus:ring-1 focus:ring-ring resize-none"
              placeholder='{"key": "value"}'
            />
            <div class="flex gap-2">
              <Button size="sm" class="text-[12px]" :disabled="sending || !sendAction" @click="sendMessage">
                {{ sending ? 'Sending...' : 'Send' }}
              </Button>
              <Button variant="ghost" size="sm" class="text-[12px]" @click="showSendForm = false">
                Cancel
              </Button>
            </div>
          </div>
        </div>
      </div>

      <!-- Right panel: Message log -->
      <div class="flex-1 min-w-[320px]">
        <MessageLog :connection-id="id" />
      </div>
    </div>

    <!-- Reset dialog -->
    <Dialog v-model:open="showReset">
      <DialogContent class="max-w-sm">
        <DialogHeader>
          <DialogTitle>Reset station</DialogTitle>
        </DialogHeader>
        <p class="text-[13px] text-muted-foreground py-2">
          Choose a reset type for {{ connection.station_id }}.
        </p>
        <DialogFooter class="gap-2">
          <Button variant="outline" @click="showReset = false">Cancel</Button>
          <Button variant="outline" @click="resetStation('OnIdle')">Soft reset</Button>
          <Button variant="destructive" @click="resetStation('Immediate')">Hard reset</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
