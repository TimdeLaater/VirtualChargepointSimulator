<script setup lang="ts">
import { ref } from 'vue'
import { sessionsApi } from '@/api/sessions'

type RFIDState = 'idle' | 'reading' | 'accepted' | 'rejected'

const props = defineProps<{
  connectionId: string
  evseId: number
  idToken?: string
  idTokenType?: string
}>()

const state = ref<RFIDState>('idle')
const resultToken = ref('')

async function tap() {
  if (state.value !== 'idle') return
  state.value = 'reading'

  try {
    await sessionsApi.start(props.connectionId, {
      evse_id: props.evseId,
      id_token: props.idToken ?? 'VCPS-TOKEN-001',
      id_token_type: props.idTokenType ?? 'Central',
      starting_soc: 20,
    })
    resultToken.value = props.idToken ?? 'VCPS-TOKEN-001'
    state.value = 'accepted'
  } catch {
    state.value = 'rejected'
  } finally {
    setTimeout(() => { state.value = 'idle' }, 2000)
  }
}

const ringClasses: Record<RFIDState, string> = {
  idle: 'border-muted-foreground/30',
  reading: 'border-status-connected/50 animate-rfid-pulse',
  accepted: 'border-status-connected',
  rejected: 'border-status-faulted',
}

const iconColor: Record<RFIDState, string> = {
  idle: 'text-muted-foreground',
  reading: 'text-status-connected',
  accepted: 'text-status-connected',
  rejected: 'text-status-faulted',
}
</script>

<template>
  <div class="flex flex-col items-center gap-2">
    <button
      class="w-[80px] h-[80px] rounded-xl border-2 flex items-center justify-center transition-colors cursor-pointer disabled:cursor-not-allowed"
      :class="ringClasses[state]"
      :disabled="state !== 'idle'"
      @click="tap"
    >
      <!-- Accepted: checkmark -->
      <svg v-if="state === 'accepted'" viewBox="0 0 48 48" width="36" height="36" :class="iconColor[state]">
        <path d="M14 24 l7 7 l13 -13" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
      <!-- Rejected: X -->
      <svg v-else-if="state === 'rejected'" viewBox="0 0 48 48" width="36" height="36" :class="iconColor[state]">
        <path d="M16 16 l16 16 M32 16 l-16 16" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
      </svg>
      <!-- Idle/Reading: NFC waves -->
      <svg v-else viewBox="0 0 48 48" width="36" height="36" :class="iconColor[state]">
        <circle cx="24" cy="28" r="3" fill="currentColor" />
        <path d="M17 24 a8 8 0 0 1 14 0" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" />
        <path d="M11 20 a15 15 0 0 1 26 0" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" opacity="0.6" />
      </svg>
    </button>

    <span class="text-[11px] text-muted-foreground">
      <template v-if="state === 'idle'">Tap to authenticate</template>
      <template v-else-if="state === 'reading'">Reading...</template>
      <template v-else-if="state === 'accepted'">Accepted — {{ resultToken }}</template>
      <template v-else>Rejected</template>
    </span>
  </div>
</template>
