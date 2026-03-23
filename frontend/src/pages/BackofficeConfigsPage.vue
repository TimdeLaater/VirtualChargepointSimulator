<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import type { BackofficeConfig, BackofficeConfigCreate } from '@/types/api'
import { backofficeConfigsApi } from '@/api/backofficeConfigs'
import BackofficeConfigCard from '@/components/molecules/BackofficeConfigCard.vue'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter,
} from '@/components/ui/dialog'

const router = useRouter()
const configs = ref<BackofficeConfig[]>([])
const loading = ref(true)
const showDialog = ref(false)
const saving = ref(false)
const editingId = ref<string | null>(null)

const form = ref<BackofficeConfigCreate>({
  name: '',
  ws_url: '',
  security_profile: 1,
})

const dialogTitle = ref('New backoffice config')

async function fetchConfigs() {
  loading.value = true
  try {
    const { data } = await backofficeConfigsApi.list()
    configs.value = data
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  dialogTitle.value = 'New backoffice config'
  form.value = { name: '', ws_url: '', security_profile: 1 }
  showDialog.value = true
}

function openEdit(id: string) {
  const config = configs.value.find(c => c.id === id)
  if (!config) return
  editingId.value = id
  dialogTitle.value = 'Edit backoffice config'
  form.value = {
    name: config.name,
    ws_url: config.ws_url,
    security_profile: config.security_profile,
  }
  showDialog.value = true
}

async function saveConfig() {
  saving.value = true
  try {
    if (editingId.value) {
      await backofficeConfigsApi.update(editingId.value, form.value)
    } else {
      await backofficeConfigsApi.create(form.value)
    }
    showDialog.value = false
    await fetchConfigs()
  } finally {
    saving.value = false
  }
}

async function handleDelete(id: string) {
  if (!confirm('Delete this backoffice config?')) return
  await backofficeConfigsApi.delete(id)
  await fetchConfigs()
}

function handleUse(id: string) {
  router.push({ name: 'new-connection', query: { backoffice_config_id: id } })
}

onMounted(fetchConfigs)
</script>

<template>
  <div class="p-6 max-w-5xl mx-auto">
    <div class="flex items-center justify-between mb-6">
      <h1 class="text-[19px] font-medium text-foreground">Backoffice configs</h1>
      <Button @click="openCreate">+ New backoffice config</Button>
    </div>

    <div v-if="loading" class="text-[13px] text-muted-foreground">Loading...</div>

    <div v-else-if="configs.length" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <BackofficeConfigCard
        v-for="config in configs"
        :key="config.id"
        :config="config"
        @use="handleUse"
        @edit="openEdit"
        @delete="handleDelete"
      />
      <div
        class="border-2 border-dashed border-border rounded-xl p-4 flex flex-col items-center justify-center cursor-pointer hover:border-muted-foreground/40 transition-colors min-h-[160px]"
        @click="openCreate"
      >
        <span class="text-2xl text-muted-foreground/50">+</span>
        <span class="text-[13px] text-muted-foreground mt-1">Create new</span>
      </div>
    </div>

    <div
      v-else
      class="border border-dashed border-border rounded-xl p-8 text-center cursor-pointer hover:border-muted-foreground transition-colors"
      @click="openCreate"
    >
      <p class="text-[13px] text-muted-foreground">No backoffice configs yet</p>
      <p class="text-[12px] text-muted-foreground mt-1">Add a CPMS backend to connect to</p>
    </div>

    <!-- Create / Edit dialog -->
    <Dialog v-model:open="showDialog">
      <DialogContent class="max-w-md">
        <DialogHeader>
          <DialogTitle>{{ dialogTitle }}</DialogTitle>
        </DialogHeader>
        <div class="space-y-4 py-4">
          <div>
            <label class="block text-[12px] font-medium text-foreground mb-1">Name</label>
            <Input v-model="form.name" placeholder="e.g. infuse-local" />
          </div>
          <div>
            <label class="block text-[12px] font-medium text-foreground mb-1">WebSocket URL</label>
            <Input v-model="form.ws_url" placeholder="ws://localhost:9000" class="font-mono text-[12px]" />
          </div>
          <div>
            <label class="block text-[12px] font-medium text-foreground mb-1">Security profile</label>
            <Input v-model.number="form.security_profile" type="number" min="1" max="3" />
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showDialog = false">Cancel</Button>
          <Button @click="saveConfig" :disabled="saving || !form.name || !form.ws_url">
            {{ saving ? 'Saving...' : 'Save' }}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
