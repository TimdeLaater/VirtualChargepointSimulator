<script setup lang="ts">
import { computed, ref } from 'vue'
import type { EVSEStatus } from '@/types/api'
import StatusBadge from '@/components/atoms/StatusBadge.vue'
import MetricTile from '@/components/atoms/MetricTile.vue'
import ConnectorPill from '@/components/molecules/ConnectorPill.vue'
import RFIDReader from '@/components/molecules/RFIDReader.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { sessionsApi } from '@/api/sessions'
import { faultsApi } from '@/api/faults'

const props = defineProps<{
  evse: EVSEStatus
  connectionId: string
}>()

const emit = defineEmits<{
  refresh: []
}>()

const isOccupied = computed(() => props.evse.status === 'Occupied' || !!props.evse.active_session)
const isFaulted = computed(() => props.evse.status === 'Faulted')

const borderClass = computed(() => {
  if (isFaulted.value) return 'border-status-faulted/40 bg-status-faulted/5'
  if (isOccupied.value) return 'border-status-occupied/40 bg-status-occupied/5'
  if (props.evse.status === 'Available') return 'border-status-available/40'
  return 'border-border'
})

// RFID token config
const idToken = ref('VCPS-TOKEN-001')
const showTokenEdit = ref(false)

// Fault injection
const injecting = ref(false)

function formatDuration(seconds: number) {
  const m = Math.floor(seconds / 60)
  const h = Math.floor(m / 60)
  if (h > 0) return `${h}h ${m % 60}m`
  return `${m}m`
}

async function stopSession() {
  try {
    await sessionsApi.stop(props.connectionId, {
      evse_id: props.evse.evse_id,
      stop_reason: 'Local',
    })
    emit('refresh')
  } catch {
    // handled
  }
}

async function injectFault() {
  injecting.value = true
  try {
    await faultsApi.inject(props.connectionId, {
      evse_id: props.evse.evse_id,
      connector_id: props.evse.connectors[0]?.connector_id ?? 1,
    })
    emit('refresh')
  } finally {
    injecting.value = false
  }
}

async function recoverFault() {
  try {
    await faultsApi.recover(props.connectionId, {
      evse_id: props.evse.evse_id,
      connector_id: props.evse.connectors[0]?.connector_id ?? 1,
    })
    emit('refresh')
  } catch {
    // handled
  }
}
</script>

<template>
  <div
    class="border rounded-xl p-4 min-w-[260px] max-w-[320px] transition-colors"
    :class="borderClass"
  >
    <!-- Header -->
    <div class="flex items-center justify-between mb-2">
      <span class="text-[14px] font-medium text-foreground">EVSE {{ evse.evse_id }}</span>
      <StatusBadge :status="evse.status" />
    </div>

    <!-- Connectors -->
    <div class="flex flex-wrap gap-1.5 mb-3">
      <ConnectorPill
        v-for="conn in evse.connectors"
        :key="conn.connector_id"
        :connector="conn"
      />
    </div>

    <!-- RFID Reader + token config (only when not occupied) -->
    <div v-if="!isOccupied" class="py-3">
      <div class="flex justify-center">
        <RFIDReader
          :connection-id="connectionId"
          :evse-id="evse.evse_id"
          :id-token="idToken"
        />
      </div>
      <!-- Token edit -->
      <div class="mt-2 flex items-center justify-center gap-1">
        <template v-if="showTokenEdit">
          <Input
            v-model="idToken"
            class="h-6 text-[11px] w-36 font-mono"
            placeholder="Token ID"
            @keyup.enter="showTokenEdit = false"
          />
          <Button variant="ghost" size="sm" class="h-6 text-[10px] px-1.5" @click="showTokenEdit = false">
            OK
          </Button>
        </template>
        <button
          v-else
          class="text-[10px] text-muted-foreground hover:text-foreground transition-colors"
          @click="showTokenEdit = true"
        >
          Token: {{ idToken }}
        </button>
      </div>
    </div>

    <!-- Session stats (only when occupied) -->
    <template v-if="isOccupied && evse.active_session">
      <div class="grid grid-cols-2 gap-2 mt-3">
        <MetricTile label="Power" :value="evse.active_session.power_kw.toFixed(1)" unit="kW" />
        <MetricTile label="Energy" :value="evse.active_session.energy_kwh.toFixed(1)" unit="kWh" />
        <MetricTile label="SoC" :value="evse.active_session.soc" unit="%" />
        <MetricTile
          label="Duration"
          :value="formatDuration(evse.active_session.duration_seconds)"
        />
      </div>
    </template>

    <!-- Actions -->
    <div class="flex flex-wrap gap-2 mt-4">
      <Button
        v-if="isOccupied"
        variant="destructive"
        size="sm"
        class="text-[12px]"
        @click="stopSession"
      >
        Stop session
      </Button>

      <Button
        v-if="isFaulted"
        variant="outline"
        size="sm"
        class="text-[12px]"
        @click="recoverFault"
      >
        Recover
      </Button>

      <Button
        v-if="!isFaulted && !isOccupied"
        variant="outline"
        size="sm"
        class="text-[12px] text-status-faulted hover:bg-status-faulted/10"
        :disabled="injecting"
        @click="injectFault"
      >
        {{ injecting ? 'Injecting...' : 'Inject fault' }}
      </Button>
    </div>
  </div>
</template>
