<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { ChargerConfig, BackofficeConfig, ConnectionCreate } from '@/types/api'
import { chargerConfigsApi } from '@/api/chargerConfigs'
import { backofficeConfigsApi } from '@/api/backofficeConfigs'
import { connectionsApi } from '@/api/connections'
import { useConnectionsStore } from '@/stores/connections'
import TagPill from '@/components/atoms/TagPill.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

const route = useRoute()
const router = useRouter()
const connectionsStore = useConnectionsStore()

const step = ref(1)
const chargerConfigs = ref<ChargerConfig[]>([])
const backofficeConfigs = ref<BackofficeConfig[]>([])
const loading = ref(true)
const connecting = ref(false)

const selectedChargerId = ref<string | null>(route.query.charger_config_id as string ?? null)
const selectedBackofficeId = ref<string | null>(route.query.backoffice_config_id as string ?? null)

const form = ref({
  station_id: '',
  name: '',
  basic_auth_password: '',
})

const selectedCharger = computed(() =>
  chargerConfigs.value.find(c => c.id === selectedChargerId.value)
)

// Auto-generate station ID when charger is selected
function generateStationId() {
  if (selectedCharger.value && !form.value.station_id) {
    const prefix = selectedCharger.value.vendor_name.toUpperCase().slice(0, 4)
    form.value.station_id = `VCPS-${prefix}-${String(Math.floor(Math.random() * 1000)).padStart(3, '0')}`
  }
}

async function connect() {
  if (!selectedChargerId.value || !selectedBackofficeId.value) return
  connecting.value = true
  try {
    const data: ConnectionCreate = {
      name: form.value.name || form.value.station_id,
      station_id: form.value.station_id,
      charger_config_id: selectedChargerId.value,
      backoffice_config_id: selectedBackofficeId.value,
      basic_auth_user: form.value.station_id,
      basic_auth_password: form.value.basic_auth_password || null,
    }
    const { data: conn } = await connectionsApi.create(data)
    await connectionsStore.fetchConnections()
    router.push(`/connections/${conn.id}`)
  } finally {
    connecting.value = false
  }
}

