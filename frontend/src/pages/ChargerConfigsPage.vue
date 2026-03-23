<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import type { ChargerConfig } from '@/types/api'
import { chargerConfigsApi } from '@/api/chargerConfigs'
import ChargerConfigCard from '@/components/molecules/ChargerConfigCard.vue'
import { Button } from '@/components/ui/button'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter,
} from '@/components/ui/dialog'

const router = useRouter()
const configs = ref<ChargerConfig[]>([])
const loading = ref(true)

const showDeleteDialog = ref(false)
const deleteTarget = ref<ChargerConfig | null>(null)
const deleting = ref(false)

async function fetchConfigs() {
  loading.value = true
  try {
    const { data } = await chargerConfigsApi.list()
    configs.value = data
  } finally {
    loading.value = false
  }
}

function handleUse(id: string) {
  router.push({ name: 'new-connection', query: { charger_config_id: id } })
}

function handleDeleteClick(id: string) {
  deleteTarget.value = configs.value.find(c => c.id === id) ?? null
  showDeleteDialog.value = true
}

async function confirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await chargerConfigsApi.delete(deleteTarget.value.id)
    showDeleteDialog.value = false
    deleteTarget.value = null
    await fetchConfigs()
  } finally {
    deleting.value = false
  }
}

async function handleDuplicate(id: string) {
  const original = configs.value.find(c => c.id === id)
  if (!original) return
  await chargerConfigsApi.create({
    name: `${original.name} (copy)`,
    vendor_name: original.vendor_name,
    model: original.model,
    serial_number: original.serial_number,
    firmware_version: original.firmware_version,
    evse_count: original.evse_count,
    connectors_per_evse: original.connectors_per_evse,
    connector_types: original.connector_types,
    variable_store: original.variable_store,
    preset_id: original.preset_id,
  })
  await fetchConfigs()
}

onMounted(fetchConfigs)
</script>

<template>
  <div class="p-6 max-w-5xl mx-auto">
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-[19px] font-medium text-foreground">Charger configs</h1>
      <Button @click="router.push('/charger-configs/new')">
        + New charger config
      </Button>
    </div>

    <div v-if="loading" class="text-[13px] text-muted-foreground">Loading...</div>

    <div v-else-if="configs.length" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <ChargerConfigCard
        v-for="config in configs"
        :key="config.id"
        :config="config"
        @use="handleUse"
        @duplicate="handleDuplicate"
        @delete="handleDeleteClick"
        @edit="(id) => router.push(`/charger-configs/new?edit=${id}`)"
      />
      <div
        class="border-2 border-dashed border-border rounded-xl p-4 flex flex-col items-center justify-center cursor-pointer hover:border-muted-foreground/40 transition-colors min-h-[160px]"
        @click="router.push('/charger-configs/new')"
      >
        <span class="text-2xl text-muted-foreground/50">+</span>
        <span class="text-[13px] text-muted-foreground mt-1">Create new</span>
      </div>
    </div>

    <div
      v-else
      class="border border-dashed border-border rounded-xl p-8 text-center cursor-pointer hover:border-muted-foreground transition-colors"
      @click="router.push('/charger-configs/new')"
    >
      <p class="text-[13px] text-muted-foreground">No charger configs yet</p>
      <p class="text-[12px] text-muted-foreground mt-1">Create your first charger config to get started</p>
    </div>

    <!-- Delete confirmation dialog -->
    <Dialog v-model:open="showDeleteDialog">
      <DialogContent class="max-w-sm">
        <DialogHeader>
          <DialogTitle>Delete charger config</DialogTitle>
          <DialogDescription>
            This will permanently delete <strong>{{ deleteTarget?.name }}</strong> and all connections, sessions, and message logs that use it.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter class="gap-2">
          <Button variant="outline" @click="showDeleteDialog = false">Cancel</Button>
          <Button variant="destructive" :disabled="deleting" @click="confirmDelete">
            {{ deleting ? 'Deleting...' : 'Delete' }}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
