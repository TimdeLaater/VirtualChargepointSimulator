<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import type { Preset, PresetVariable, ChargerConfigCreate } from '@/types/api'
import { presetsApi } from '@/api/presets'
import { chargerConfigsApi } from '@/api/chargerConfigs'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'

const router = useRouter()

const step = ref(1)
const presets = ref<Preset[]>([])
const loading = ref(true)
const saving = ref(false)

// Form data
const selectedPresetId = ref<string | null>(null)
const form = ref<ChargerConfigCreate>({
  name: '',
  preset_id: 'custom',
  vendor_name: '',
  model: '',
  serial_number: '',
  firmware_version: '',
  evse_count: 1,
  connectors_per_evse: 1,
  connector_types: [],
  variable_store: {},
})

const rawVariables = ref<PresetVariable[]>([])

const selectedPreset = computed(() =>
  presets.value.find(p => p.preset_id === selectedPresetId.value)
)

const presetImages: Record<string, string> = {
  alfen_eve_single_pro: '/presets/alfen_eve_single_pro.png',
  alfen_eve_double_pro: '/presets/alfen_eve_double_pro.png',
  peblar_home: '/presets/peblar_home.png',
}

// Group variables by component for the editor
const variableGroups = computed(() => {
  const groups = new Map<string, PresetVariable[]>()
  for (const v of rawVariables.value) {
    if (!groups.has(v.component)) groups.set(v.component, [])
    groups.get(v.component)!.push(v)
  }
  return Array.from(groups.entries()).map(([component, variables]) => ({ component, variables }))
})

const defaultOpenComponents = new Set(['ChargingStation', 'Heartbeat', 'SmartChargingCtrlr', 'AuthCtrlr'])

// Convert preset variable_store array back to dict keyed by "component.variable.instance"
function variableStoreToDict(vars: PresetVariable[]): Record<string, unknown> {
  const dict: Record<string, unknown> = {}
  for (const v of vars) {
    dict[`${v.component}.${v.variable}.${v.instance}`] = v.value
  }
  return dict
}

function selectPreset(preset: Preset) {
  selectedPresetId.value = preset.preset_id
  form.value.preset_id = preset.preset_id
  form.value.vendor_name = preset.vendor_name
  form.value.model = preset.model
  form.value.firmware_version = preset.firmware_version
  form.value.evse_count = preset.evse_count
  form.value.connectors_per_evse = preset.connectors_per_evse
  form.value.connector_types = preset.connector_types
  form.value.variable_store = variableStoreToDict(preset.variable_store)
  // Keep the raw array for the variables editor
  rawVariables.value = [...preset.variable_store]
}