onMounted(async () => {
  try {
    const [chargerRes, backofficeRes] = await Promise.all([
      chargerConfigsApi.list(),
      backofficeConfigsApi.list(),
    ])
    chargerConfigs.value = chargerRes.data
    backofficeConfigs.value = backofficeRes.data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="p-6 max-w-3xl mx-auto">
    <h1 class="text-[19px] font-medium text-foreground mb-6">New connection</h1>

    <!-- Stepper -->
    <div class="flex items-center gap-2 mb-8">
      <template v-for="(label, i) in ['Charger config', 'Backoffice', 'Details']" :key="i">
        <div
          class="flex items-center gap-1.5 text-[12px] cursor-pointer"
          :class="step === i + 1 ? 'text-foreground font-medium' : 'text-muted-foreground'"
          @click="step = i + 1"
        >
          <span
            class="w-5 h-5 rounded-full flex items-center justify-center text-[11px]"
            :class="step > i + 1 ? 'bg-status-connected text-white' : step === i + 1 ? 'bg-foreground text-background' : 'bg-muted text-muted-foreground'"
          >
            {{ step > i + 1 ? '✓' : i + 1 }}
          </span>
          {{ label }}
        </div>
        <span v-if="i < 2" class="w-8 h-px bg-border" />
      </template>
    </div>

    <div v-if="loading" class="text-[13px] text-muted-foreground">Loading...</div>

    <template v-else>
      <!-- Step 1: Charger config -->
      <div v-if="step === 1">
        <p class="text-[13px] text-muted-foreground mb-4">Select a charger config from your library.</p>

        <div v-if="chargerConfigs.length" class="grid grid-cols-2 gap-3">
          <div
            v-for="config in chargerConfigs"
            :key="config.id"
            class="border rounded-xl p-4 cursor-pointer transition-colors"
            :class="selectedChargerId === config.id ? 'border-status-connected bg-status-connected/5' : 'border-border hover:border-muted-foreground/30'"
            @click="selectedChargerId = config.id"
          >
            <div class="text-[13px] font-medium text-foreground">{{ config.name }}</div>
            <div class="text-[11px] text-muted-foreground mt-1">
              {{ config.vendor_name }} {{ config.model }}
            </div>
            <div class="flex flex-wrap gap-1 mt-2">
              <TagPill color="purple">{{ config.evse_count }} EVSE</TagPill>
              <TagPill color="blue">{{ config.ocpp_version }}</TagPill>
            </div>
          </div>

          <div
            class="border border-dashed rounded-xl p-4 cursor-pointer hover:border-muted-foreground/30 flex items-center justify-center"
            @click="router.push('/charger-configs/new')"
          >
            <span class="text-[13px] text-muted-foreground">+ Create new</span>
          </div>
        </div>

        <div v-else class="text-[13px] text-muted-foreground">
          No charger configs yet.
          <Button variant="link" class="text-[13px] p-0 h-auto" @click="router.push('/charger-configs/new')">
            Create one first
          </Button>
        </div>

        <div class="flex justify-end mt-6">
          <Button @click="step = 2" :disabled="!selectedChargerId">Next</Button>
        </div>
      </div>

      <!-- Step 2: Backoffice -->
      <div v-if="step === 2">
        <p class="text-[13px] text-muted-foreground mb-4">Select a backoffice to connect to.</p>

        <div v-if="backofficeConfigs.length" class="grid grid-cols-2 gap-3">
          <div
            v-for="config in backofficeConfigs"
            :key="config.id"
            class="border rounded-xl p-4 cursor-pointer transition-colors"
            :class="selectedBackofficeId === config.id ? 'border-status-connected bg-status-connected/5' : 'border-border hover:border-muted-foreground/30'"
            @click="selectedBackofficeId = config.id"
          >
            <div class="text-[13px] font-medium text-foreground">{{ config.name }}</div>
            <div class="text-[11px] text-muted-foreground mt-1 font-mono truncate">
              {{ config.ws_url }}
            </div>
            <div class="flex gap-1 mt-2">
              <TagPill color="blue">Profile {{ config.security_profile }}</TagPill>
            </div>
          </div>
        </div>

        <div v-else class="text-[13px] text-muted-foreground">
          No backoffice configs yet. Create one on the
          <Button variant="link" class="text-[13px] p-0 h-auto" @click="router.push('/backoffice-configs')">
            Backoffice configs
          </Button>
          page.
        </div>

        <div class="flex justify-between mt-6">
          <Button variant="outline" @click="step = 1">Back</Button>
          <Button @click="step = 3; generateStationId()" :disabled="!selectedBackofficeId">Next</Button>
        </div>
      </div>

      <!-- Step 3: Details -->
      <div v-if="step === 3" class="max-w-md space-y-4">
        <div>
          <label class="block text-[12px] font-medium text-foreground mb-1">
            Station ID
            <span class="font-normal text-muted-foreground">(wire ID sent to CPMS)</span>
          </label>
          <Input v-model="form.station_id" placeholder="VCPS-ALFEN-001" class="font-mono text-[12px]" />
        </div>
        <div>
          <label class="block text-[12px] font-medium text-foreground mb-1">
            Connection name
            <span class="font-normal text-muted-foreground">(your label)</span>
          </label>
          <Input v-model="form.name" :placeholder="form.station_id || 'alfen-local-01'" />
        </div>
        <div>
          <label class="block text-[12px] font-medium text-foreground mb-1">
            Basic Auth password
            <span class="font-normal text-muted-foreground">(leave empty if not required)</span>
          </label>
          <Input v-model="form.basic_auth_password" type="password" placeholder="Password" />
          <p class="text-[11px] text-muted-foreground mt-1">
            Username defaults to the Station ID. Required for Security Profile 1.
          </p>
        </div>

        <div class="flex justify-between mt-6">
          <Button variant="outline" @click="step = 2">Back</Button>
          <Button
            @click="connect"
            :disabled="connecting || !form.station_id"
          >
            {{ connecting ? 'Connecting...' : 'Connect' }}
          </Button>
        </div>
      </div>
    </template>
  </div>
</template>
