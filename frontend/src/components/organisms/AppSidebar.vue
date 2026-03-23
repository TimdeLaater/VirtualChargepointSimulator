<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useConnectionsStore } from '@/stores/connections'
import StatusDot from '@/components/atoms/StatusDot.vue'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'

const route = useRoute()
const connectionsStore = useConnectionsStore()

const activeConnections = computed(() =>
  connectionsStore.connections.filter(c => c.status !== 'disconnected')
)

onMounted(() => {
  connectionsStore.fetchConnections()
})

function isActive(name: string) {
  return route.name === name
}
</script>

<template>
  <aside class="w-[190px] shrink-0 border-r border-border bg-card flex flex-col h-full">
    <!-- Logo -->
    <div class="px-4 py-3 flex items-center gap-2">
      <img src="/infuse-logo.jpeg" alt="Infuse" class="h-7 w-7 rounded-md" />
      <span class="text-[14px] font-medium text-foreground tracking-tight">VCPS</span>
    </div>

    <Separator />

    <!-- Navigation -->
    <nav class="flex-1 overflow-auto px-2 py-3 space-y-0.5">
      <RouterLink
        to="/"
        class="flex items-center gap-2 px-2 py-1.5 rounded-lg text-[13px] transition-colors"
        :class="isActive('home') ? 'bg-accent text-accent-foreground font-medium' : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'"
      >
        Home
      </RouterLink>

      <!-- Library section -->
      <div class="pt-4 pb-1 px-2">
        <span class="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">Library</span>
      </div>

      <RouterLink
        to="/charger-configs"
        class="flex items-center gap-2 px-2 py-1.5 rounded-lg text-[13px] transition-colors"
        :class="isActive('charger-configs') || isActive('new-charger-config') ? 'bg-accent text-accent-foreground font-medium' : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'"
      >
        Charger configs
      </RouterLink>

      <RouterLink
        to="/backoffice-configs"
        class="flex items-center gap-2 px-2 py-1.5 rounded-lg text-[13px] transition-colors"
        :class="isActive('backoffice-configs') ? 'bg-accent text-accent-foreground font-medium' : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'"
      >
        Backoffice configs
      </RouterLink>

      <!-- Active connections section -->
      <template v-if="activeConnections.length > 0">
        <div class="pt-4 pb-1 px-2">
          <span class="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">Active</span>
        </div>

        <RouterLink
          v-for="conn in activeConnections"
          :key="conn.id"
          :to="`/connections/${conn.id}`"
          class="flex items-center gap-2 px-2 py-1.5 rounded-lg text-[13px] transition-colors"
          :class="route.params.id === conn.id ? 'bg-accent text-accent-foreground font-medium' : 'text-muted-foreground hover:bg-accent/50 hover:text-foreground'"
        >
          <StatusDot :status="conn.status" />
          <span class="truncate">{{ conn.name }}</span>
        </RouterLink>
      </template>
    </nav>

    <Separator />

    <!-- Bottom actions -->
    <div class="p-2">
      <RouterLink to="/connections/new">
        <Button variant="outline" size="sm" class="w-full border-status-connected text-status-connected hover:bg-status-connected/10">
          + New connection
        </Button>
      </RouterLink>
    </div>
  </aside>
</template>