async function save() {
  saving.value = true
  try {
    // Convert edited variables back to dict before saving
    form.value.variable_store = variableStoreToDict(rawVariables.value)
    await chargerConfigsApi.create(form.value)
    router.push('/charger-configs')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    const { data } = await presetsApi.list()
    presets.value = data
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="p-6 max-w-3xl mx-auto">
    <h1 class="text-[19px] font-medium text-foreground mb-6">New charger config</h1>

    <!-- Stepper -->
    <div class="flex items-center gap-2 mb-8">
      <template v-for="(label, i) in ['Preset', 'Identity', 'Variables', 'Review']" :key="i">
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
        <span v-if="i < 3" class="w-8 h-px bg-border" />
      </template>
    </div>

    <!-- Step 1: Preset -->
    <div v-if="step === 1">
      <p class="text-[13px] text-muted-foreground mb-4">Choose a preset or start from scratch.</p>

      <div v-if="loading" class="text-[13px] text-muted-foreground">Loading presets...</div>

      <div v-else class="grid grid-cols-3 gap-3">
        <div
          v-for="preset in presets"
          :key="preset.preset_id"
          class="border rounded-xl p-4 cursor-pointer transition-colors"
          :class="selectedPresetId === preset.preset_id ? 'border-status-connected bg-status-connected/5' : 'border-border hover:border-muted-foreground/30'"
          @click="selectPreset(preset)"
        >
          <img
            v-if="presetImages[preset.preset_id]"
            :src="presetImages[preset.preset_id]"
            :alt="preset.display_name"
            class="h-24 object-contain mx-auto mb-3"
          />
          <div class="text-[13px] font-medium text-foreground">{{ preset.display_name }}</div>
          <div class="text-[11px] text-muted-foreground mt-1">
            {{ preset.evse_count }} EVSE · {{ Math.round(preset.max_power_w / 1000) }} kW · {{ preset.vendor_name }}
          </div>
        </div>

        <div
          class="border border-dashed rounded-xl p-4 cursor-pointer hover:border-muted-foreground/30 transition-colors"
          :class="selectedPresetId === null && form.preset_id === 'custom' ? 'border-status-connected' : 'border-border'"
          @click="selectedPresetId = null; form.preset_id = 'custom'"
        >
          <div class="text-[13px] font-medium text-foreground">Custom</div>
          <div class="text-[11px] text-muted-foreground mt-1">Start from scratch</div>
        </div>
      </div>

      <div class="flex justify-end mt-6">
        <Button @click="step = 2">Next</Button>
      </div>
    </div>

    <!-- Step 2: Identity -->
    <div v-if="step === 2" class="space-y-4 max-w-md">
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">Config name</label>
        <Input v-model="form.name" placeholder="e.g. alfen-eve-single" />
      </div>
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">Vendor name</label>
        <Input v-model="form.vendor_name" />
      </div>
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">Model</label>
        <Input v-model="form.model" />
      </div>
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">Serial number</label>
        <Input v-model="form.serial_number" />
      </div>
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">Firmware version</label>
        <Input v-model="form.firmware_version" />
      </div>
      <div>
        <label class="block text-[12px] font-medium text-foreground mb-1">OCPP version</label>
        <div class="flex gap-2">
          <button
            v-for="v in ['2.0.1', '1.6']"
            :key="v"
            type="button"
            class="px-3 py-1.5 rounded-lg border text-[12px] font-medium transition-colors"
            :class="form.ocpp_version === v ? 'border-status-connected bg-status-connected/10 text-status-connected' : 'border-border text-muted-foreground hover:border-muted-foreground/50'"
            @click="form.ocpp_version = v"
          >
            {{ v }}
          </button>
        </div>
      </div>
      <div class="grid grid-cols-2 gap-4">
        <div>
          <label class="block text-[12px] font-medium text-foreground mb-1">EVSE count</label>
          <Input v-model.number="form.evse_count" type="number" min="1" />
        </div>
        <div>
          <label class="block text-[12px] font-medium text-foreground mb-1">Connectors per EVSE</label>
          <Input v-model.number="form.connectors_per_evse" type="number" min="1" />
        </div>
      </div>

      <div class="flex justify-between mt-6">
        <Button variant="outline" @click="step = 1">Back</Button>
        <Button @click="step = 3" :disabled="!form.name">Next</Button>
      </div>
    </div>

    <!-- Step 3: Variables -->
    <div v-if="step === 3">
      <p class="text-[13px] text-muted-foreground mb-4">
        Configure the variable store. Key components are expanded by default.
      </p>

      <div v-if="variableGroups.length" class="space-y-2">
        <Collapsible
          v-for="group in variableGroups"
          :key="group.component"
          :default-open="defaultOpenComponents.has(group.component)"
        >
          <CollapsibleTrigger class="flex items-center gap-2 w-full px-3 py-2 rounded-lg hover:bg-accent/50 text-[13px] font-medium text-foreground">
            {{ group.component }}
            <span class="text-[11px] text-muted-foreground">({{ group.variables.length }})</span>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <div class="pl-4 pr-2 py-2 space-y-2">
              <div v-for="v in group.variables" :key="v.variable" class="flex items-center gap-3">
                <label class="text-[12px] text-muted-foreground w-48 shrink-0 truncate">
                  {{ v.variable }}
                </label>
                <Input
                  :model-value="String(v.value)"
                  class="text-[12px] h-7"
                  @update:model-value="v.value = $event"
                />
              </div>
            </div>
          </CollapsibleContent>
        </Collapsible>
      </div>

      <div v-else class="text-[13px] text-muted-foreground py-4">
        No variables configured. You can edit them later.
      </div>

      <div class="flex justify-between mt-6">
        <Button variant="outline" @click="step = 2">Back</Button>
        <Button @click="step = 4">Next</Button>
      </div>
    </div>

    <!-- Step 4: Review -->
    <div v-if="step === 4">
      <div class="border border-border rounded-xl overflow-hidden">
        <table class="w-full text-[13px]">
          <tbody class="divide-y divide-border">
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground w-48">Name</td>
              <td class="px-4 py-2 text-foreground">{{ form.name }}</td>
            </tr>
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground">Preset</td>
              <td class="px-4 py-2 text-foreground">{{ selectedPreset?.display_name ?? 'Custom' }}</td>
            </tr>
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground">Vendor / Model</td>
              <td class="px-4 py-2 text-foreground">{{ form.vendor_name }} {{ form.model }}</td>
            </tr>
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground">Serial number</td>
              <td class="px-4 py-2 text-foreground">{{ form.serial_number }}</td>
            </tr>
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground">Firmware</td>
              <td class="px-4 py-2 text-foreground">{{ form.firmware_version }}</td>
            </tr>
            <tr class="hover:bg-accent/30">
              <td class="px-4 py-2 text-muted-foreground">EVSE / Connectors</td>
              <td class="px-4 py-2 text-foreground">{{ form.evse_count }} EVSE · {{ form.connectors_per_evse }} connector(s) each</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="flex justify-between mt-6">
        <Button variant="outline" @click="step = 3">Back</Button>
        <Button @click="save" :disabled="saving || !form.name">
          {{ saving ? 'Saving...' : 'Save' }}
        </Button>
      </div>
    </div>
  </div>
</template>
